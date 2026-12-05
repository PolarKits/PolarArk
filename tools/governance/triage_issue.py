"""Validate and triage PolarArk Issues without enabling automatic dispatch."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Mapping, Sequence
from urllib.parse import quote

CONTRACT_INVALID = "contract:invalid"
NEEDS_TRIAGE = "needs:triage"
DISPATCH_READY = "dispatch:ready"
LEGACY_DISPATCH_READY = "ai:ready"
TRIAGE_MARKER = "<!-- polarark-triage:v1"
DEFAULT_BOT_LOGIN = "github-actions[bot]"
CHECK_ISSUE = Path(__file__).with_name("check_issue.py")
TASK_RULESET = Path(__file__).with_name("task-branches-ruleset.json")
REPOSITORY_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
MARKER_RE = re.compile(
    r"<!--\s*polarark-issue-contract:(?P<version>[A-Za-z0-9_.-]+)\s+"
    r"kind=(?P<kind>[a-z-]+)\s*-->"
)
FINGERPRINT_RE = re.compile(r"fingerprint=([0-9a-f]{16})\b")

KIND_BY_SLUG = {
    "feature": "Feature",
    "bug": "Bug",
    "task": "Task",
    "milestone-tracker": "Milestone",
}
KIND_BY_NATIVE_TYPE = {
    "Feature": "Feature",
    "Bug": "Bug",
    "Task": "Task",
    "Milestone": "Milestone",
}


class TriageError(RuntimeError):
    """A safe, user-facing triage failure without remote response bodies."""


@dataclass(frozen=True)
class TriageDecision:
    """The complete idempotent mutation plan for one Issue event."""

    ignored: bool = False
    errors: tuple[str, ...] = ()
    dispatch_ready_rejected: bool = False
    add_labels: tuple[str, ...] = ()
    remove_labels: tuple[str, ...] = ()
    comment: str | None = None
    fingerprint: str | None = None

    @property
    def valid(self) -> bool:
        return not self.ignored and not self.errors


@dataclass(frozen=True)
class IssueContext:
    """Issue fields needed by the pure triage decision."""

    body: str
    native_type: str | None
    labels: frozenset[str]
    marker_version: str | None
    marker_kind: str | None


def label_names(issue: Mapping[str, object]) -> frozenset[str]:
    labels = issue.get("labels") or []
    if not isinstance(labels, list):
        return frozenset()
    names = set()
    for label in labels:
        if isinstance(label, str):
            names.add(label)
        elif isinstance(label, Mapping) and isinstance(label.get("name"), str):
            names.add(label["name"])
    return frozenset(names)


def native_type(issue: Mapping[str, object]) -> str | None:
    value = issue.get("type")
    if isinstance(value, Mapping):
        name = value.get("name")
        return name if isinstance(name, str) else None
    return value if isinstance(value, str) else None


def actor_login(actor: object) -> str | None:
    if isinstance(actor, str):
        return actor
    if isinstance(actor, Mapping):
        login = actor.get("login")
        return login if isinstance(login, str) else None
    return None


def is_self_bot_event(actor: object, self_login: str = DEFAULT_BOT_LOGIN) -> bool:
    """Ignore only this automation's identity so other bots remain fail-closed."""
    return actor_login(actor) == self_login


def issue_context(issue: Mapping[str, object]) -> IssueContext:
    body = issue.get("body")
    if body is None:
        body = ""
    elif not isinstance(body, str):
        body = ""
    markers = list(MARKER_RE.finditer(body))
    marker = markers[0] if len(markers) == 1 else None
    return IssueContext(
        body=body,
        native_type=native_type(issue),
        labels=label_names(issue),
        marker_version=marker.group("version") if marker else None,
        marker_kind=marker.group("kind") if marker else None,
    )


def redact_secrets(text: str) -> str:
    """Remove common credential shapes before errors reach logs or comments."""
    text = re.sub(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
        "[REDACTED PRIVATE KEY]",
        text,
        flags=re.DOTALL,
    )
    text = re.sub(
        r"\b(?:gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+)\b",
        "[REDACTED TOKEN]",
        text,
    )
    text = re.sub(
        r"(?i)\b(Bearer|token|password|secret|api[_-]?key)\s*[:=]\s*([^\s,;]+)",
        r"\1=[REDACTED]",
        text,
    )
    text = re.sub(r"(https?://)[^/\s:@]+:[^/\s@]+@", r"\1[REDACTED]@", text)
    return "".join(char if char.isprintable() or char in "\n\t" else " " for char in text)


def safe_errors(errors: Iterable[str], limit: int = 50) -> tuple[str, ...]:
    cleaned = []
    seen = set()
    for error in errors:
        value = redact_secrets(str(error)).strip()
        if not value:
            value = "Unspecified Issue contract error"
        value = value[:1000]
        if value not in seen:
            seen.add(value)
            cleaned.append(value)
        if len(cleaned) == limit:
            break
    return tuple(cleaned)


def validate_with_check_issue(body: str, kind: str) -> list[str]:
    """Invoke the trusted WP1 validator with Issue text on stdin, never a shell."""
    command = [sys.executable, str(CHECK_ISSUE), "--type", kind]
    try:
        result = subprocess.run(
            command,
            input=body,
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as error:
        raise TriageError("Issue contract validator could not be started") from error
    if result.returncode == 0:
        return []
    if result.returncode != 1:
        raise TriageError("Issue contract validator failed to execute")
    if "Traceback (most recent call last)" in result.stderr:
        raise TriageError("Issue contract validator crashed")
    return [line for line in result.stderr.splitlines() if line.strip()]


def build_comment(errors: Sequence[str], dispatch_ready_rejected: bool) -> tuple[str, str] | None:
    if not errors and not dispatch_ready_rejected:
        return None
    fingerprint_source = json.dumps(
        {"errors": list(errors), "dispatch_ready_rejected": dispatch_ready_rejected},
        ensure_ascii=False,
        sort_keys=True,
    )
    fingerprint = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()[:16]
    lines = [f"{TRIAGE_MARKER} fingerprint={fingerprint} -->", "", "### PolarArk Issue triage", ""]
    if dispatch_ready_rejected:
        lines.extend(
            [
                "Automatic dispatch is not enabled. The `dispatch:ready`/`ai:ready` label was removed; the label never grants execution permission, and no work was dispatched.",
                "",
            ]
        )
    if errors:
        lines.extend(["Issue contract validation failed:", ""])
        lines.extend(f"- {error}" for error in errors)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n", fingerprint


def build_resolution_comment() -> str:
    fingerprint_source = json.dumps({"resolved": True}, sort_keys=True)
    fingerprint = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()[:16]
    return (
        f"{TRIAGE_MARKER} fingerprint={fingerprint} -->\n\n"
        "### PolarArk Issue triage\n\n"
        "Issue contract validation now passes; previous triage errors are resolved.\n"
    )


def triage_decision(
    issue: Mapping[str, object],
    validation_errors: Iterable[str],
    *,
    actor: object = None,
    self_login: str = DEFAULT_BOT_LOGIN,
    action: str | None = None,
) -> TriageDecision:
    """Return a deterministic mutation plan without performing I/O."""
    if is_self_bot_event(actor, self_login):
        return TriageDecision(ignored=True)
    if issue.get("state") == "closed":
        return TriageDecision(ignored=True)

    context = issue_context(issue)
    errors = safe_errors(validation_errors)
    dispatch_ready_rejected = bool({DISPATCH_READY, LEGACY_DISPATCH_READY} & context.labels)
    add_labels = []
    remove_labels = []
    if errors:
        if CONTRACT_INVALID not in context.labels:
            add_labels.append(CONTRACT_INVALID)
    else:
        if CONTRACT_INVALID in context.labels:
            remove_labels.append(CONTRACT_INVALID)
        if action in {"opened", "reopened"} and NEEDS_TRIAGE not in context.labels:
            add_labels.append(NEEDS_TRIAGE)
    for label in (DISPATCH_READY, LEGACY_DISPATCH_READY):
        if label in context.labels:
            remove_labels.append(label)

    comment_result = build_comment(errors, dispatch_ready_rejected)
    comment, fingerprint = comment_result if comment_result else (None, None)
    return TriageDecision(
        errors=errors,
        dispatch_ready_rejected=dispatch_ready_rejected,
        add_labels=tuple(add_labels),
        remove_labels=tuple(remove_labels),
        comment=comment,
        fingerprint=fingerprint,
    )


def evaluate_issue(
    issue: Mapping[str, object],
    *,
    actor: object = None,
    validator: Callable[[str, str], Sequence[str]] = validate_with_check_issue,
    self_login: str = DEFAULT_BOT_LOGIN,
    action: str | None = None,
) -> TriageDecision:
    """Run trusted validation and return the pure triage mutation plan."""
    if is_self_bot_event(actor, self_login):
        return TriageDecision(ignored=True)
    if issue.get("state") == "closed":
        return TriageDecision(ignored=True)

    context = issue_context(issue)
    errors: list[str] = []
    native_kind = KIND_BY_NATIVE_TYPE.get(context.native_type or "")
    marker_kind = KIND_BY_SLUG.get(context.marker_kind or "")

    if context.native_type is None:
        errors.append("Issue is missing its native Type")
    elif native_kind is None:
        errors.append(f"Issue has an unsupported native Type: {context.native_type}")

    if marker_kind and native_kind:
        expected_native = "Task" if marker_kind == "Milestone" else marker_kind
        if native_kind != expected_native:
            errors.append("native Type does not match the Issue contract marker")

    validation_kind = marker_kind or native_kind
    if validation_kind:
        errors.extend(validator(context.body, validation_kind))
    else:
        if context.marker_version is None:
            errors.append("Issue body is missing a contract marker")
        if context.marker_kind and marker_kind is None:
            errors.append("Issue body has an unsupported contract marker kind")

    if context.marker_version == "v1":
        errors.append("Issue contract v1 is read-only; migrate this Issue to v2")
    if not isinstance(issue.get("body") or "", str):
        errors.append("Issue body must be text")

    return triage_decision(issue, errors, actor=actor, self_login=self_login, action=action)


def gh_api(
    endpoint: str,
    *,
    method: str | None = None,
    payload: Mapping[str, object] | None = None,
    paginate: bool = False,
) -> object:
    """Call gh api without a shell and without surfacing response bodies."""
    command = ["gh", "api", endpoint]
    if paginate:
        command.append("--paginate")
    if method:
        command.extend(["--method", method])
        if payload is not None:
            command.extend(["--input", "-"])
    try:
        result = subprocess.run(
            command,
            input=json.dumps(payload) if payload is not None else None,
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as error:
        raise TriageError("GitHub CLI could not be started") from error
    if result.returncode != 0:
        raise TriageError(f"GitHub API request failed for {endpoint}")

    raw = result.stdout.lstrip()
    if not raw:
        return None
    if not paginate:
        try:
            return json.loads(raw)
        except json.JSONDecodeError as error:
            raise TriageError("GitHub API returned invalid JSON") from error

    decoder = json.JSONDecoder()
    values = []
    try:
        while raw:
            value, end = decoder.raw_decode(raw)
            values.extend(value if isinstance(value, list) else [value])
            raw = raw[end:].lstrip()
    except json.JSONDecodeError as error:
        raise TriageError("GitHub API returned invalid paginated JSON") from error
    return values


def task_ruleset_drift(
    expected: Mapping[str, object],
    actual: Mapping[str, object],
    *,
    require_full_ruleset: bool = True,
    warnings: list[str] | None = None,
) -> list[str]:
    """Compare the task-branch policy fields without exposing remote objects."""
    errors = []
    for key in ("target", "enforcement", "bypass_actors", "conditions"):
        if key == "bypass_actors" and key not in actual:
            message = "remote task branch ruleset bypass actors unverified with this credential"
            if require_full_ruleset:
                errors.append(message)
            elif warnings is not None:
                warnings.append(message)
        elif actual.get(key) != expected[key]:
            errors.append(f"remote task branch ruleset drift: {key}")
    actual_rules = actual.get("rules")
    if not isinstance(actual_rules, list):
        errors.append("remote task branch ruleset drift: rules")
        return errors
    actual_types = [rule.get("type") if isinstance(rule, Mapping) else None for rule in actual_rules]
    expected_types = [rule.get("type") if isinstance(rule, Mapping) else None for rule in expected["rules"]]
    if len(actual_types) != len(expected_types) or set(actual_types) != set(expected_types):
        errors.append("remote task branch ruleset drift: rules")
    return errors


def check_task_branch_ruleset(
    repo: str,
    *,
    api: Callable[..., object] = gh_api,
    require_full_ruleset: bool = True,
    warnings: list[str] | None = None,
) -> list[str]:
    """Read-only check for the issue/* deletion and non-fast-forward ruleset."""
    if not REPOSITORY_RE.fullmatch(repo):
        raise TriageError("--repo expects OWNER/REPO")
    try:
        expected = json.loads(TASK_RULESET.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise TriageError("task branch ruleset manifest could not be read") from error
    if not isinstance(expected, Mapping) or not isinstance(expected.get("rules"), list):
        raise TriageError("task branch ruleset manifest is invalid")
    if not isinstance(expected.get("name"), str):
        raise TriageError("task branch ruleset manifest is invalid")

    base = f"repos/{repo}"
    rulesets = api(f"{base}/rulesets?per_page=100", paginate=True)
    if not isinstance(rulesets, list):
        raise TriageError("GitHub API did not return repository rulesets")
    matches = [
        ruleset
        for ruleset in rulesets
        if isinstance(ruleset, Mapping) and ruleset.get("name") == expected.get("name")
    ]
    if not matches:
        return [f"missing remote task branch ruleset: {expected.get('name')}"]
    if len(matches) != 1:
        return [f"duplicate remote task branch ruleset: {expected.get('name')}"]
    ruleset_id = matches[0].get("id")
    if not isinstance(ruleset_id, int) or isinstance(ruleset_id, bool):
        raise TriageError("GitHub API returned an invalid task branch ruleset id")
    detail = api(f"{base}/rulesets/{ruleset_id}")
    if isinstance(detail, list):
        detail = detail[0] if detail else None
    if not isinstance(detail, Mapping):
        raise TriageError("GitHub API did not return the task branch ruleset")
    return task_ruleset_drift(
        expected, detail, require_full_ruleset=require_full_ruleset, warnings=warnings
    )


def existing_triage_comment(
    comments: Iterable[Mapping[str, object]], self_login: str = DEFAULT_BOT_LOGIN
) -> Mapping[str, object] | None:
    matches = [
        comment
        for comment in comments
        if isinstance(comment, Mapping)
        and actor_login(comment.get("user")) == self_login
        and TRIAGE_MARKER in str(comment.get("body") or "")
    ]
    return matches[-1] if matches else None


def apply_decision(
    repo: str,
    number: int,
    decision: TriageDecision,
    comments: Iterable[Mapping[str, object]],
    *,
    api: Callable[..., object] = gh_api,
) -> None:
    """Apply a decision idempotently; safe to retry after partial failure."""
    if decision.ignored:
        return
    base = f"repos/{repo}/issues/{number}"
    for label in decision.remove_labels:
        api(f"{base}/labels/{quote(label, safe='')}", method="DELETE")
    if decision.add_labels:
        api(f"{base}/labels", method="POST", payload={"labels": list(decision.add_labels)})
    previous = existing_triage_comment(comments)
    if decision.comment is None:
        if previous is None:
            return
        resolution = build_resolution_comment()
        if str(previous.get("body") or "") == resolution:
            return
        comment_id = previous.get("id")
        if isinstance(comment_id, int):
            api(
                f"repos/{repo}/issues/comments/{comment_id}",
                method="PATCH",
                payload={"body": resolution},
            )
            return
        api(f"{base}/comments", method="POST", payload={"body": resolution})
        return

    if previous is not None:
        previous_body = str(previous.get("body") or "")
        fingerprint = FINGERPRINT_RE.search(previous_body)
        if fingerprint and fingerprint.group(1) == decision.fingerprint:
            return
        comment_id = previous.get("id")
        if isinstance(comment_id, int):
            api(
                f"repos/{repo}/issues/comments/{comment_id}",
                method="PATCH",
                payload={"body": decision.comment},
            )
            return
    api(f"{base}/comments", method="POST", payload={"body": decision.comment})


def load_issue(path: str) -> tuple[Mapping[str, object], object]:
    if path == "-":
        payload = json.load(sys.stdin)
    else:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise TriageError("Issue JSON must be an object")
    issue = payload.get("issue")
    if isinstance(issue, Mapping):
        return issue, payload.get("sender")
    return payload, payload.get("sender")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--issue", type=int, help="fetch the current Issue by number")
    source.add_argument("--input", metavar="PATH", help="Issue JSON file, or - for stdin")
    parser.add_argument("--repo", help="OWNER/REPO; defaults to GITHUB_REPOSITORY")
    parser.add_argument("--actor", help="event actor login; defaults to GITHUB_ACTOR")
    parser.add_argument(
        "--action", choices=("opened", "edited", "reopened", "labeled", "unlabeled", "typed", "untyped"),
        help="Issue event action; controls opened/reopened triage-label backfill",
    )
    parser.add_argument("--apply", action="store_true", help="apply labels and comments to GitHub")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    repo = args.repo or os.environ.get("GITHUB_REPOSITORY")
    if repo is not None and not REPOSITORY_RE.fullmatch(repo):
        print("error: --repo expects OWNER/REPO", file=sys.stderr)
        return 2
    actor = args.actor or os.environ.get("GITHUB_ACTOR")

    try:
        if args.issue is not None:
            if args.issue <= 0:
                raise TriageError("Issue number must be positive")
            if repo is None:
                raise TriageError("--repo or GITHUB_REPOSITORY is required with --issue")
            issue = gh_api(f"repos/{repo}/issues/{args.issue}")
            if not isinstance(issue, Mapping):
                raise TriageError("GitHub API did not return an Issue object")
        else:
            issue, payload_actor = load_issue(args.input)
            if actor_login(payload_actor):
                actor = payload_actor

        number = issue.get("number")
        if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
            raise TriageError("Issue JSON must contain a positive issue number")
        decision = evaluate_issue(issue, actor=actor, action=args.action)
        if args.apply:
            if repo is None:
                raise TriageError("--repo or GITHUB_REPOSITORY is required with --apply")
            comments = gh_api(f"repos/{repo}/issues/{number}/comments", paginate=True)
            if not isinstance(comments, list):
                raise TriageError("GitHub API did not return Issue comments")
            apply_decision(repo, number, decision, comments)
    except (TriageError, OSError, UnicodeError, json.JSONDecodeError):
        print("error: Issue triage failed; remote details were suppressed", file=sys.stderr)
        return 2

    summary = {
        "issue": number,
        "ignored": decision.ignored,
        "valid": decision.valid,
        "errors": list(decision.errors),
        "dispatch_ready_rejected": decision.dispatch_ready_rejected,
        "add_labels": list(decision.add_labels),
        "remove_labels": list(decision.remove_labels),
        "comment_fingerprint": decision.fingerprint,
        "applied": args.apply,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

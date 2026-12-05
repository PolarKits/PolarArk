"""Read the published plan and optionally seed a clean GitHub repository."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

from issue_contract import DEFAULT_EXECUTION_CONSTRAINTS, render_issue
from triage_issue import check_task_branch_ruleset

PLANNING = Path(__file__).resolve().parents[2] / "docs" / "planning"


def rows(filename, prefix, columns):
    for line in (PLANNING / filename).read_text().splitlines():
        if re.match(rf"^\| {prefix}\d\d\b", line):
            parts = [part.strip() for part in line.strip("|").split("|")]
            if len(parts) != columns:
                raise ValueError(f"Malformed row in {filename}: {line}")
            yield parts


def roadmap():
    plan = []
    for title, dependencies, tasks, qa_title, acceptance in rows("04-roadmap.md", "M", 5):
        items = []
        for task in re.split(r"；(?=\*\*)", tasks):
            match = re.fullmatch(r"\*\*([A-Z0-9-]+)：([^*]+)\*\* (.+)", task)
            if not match:
                raise ValueError(f"Invalid issue title or details for {title}: {task}")
            items.append(match.groups())
        if len(items) < 2 or not qa_title:
            raise ValueError(f"Missing implementation or QA tasks for {title}")
        key = title.split()[0]
        items.append((f"{key}-QA", qa_title, acceptance))
        plan.append((title, dependencies, acceptance, items))
    for title, dependencies, implementation, acceptance in rows("06-distribution.md", "D", 4):
        key = title.split()[0]
        items = []
        for suffix, field in (("DEV", implementation), ("QA", acceptance)):
            match = re.fullmatch(r"\*\*([^*]+)\*\* (.+)", field)
            if not match:
                raise ValueError(f"Invalid {suffix} title or details for {title}")
            items.append((f"{key}-{suffix}", *match.groups()))
        plan.append((title, dependencies, items[1][2], items))
    codes = [code for title, _, _, items in plan for code in [title.split()[0], *[item[0] for item in items]]]
    if len(codes) != len(set(codes)) or not plan:
        raise ValueError("Duplicate or missing roadmap identifiers")
    prior_codes = set()
    for title, dependencies, _, tasks in plan:
        for dependency in dependency_codes(dependencies):
            if dependency not in prior_codes:
                raise ValueError(f"Unknown or out-of-order prerequisite {dependency} for {title}")
        prior_codes.update([title.split()[0], *[code for code, _, _ in tasks]])
    return plan


def dependency_codes(dependencies):
    if dependencies == "—":
        return []
    return re.split(r"、", dependencies)


def native_type(code):
    task_domains = {"GOV", "SEC", "PERF", "REL"}
    task_codes = {"UX-2", "DB-3", "DB-5", "DB-6", "GIS-2", "VAULT-3", "SYNC-2", "RUN-1", "RUN-2"}
    domain = code.split("-")[0]
    if code.endswith("-QA") or domain in task_domains or code in task_codes:
        return "Task"
    if domain.startswith("D") and domain[1:].isdigit():
        return "Task"
    return "Feature"


def github_native_type(code):
    if re.fullmatch(r"[MD]\d{2}", code):
        return "Task"
    return native_type(code)


def gh(endpoint, method=None, payload=None):
    cmd = ["gh", "api", endpoint, "-H", "Cache-Control: no-cache"]
    if method:
        cmd += ["-X", method, "--input", "-"]
    else:
        cmd += ["--paginate"]
    raw = subprocess.check_output(cmd, text=True, input=json.dumps(payload) if method else None)
    decoder = json.JSONDecoder()
    results = []
    while raw.strip():
        value, end = decoder.raw_decode(raw.lstrip())
        if isinstance(value, list):
            results.extend(value)
        else:
            results.append(value)
        raw = raw.lstrip()[end:]
    return results[0] if method else results


def remember(journal, entries):
    with tempfile.NamedTemporaryFile(mode="w", dir=journal.parent, delete=False) as stream:
        json.dump(entries, stream)
        temporary = Path(stream.name)
    temporary.replace(journal)


def label_manifest():
    return json.loads(Path(__file__).with_name("labels.json").read_text(encoding="utf-8"))


def managed_labels(manifest):
    return [label for label in manifest["labels"] if label["name"].startswith(("area:", "work:"))]


def issue_labels(code, manifest=None):
    manifest = manifest or label_manifest()
    for suffix, label in manifest["work_suffixes"].items():
        if code.endswith(suffix):
            return [label]
    domain = code.split("-")[0]
    if domain.startswith("D") and domain[1:].isdigit():
        domain = "D"
    return [manifest["area_domains"][domain]] if domain in manifest["area_domains"] else []


def validate_label_manifest(manifest=None):
    """Validate label metadata and all roadmap/form references without network access."""
    manifest = manifest or label_manifest()
    errors = []
    if manifest.get("schema_version") != 1:
        errors.append("unsupported labels schema_version")
    labels = manifest.get("labels", [])
    names = [label.get("name") for label in labels]
    if len(names) != len(set(names)):
        errors.append("duplicate label name")
    previous_names = []
    for label in labels:
        name = label.get("name", "")
        if not re.fullmatch(r"[A-Za-z0-9_:.-]+", name):
            errors.append(f"invalid label name: {name}")
        if "rename_from" in label:
            previous = label["rename_from"]
            if not isinstance(previous, str) or not re.fullmatch(r"[A-Za-z0-9_:.-]+", previous):
                errors.append(f"invalid rename_from label name: {name}")
            else:
                previous_names.append(previous)
        if not re.fullmatch(r"[0-9a-fA-F]{6}", label.get("color", "")):
            errors.append(f"invalid label color: {name}")
        if not isinstance(label.get("description"), str) or not 1 <= len(label["description"]) <= 100:
            errors.append(f"invalid label description length: {name}")
        if set(label) - {"name", "color", "description", "rename_from"}:
            errors.append(f"unknown label metadata: {name}")
        previous = label.get("rename_from")
        if previous and previous in names:
            errors.append(f"rename_from must not identify a current label: {previous}")
    if len(previous_names) != len(set(previous_names)):
        errors.append("duplicate rename_from label name")
    for area in set(manifest.get("area_domains", {}).values()):
        if area not in names or not area.startswith("area:"):
            errors.append(f"unknown area label: {area}")
    for work in set(manifest.get("work_suffixes", {}).values()):
        if work not in names or not work.startswith("work:"):
            errors.append(f"unknown work label: {work}")
    for code in [title.split()[0] for title, _, _, _ in roadmap()] + [
        item[0] for _, _, _, items in roadmap() for item in items
    ]:
        for label in issue_labels(code, manifest):
            if label not in names:
                errors.append(f"unmapped roadmap label: {code} -> {label}")
    root = Path(__file__).resolve().parents[2]
    for form in sorted((root / ".github" / "ISSUE_TEMPLATE").glob("0*.yml")):
        match = re.search(r"^labels: \[(.+)\]$", form.read_text(encoding="utf-8"), re.MULTILINE)
        if not match:
            errors.append(f"form missing top-level labels: {form.name}")
            continue
        for name in re.findall(r'"([^"]+)"', match.group(1)):
            if name not in names:
                errors.append(f"form references unknown label: {form.name} -> {name}")
    return errors


def label_payload(label):
    return {key: label[key] for key in ("name", "color", "description")}


def seeded_body(key, body):
    return f"<!-- polarark-seed:{key} -->\n\n{body}"


def evidence_fields():
    return ("候选 SHA：待填\n基线 SHA：待填\n环境：待填\n命令：待填\n"
            "预期：待填\n实际：待填\n证据链接：待填")


def tracker_evidence_fields():
    return ("候选 SHA：待填\n基线 SHA：待填\n环境：待填\n命令：待填\n"
            "预期：待填\n实际：待填\n证据链接：待填\n"
            "已合并/发布 SHA：待填\n版本：待填\n平台/渠道矩阵：待填\n"
            "批准：待填\n剩余风险：待填\n延期项去向：待填")


def approval_fields():
    return ("批准者：未批准\n批准范围：待 Issue 评审后填写\n允许工具/环境：未授权\n"
            "有效期：无\n批准引用：无")


DRAFT_EXECUTION_CONSTRAINTS = DEFAULT_EXECUTION_CONSTRAINTS


def risk_fields():
    return ("数据与权限影响：待填写；未明确授权前按无权限处理。\n"
            "风险等级：待评审；涉及安全、发布、权限或不可逆操作时标记 risk:high。\n"
            "回退或补偿：待填写；无法回退时必须给出补偿和审计方式。")


def task_role(code):
    if code.endswith("-QA"):
        return "独立 QA"
    if code.endswith("-DEV"):
        return "实现"
    if code.split("-")[0] == "SEC":
        return "安全评审"
    if code.split("-")[0] == "REL":
        return "发布"
    return "待确认"


def tracker_fields(title, dependencies, acceptance, tasks):
    deliverables = "\n".join(f"- {issue_title}" for _, issue_title, _ in tasks)
    return {
        "目标": title.partition(" · ")[2] or title,
        "必交项": deliverables,
        "范围与非目标": "跟踪 Issue 仅协调、验收和归档，不直接实现子 Issue；未列入 Sub-issues 的能力不默认纳入。缺少 Sub-issue、QA、证据或批准时不得结项。",
        "依赖": "无" if dependencies == "—" else dependencies,
        "环境": "以子 Issue 为准；跨平台阶段记录平台、架构、渠道、版本和权限矩阵。",
        "复现或执行步骤": ("1. 确认前置阶段已验收。\n2. 按 Sub-issues 分派实现与独立 QA。\n"
                         "3. 对同一候选 SHA 和基线执行验收。\n4. 归档证据并处理延期项。"),
        "预期与验收": f"- [ ] {acceptance}",
        "结项与延期规则": ("所有必交项合入且独立 QA 通过后，先关闭跟踪 Issue，再关闭 Milestone；"
                         "延期项移入下一阶段并保留历史、原因和去向。"),
        "证据": tracker_evidence_fields(),
        "风险、权限与回退": risk_fields(),
        "批准记录": approval_fields(),
        "执行约束": DRAFT_EXECUTION_CONSTRAINTS,
    }


def child_fields(code, issue_title, details, parent_number):
    kind = native_type(code)
    fields = {
        "目标": issue_title,
        "范围与非目标": f"交付：{issue_title}\n非目标：未在本 Issue 明确列出的功能、重构和格式变更。",
        "依赖": f"所属阶段跟踪 #{parent_number}（非阻塞依赖）。需要硬依赖时使用 GitHub Blocked by。",
        "环境": "待补充：记录适用平台、版本、渠道、权限、数据集和工具链；不适用项写明原因。",
        "复现或执行步骤": ("1. 读取交付物、依赖和验收定义。\n2. 在独立 worktree 实现或验证。\n"
                         "3. 记录命令或动作、预期和实际结果。"),
        "预期与验收": f"- [ ] {details}",
        "证据": evidence_fields(),
        "风险、权限与回退": risk_fields(),
        "批准记录": approval_fields(),
        "执行约束": DRAFT_EXECUTION_CONSTRAINTS,
    }
    if kind == "Feature":
        fields["用户场景与交互"] = f"待补充：用户可感知结果：{issue_title}。实现前补充具体交互、入口和错误状态。"
        fields["兼容性与非功能要求"] = "遵守现有数据格式、平台与渠道契约；按适用规范验证性能、无障碍、取消和失败恢复。"
    else:
        fields["任务角色"] = task_role(code)
        fields["交付物"] = issue_title
    return kind, fields


def sync_labels(base, manifest=None):
    manifest = manifest or label_manifest()
    errors = validate_label_manifest(manifest)
    if errors:
        raise ValueError("Invalid label manifest: " + "; ".join(errors))
    remote = {label["name"]: label for label in gh(f"{base}/labels?per_page=100")}
    for label in manifest["labels"]:
        previous_name = label.get("rename_from")
        if not previous_name or previous_name not in remote:
            continue
        if label["name"] in remote:
            raise ValueError(f"Label rename is ambiguous; both {previous_name} and {label['name']} exist")
        associated = gh(f"{base}/issues?labels={quote(previous_name, safe='')}&state=all&per_page=100")
        if associated:
            raise ValueError(f"Label rename is blocked; {previous_name} has associated issues")
    for label in manifest["labels"]:
        previous_name = label.get("rename_from")
        previous = remote.get(label["name"])
        payload = label_payload(label)
        if previous_name and previous_name in remote:
            gh(f"{base}/labels/{quote(previous_name, safe='')}", "PATCH", {**payload, "new_name": label["name"]})
        elif previous is None:
            gh(f"{base}/labels", "POST", payload)
        elif any(previous.get(key) != value for key, value in payload.items()):
            gh(f"{base}/labels/{quote(label['name'], safe='')}", "PATCH", payload)


def stale_managed_labels(existing, desired, manifest=None):
    manifest = manifest or label_manifest()
    managed = {label["name"] for label in managed_labels(manifest)}
    managed.update(label["rename_from"] for label in managed_labels(manifest) if label.get("rename_from"))
    return sorted((set(existing) & managed) - set(desired))


def reconcile_issue_labels(base, number, desired, existing):
    stale = stale_managed_labels(existing, desired)
    if stale:
        for name in stale:
            gh(f"{base}/issues/{number}/labels/{quote(name, safe='')}", "DELETE")
    missing = [label for label in desired if label not in existing]
    if missing:
        gh(f"{base}/issues/{number}/labels", "POST", {"labels": missing})


EXPECTED_REPOSITORY_SETTINGS = {
    "allow_squash_merge": True,
    "allow_merge_commit": False,
    "allow_rebase_merge": False,
    "delete_branch_on_merge": True,
    "allow_auto_merge": False,
}
EXPECTED_ACTIONS_PERMISSIONS = {
    "default_workflow_permissions": "read",
    "can_approve_pull_request_reviews": False,
}


def drift_errors(expected, actual, path=""):
    """Compare declared policy while ignoring response-only default parameters."""
    errors = []
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [f"{path or 'value'} type mismatch"]
        for key, value in expected.items():
            errors.extend(drift_errors(value, actual.get(key), f"{path}.{key}" if path else key))
    elif isinstance(expected, list):
        if expected != actual:
            errors.append(path or "value")
    elif expected != actual:
        errors.append(path or "value")
    return errors


def check_remote(
    repo, *, include_admin=False, require_full_ruleset=False, warnings=None
):
    """Read-only drift check for token-readable resources and optional admin policy."""
    base = f"repos/{repo}"
    errors = []
    warnings = warnings if warnings is not None else []
    strict_rulesets = include_admin or require_full_ruleset
    manifest = label_manifest()
    remote = {label["name"]: label for label in gh(f"{base}/labels?per_page=100")}
    expected_names = {label["name"] for label in manifest["labels"]}
    for label in manifest["labels"]:
        previous_name = label.get("rename_from")
        if previous_name and previous_name in remote and label["name"] in remote:
            errors.append(f"ambiguous label rename: {previous_name} and {label['name']} both exist")
        current = remote.get(label["name"])
        if current is None:
            errors.append(f"missing remote label: {label['name']}")
        elif current.get("archived_at") is not None:
            errors.append(f"remote label is archived: {label['name']}")
        elif any(current.get(key) != value for key, value in label_payload(label).items()):
            errors.append(f"remote label metadata drift: {label['name']}")
    allowed_previous = {label["rename_from"] for label in manifest["labels"] if label.get("rename_from")}
    for name in remote.keys() - expected_names - allowed_previous:
        errors.append(f"extra remote label: {name}")
    for name in allowed_previous & remote.keys():
        errors.append(f"remote label rename pending: {name}")

    expected_ruleset = json.loads(Path(__file__).with_name("main-ruleset.json").read_text(encoding="utf-8"))
    rulesets = gh(f"{base}/rulesets?per_page=100")
    matched = False
    for ruleset in rulesets:
        detail = gh(f"{base}/rulesets/{ruleset['id']}")[0]
        if detail.get("name") != expected_ruleset["name"]:
            continue
        matched = True
        for key in ("target", "enforcement", "bypass_actors", "conditions"):
            if key == "bypass_actors" and key not in detail:
                message = "remote ruleset bypass actors unverified with this credential"
                if strict_rulesets:
                    errors.append(message)
                else:
                    warnings.append(message)
            elif detail.get(key) != expected_ruleset[key]:
                errors.append(f"remote ruleset drift: {key}")
        actual_rules = {rule["type"]: rule for rule in detail.get("rules", [])}
        expected_types = {rule["type"] for rule in expected_ruleset["rules"]}
        if set(actual_rules) != expected_types:
            errors.append("remote ruleset drift: rules")
        for rule in expected_ruleset["rules"]:
            for path in drift_errors(rule, actual_rules.get(rule["type"], {}), f"rules.{rule['type']}"):
                errors.append(f"remote ruleset drift: {path}")
    if not matched:
        errors.append(f"missing remote ruleset: {expected_ruleset['name']}")

    errors.extend(check_task_branch_ruleset(
        repo,
        api=lambda endpoint, **_: gh(endpoint),
        require_full_ruleset=strict_rulesets,
        warnings=warnings,
    ))

    settings_path = Path(__file__).with_name("repository-settings.json")
    settings = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.exists() else None
    repository_policy = settings["repository"] if settings else EXPECTED_REPOSITORY_SETTINGS
    actions_policy = settings["actions"] if settings else EXPECTED_ACTIONS_PERMISSIONS
    repository = gh(base)[0]
    for key, value in repository_policy.items():
        if repository.get(key) != value:
            errors.append(f"remote repository setting drift: {key} expected {value!r}, got {repository.get(key)!r}")
    if include_admin:
        permissions = {}
        general_permissions = {}
        admin_unverified = False
        for endpoint in (f"{base}/actions/permissions/workflow", f"{base}/actions/permissions"):
            try:
                result = gh(endpoint)[0]
            except subprocess.CalledProcessError:
                admin_unverified = True
                continue
            if endpoint.endswith("/workflow"):
                permissions = result
            else:
                general_permissions = result
        if admin_unverified:
            errors.append("Actions administration permissions unverified with this credential")
        else:
            for key, value in actions_policy.items():
                current = permissions if key in permissions else general_permissions
                if current.get(key) != value:
                    errors.append(f"remote Actions permission drift: {key} expected {value!r}, got {current.get(key)!r}")
    else:
        warnings.append("Actions administration permissions unverified; use --include-admin with an Administration-read credential")
    return errors


def seed(repo, plan):
    base = f"repos/{repo}"
    repository = gh(base)[0]
    state_dir = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
    journal = state_dir / "polarark-roadmap" / f"{repository['id']}.json"
    journal.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    entries = json.loads(journal.read_text()) if journal.exists() else {}
    milestones = {m["title"]: m for m in gh(f"{base}/milestones?state=all&per_page=100")}
    issues = gh(f"{base}/issues?state=all&per_page=100")
    by_key = {}
    for issue in issues:
        match = re.search(r"<!-- polarark-seed:([A-Z0-9-]+) -->", issue.get("body") or "")
        if match and "pull_request" not in issue:
            key = match[1]
            if key in by_key:
                raise ValueError(f"Duplicate existing marker: {key}")
            by_key[key] = issue

    requested_codes = {title.split()[0] for title, _, _, _ in plan}
    requested_codes.update(code for _, _, _, tasks in plan for code, _, _ in tasks)
    prerequisites = {code for _, deps, _, _ in plan for code in dependency_codes(deps)}
    # The issues list can lag a successful POST. Recover local writes by number.
    for key, number in entries.items():
        if key not in by_key and key in requested_codes | prerequisites:
            existing = gh(f"{base}/issues/{number}")[0]
            if f"<!-- polarark-seed:{key} -->" not in (existing.get("body") or ""):
                raise ValueError(f"Unexpected issue #{number} for {key}")
            by_key[key] = existing

    missing = prerequisites - requested_codes - by_key.keys()
    if missing:
        raise ValueError(f"Seed prerequisites first: {', '.join(sorted(missing))}")

    sync_labels(base)

    def issue(key, title, body, milestone):
        if key not in by_key:
            by_key[key] = gh(f"{base}/issues", "POST", {
                "title": title, "body": seeded_body(key, body),
                "milestone": milestone, "type": github_native_type(key), "labels": issue_labels(key),
            })
            entries[key] = by_key[key]["number"]
            remember(journal, entries)
        existing = {label["name"] for label in by_key[key].get("labels", [])}
        reconcile_issue_labels(base, by_key[key]["number"], issue_labels(key), existing)
        return by_key[key]

    for title, dependencies, acceptance, tasks in plan:
        key = title.split()[0]
        description = f"依赖 · {dependencies}\n\n整体验收 · {acceptance}"
        if title not in milestones:
            milestones[title] = gh(f"{base}/milestones", "POST", {
                "title": title, "description": description,
            })
        milestone = milestones[title]["number"]
        parent_body = render_issue("Milestone", tracker_fields(title, dependencies, acceptance, tasks))
        parent = issue(key, title, parent_body, milestone)
        milestone_info = milestones[title]
        tracker = f"跟踪 Issue #{parent['number']}"
        if tracker not in (milestone_info.get("description") or ""):
            existing = milestone_info.get("description") or description
            milestones[title] = gh(f"{base}/milestones/{milestone}", "PATCH", {
                "description": f"{existing}\n\n{tracker}",
            })
        blockers = dependency_codes(dependencies)
        if blockers:
            endpoint = f"{base}/issues/{parent['number']}/dependencies/blocked_by"
            linked = {issue["id"] for issue in gh(endpoint)}
            for code in blockers:
                blocker = by_key[code]["id"]
                if blocker not in linked:
                    gh(endpoint, "POST", {"issue_id": blocker})
        sub_endpoint = f"{base}/issues/{parent['number']}/sub_issues"
        children = {item["id"] for item in gh(f"{sub_endpoint}?per_page=100")}
        for code, issue_title, details in tasks:
            kind, fields = child_fields(code, issue_title, details, parent["number"])
            child = issue(code, issue_title, render_issue(kind, fields), milestone)
            if child["id"] not in children:
                gh(sub_endpoint, "POST", {"sub_issue_id": child["id"]})
        print(f"{title} → #{parent['number']} ({len(tasks)} tasks)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", metavar="OWNER/REPO", help="modify the explicitly selected GitHub repository")
    parser.add_argument("--check-labels", action="store_true", help="validate the local label manifest, mappings, and forms")
    parser.add_argument("--check-remote", metavar="OWNER/REPO", help="read-only check of remote labels, rulesets, and basic settings")
    parser.add_argument(
        "--include-admin", "--require-admin", dest="include_admin", action="store_true",
        help="also verify Actions administration permissions and complete rulesets; requires Administration read",
    )
    parser.add_argument(
        "--require-full-ruleset", action="store_true",
        help="fail if the credential cannot read bypass actors for either ruleset",
    )
    parser.add_argument("--milestone", help="restrict to a single planning code, such as M00")
    args = parser.parse_args()
    for option in (args.apply, args.check_remote):
        if option and not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", option):
            parser.error(f"expects OWNER/REPO: {option}")
    if args.apply and (args.check_labels or args.check_remote):
        parser.error("--apply cannot be combined with read-only checks")
    if args.check_labels or args.check_remote:
        errors = validate_label_manifest() if args.check_labels else []
        warnings = []
        if args.check_remote:
            try:
                errors.extend(check_remote(
                    args.check_remote,
                    include_admin=args.include_admin,
                    require_full_ruleset=args.require_full_ruleset,
                    warnings=warnings,
                ))
            except (OSError, subprocess.CalledProcessError) as error:
                parser.error(f"remote check failed: {error}")
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
        for error in errors:
            print(error, file=sys.stderr)
        if errors:
            return 1
        print("Label/governance checks: OK")
        return 0
    plan = roadmap()
    if args.milestone:
        plan = [entry for entry in plan if entry[0].split()[0] == args.milestone]
        if not plan:
            parser.error("unknown milestone code")
    if args.apply:
        seed(args.apply, plan)
    else:
        for title, _, _, items in plan:
            print(title)
            for code, issue_title, _ in items:
                print(f"  {code}  {issue_title}")
        print(f"{len(plan)} milestones, {sum(len(entry[3]) for entry in plan)} task issues")


if __name__ == "__main__":
    sys.exit(main())

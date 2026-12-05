"""Read the published plan and optionally seed a clean GitHub repository."""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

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
    feature_domains = {"ER", "FILE", "GIS", "I18N", "NOTE", "REMOTE", "SQL", "SSH", "UI"}
    return "Feature" if code.split("-")[0] in feature_domains else "Task"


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


def issue_labels(code):
    if code.endswith("-QA"):
        return ["work:qa"]
    domain = code.split("-")[0]
    if domain.startswith("D") and domain[1:].isdigit() or domain == "REL":
        return ["area:release"]
    if domain in {"GOV", "M00"}:
        return ["area:governance"]
    if domain in {"SEC", "VAULT", "BASE", "AI", "SYNC", "TEAM", "MSP", "RUN"}:
        return ["area:security"]
    if domain in {"DB", "SQL", "ER", "DOC", "GIS", "IO", "MIG", "PERF"}:
        return ["area:database"]
    if domain in {"SSH", "FILE", "NET", "REMOTE"}:
        return ["area:connectivity"]
    if domain in {"ASSET", "ID", "NOTE", "UX", "UI", "I18N"}:
        return ["area:workspace"]
    return []


def sync_labels(base):
    manifest = Path(__file__).with_name("labels.json")
    expected = json.loads(manifest.read_text())
    remote = {label["name"]: label for label in gh(f"{base}/labels?per_page=100")}
    for label in expected:
        previous = remote.get(label["name"])
        if previous is None:
            gh(f"{base}/labels", "POST", label)
        elif any(previous.get(key) != value for key, value in label.items()):
            gh(f"{base}/labels/{label['name']}", "PATCH", label)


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
                "title": title, "body": f"<!-- polarark-seed:{key} -->\n\n{body}",
                "milestone": milestone, "type": native_type(key), "labels": issue_labels(key),
            })
            entries[key] = by_key[key]["number"]
            remember(journal, entries)
        existing = {label["name"] for label in by_key[key].get("labels", [])}
        desired = issue_labels(key)
        missing_labels = [label for label in desired if label not in existing]
        if missing_labels:
            gh(f"{base}/issues/{by_key[key]['number']}/labels", "POST", {"labels": missing_labels})
        return by_key[key]

    for title, dependencies, acceptance, tasks in plan:
        key = title.split()[0]
        description = f"依赖 · {dependencies}\n\n整体验收 · {acceptance}"
        if title not in milestones:
            milestones[title] = gh(f"{base}/milestones", "POST", {
                "title": title, "description": description,
            })
        milestone = milestones[title]["number"]
        parent = issue(key, title, f"## 交付目标\n\n{title.partition(' \u00b7 ')[2] or title}\n\n"
                       f"## 硬依赖\n\n{dependencies}\n\n## 整体验收\n\n{acceptance}\n\n## 结项证据\n\n"
                       "归档候选与已合并 SHA、测试环境、结果、批准和延期项。", milestone)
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
            child = issue(code, issue_title,
                          f"## 目标与验收\n\n{details}\n\n## 依赖\n\n"
                          f"阶段跟踪 #{parent['number']}。需要硬依赖时使用 GitHub Blocked by。\n\n## 证据\n\n"
                          "记录环境、验证命令或动作、预期、实际结果和候选 SHA。", milestone)
            if child["id"] not in children:
                gh(sub_endpoint, "POST", {"sub_issue_id": child["id"]})
        print(f"{title} → #{parent['number']} ({len(tasks)} tasks)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", metavar="OWNER/REPO", help="modify the explicitly selected GitHub repository")
    parser.add_argument("--milestone", help="restrict to a single planning code, such as M00")
    args = parser.parse_args()
    plan = roadmap()
    if args.milestone:
        plan = [entry for entry in plan if entry[0].split()[0] == args.milestone]
        if not plan:
            parser.error("unknown milestone code")
    if args.apply:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.apply):
            parser.error("--apply expects OWNER/REPO")
        seed(args.apply, plan)
    else:
        for title, _, _, items in plan:
            print(title)
            for code, issue_title, _ in items:
                print(f"  {code}  {issue_title}")
        print(f"{len(plan)} milestones, {sum(len(entry[3]) for entry in plan)} task issues")


if __name__ == "__main__":
    main()

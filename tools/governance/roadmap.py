"""Read the published plan and optionally seed a clean GitHub repository."""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from issue_contract import DEFAULT_AI_CONSTRAINTS, render_issue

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


def seeded_body(key, body):
    return f"<!-- polarark-seed:{key} -->\n\n{body}"


def evidence_fields():
    return ("候选 SHA：待填\n基线 SHA：待填\n环境与命令：待填\n"
            "预期：待填\n实际：待填\n证据链接：待填")


def tracker_evidence_fields():
    return ("候选 SHA：待填\n基线 SHA：待填\n已合并/发布 SHA：待填\n版本：待填\n"
            "平台/渠道矩阵：待填\n环境与命令：待填\n预期：待填\n实际：待填\n"
            "证据链接：待填\n批准、剩余风险与延期项去向：待填")


def approval_fields():
    return ("批准者：未批准\n批准范围：待 Issue 评审后填写\n允许工具/环境：未授权\n"
            "有效期：无\n批准引用：无")


DRAFT_AI_CONSTRAINTS = DEFAULT_AI_CONSTRAINTS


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
        "AI 执行约束": DRAFT_AI_CONSTRAINTS,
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
        "AI 执行约束": DRAFT_AI_CONSTRAINTS,
    }
    if kind == "Feature":
        fields["用户场景与交互"] = f"待补充：用户可感知结果：{issue_title}。实现前补充具体交互、入口和错误状态。"
        fields["兼容性与非功能要求"] = "遵守现有数据格式、平台与渠道契约；按适用规范验证性能、无障碍、取消和失败恢复。"
    else:
        fields["任务角色"] = task_role(code)
        fields["交付物"] = issue_title
    return kind, fields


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
                "title": title, "body": seeded_body(key, body),
                "milestone": milestone, "type": github_native_type(key), "labels": issue_labels(key),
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

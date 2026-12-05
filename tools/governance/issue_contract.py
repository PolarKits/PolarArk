"""Canonical Issue contract shared by forms, roadmap import, and validation."""

import re
from datetime import date

CONTRACT_VERSION = "v1"
KIND_SLUGS = {
    "Feature": "feature",
    "Bug": "bug",
    "Task": "task",
    "Milestone": "milestone-tracker",
}
TASK_ROLES = {"实现", "独立 QA", "安全评审", "ADR", "维护", "发布", "待确认"}

AI_FIELDS = ("允许范围", "禁止动作", "停止条件", "输出格式")
APPROVAL_FIELDS = ("批准者", "批准范围", "允许工具/环境", "有效期", "批准引用")
READINESS_FIELD = "派发状态"
CONSTRAINT_FIELDS = AI_FIELDS + (READINESS_FIELD,)
REQUIRED_PROHIBITION_TOKENS = ("未经授权", "生产", "发布", "GitHub", "外部", "凭据")
PLACEHOLDER_SECTIONS = {
    "用户场景与交互", "任务角色", "环境", "依赖", "复现或执行步骤", "证据",
    "风险、权限与回退", "批准记录", "AI 执行约束",
}
VAGUE_ACCEPTANCE = {
    "完成", "测试通过", "修复", "实现", "可用", "通过", "搞定", "做好",
}
DENY_VALUES = {
    "无", "暂无", "未批准", "未授权", "待批准", "未获批准", "尚未批准", "待定", "待确认",
    "待填", "待填写", "待评审", "不适用", "none", "n/a", "unknown", "不授权", "无授权",
    "issue-author", "self", "@self", "作者", "本人", "任意", "所有", "全部", "永久", "无限制",
    "TBD", "TODO", "FIXME",
}
PLACEHOLDER_RE = re.compile(
    r"待填(?!项)|(?<!无)待填项|待填写|待评审|待定|待确认|待补充|待完善|待实现|待补|"
    r"稍后提供|后续补充|稍后填写|草稿|"
    r"(?<![A-Za-z0-9])(?:TODO|TBD|FIXME)(?![A-Za-z0-9])",
    re.IGNORECASE,
)

SECTION_ORDER = {
    "Feature": (
        "目标", "用户场景与交互", "范围与非目标", "依赖", "环境",
        "兼容性与非功能要求", "复现或执行步骤", "预期与验收", "证据",
        "风险、权限与回退", "批准记录", "AI 执行约束",
    ),
    "Bug": (
        "目标", "影响与频率", "范围与非目标", "依赖", "环境",
        "复现或执行步骤", "预期与验收", "回归范围", "证据",
        "风险、权限与回退", "批准记录", "AI 执行约束",
    ),
    "Task": (
        "目标", "任务角色", "交付物", "范围与非目标", "依赖", "环境",
        "复现或执行步骤", "预期与验收", "证据", "风险、权限与回退",
        "批准记录", "AI 执行约束",
    ),
    "Milestone": (
        "目标", "必交项", "范围与非目标", "依赖", "环境",
        "复现或执行步骤", "预期与验收", "结项与延期规则", "证据",
        "风险、权限与回退", "批准记录", "AI 执行约束",
    ),
}

DEFAULT_AI_CONSTRAINTS = """允许范围：仅本 Issue 声明的文件、命令、环境和权限。
禁止动作：不得修改无关文件、访问未授权资源，或执行未经授权的生产、发布、GitHub 管理、外部系统写入；包括 roadmap.py --apply、Issue/Milestone/标签变更和凭据操作。
停止条件：验收歧义、范围冲突、缺少权限或检查失败且无法定位时，停止并记录。
输出格式：变更摘要、验证命令、预期与实际结果、候选 SHA、剩余风险。
派发状态：草稿"""


def contract_marker(kind):
    """Return the canonical body marker for a contract type."""
    if kind not in KIND_SLUGS:
        raise ValueError(f"Unknown Issue contract type: {kind}")
    return f"<!-- polarark-issue-contract:{CONTRACT_VERSION} kind={KIND_SLUGS[kind]} -->"


def _blank(text):
    return "".join("\n" if char == "\n" else " " for char in text)


def mask_fenced_code(body):
    """Mask fenced code while tracking fence character and length."""
    output = []
    fence_char = None
    fence_length = 0
    for line in body.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        if fence_char is not None:
            output.append(_blank(line))
            closing = re.match(r"^ {0,3}(`+|~+)[ \t]*$", stripped)
            if (
                closing
                and closing.group(1)[0] == fence_char
                and len(closing.group(1)) >= fence_length
            ):
                fence_char = None
                fence_length = 0
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", stripped)
        if opening:
            fence_char = opening.group(1)[0]
            fence_length = len(opening.group(1))
            output.append(_blank(line))
            continue
        output.append(line)
    return "".join(output)


def mask_indented_code(body):
    output = []
    for line in body.splitlines(keepends=True):
        output.append(_blank(line) if re.match(r"^ {4}", line.expandtabs(4)) else line)
    return "".join(output)


def mask_inline_code(text):
    return re.sub(
        r"(?P<ticks>`+)(?P<code>.*?)(?P=ticks)",
        lambda match: _blank(match.group(0)),
        text,
        flags=re.DOTALL,
    )


def mask_html_comments(text):
    return re.sub(r"<!--.*?-->", lambda match: _blank(match.group(0)), text, flags=re.DOTALL)


def visible_prose(text):
    """Return prose with code and HTML comments masked."""
    return mask_html_comments(mask_inline_code(mask_indented_code(mask_fenced_code(text))))


def heading_lines(body):
    """Return heading line indexes and text outside hidden Markdown."""
    masked = mask_html_comments(mask_inline_code(mask_fenced_code(body)))
    headings = []
    for index, line in enumerate(masked.splitlines(keepends=True)):
        match = re.match(
            r"^ {0,3}#{2,3}[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$",
            line.rstrip("\r\n"),
        )
        if match:
            headings.append((index, match.group(1).rstrip("：:").strip()))
    return headings


def contract_markers(body):
    """Return standalone contract markers outside code spans and blocks."""
    masked = mask_inline_code(mask_indented_code(mask_fenced_code(body)))
    markers = []
    for comment in re.finditer(r"<!--\s*polarark-issue-contract:.*?-->", masked, re.DOTALL):
        markers.append(comment.group(0).strip())
    return markers


def parse_issue(body):
    """Parse headings outside hidden Markdown while preserving section content."""
    lines = body.splitlines(keepends=True)
    headings = heading_lines(body)
    sections = {}
    duplicates = set()
    for position, (line_index, heading) in enumerate(headings):
        if heading in sections:
            duplicates.add(heading)
        end = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        sections[heading] = "".join(lines[line_index + 1:end]).strip()
    return sections, duplicates


def labeled_values(text, fields):
    values = {}
    duplicates = set()
    for field in fields:
        matches = re.findall(rf"^{re.escape(field)}[：:][ \t]*(.*)$", text, re.MULTILINE)
        values[field] = matches[-1].strip() if matches else ""
        if len(matches) > 1:
            duplicates.add(field)
    return values, duplicates


def meaningless_value(value):
    normalized = value.strip()
    lowered = normalized.casefold()
    return (
        not normalized
        or lowered in {item.casefold() for item in DENY_VALUES}
        or normalized.startswith(("待", "未批准", "未获批准", "尚未批准", "不授权", "无授权"))
        or bool(re.match(r"^(?:任意|所有|全部|永久|无限制)", normalized))
        or bool(re.search(r"无[（(]|不适用|\bnone\b|\bn/a\b|\bunknown\b", lowered))
    )


def has_visible_content(content):
    if not mask_html_comments(content).strip():
        return False
    if visible_prose(content).strip():
        return True
    return bool(re.search(r"^ {0,3}(`{3,}|~{3,})", content, re.MULTILINE))


def validate_fields(kind, fields):
    """Return contract errors for a heading-keyed field mapping."""
    if kind not in SECTION_ORDER:
        return [f"unknown Issue contract type: {kind}"]
    errors = []
    for heading in SECTION_ORDER[kind]:
        content = (fields.get(heading) or "").strip()
        if not has_visible_content(content):
            errors.append(f"missing or empty section: {heading}")
        elif re.search(r"^ {0,3}#{2,3}[ \t]+", visible_prose(content), re.MULTILINE):
            errors.append(f"section must not contain another section heading: {heading}")
    ai_constraints = visible_prose(fields.get("AI 执行约束") or "")
    ai_values, ai_duplicates = labeled_values(ai_constraints, CONSTRAINT_FIELDS)
    for field in CONSTRAINT_FIELDS:
        if meaningless_value(ai_values[field]):
            errors.append(f"AI 执行约束 missing or unsafe field: {field}")
    if ai_values[READINESS_FIELD] not in {"草稿", "就绪"}:
        errors.append("AI 执行约束 派发状态 must be 草稿 or 就绪")
    for field in sorted(ai_duplicates):
        errors.append(f"AI 执行约束 duplicate field: {field}")
    approval = visible_prose(fields.get("批准记录") or "")
    _, approval_duplicates = labeled_values(approval, APPROVAL_FIELDS)
    for field in sorted(approval_duplicates):
        errors.append(f"批准记录 duplicate field: {field}")
    acceptance = visible_prose(fields.get("预期与验收") or "")
    items = re.findall(r"^- \[[ xX]\][ \t]+(.+)$", acceptance, re.MULTILINE)
    if not items:
        errors.append("预期与验收 must contain at least one non-empty checklist item")
    for item in items:
        normalized = item.strip().strip("。.!！")
        if normalized.casefold() in {value.casefold() for value in VAGUE_ACCEPTANCE}:
            errors.append(f"预期与验收 contains vague criterion: {item.strip()}")
    if kind == "Task":
        role = visible_prose(fields.get("任务角色") or "").strip()
        if role not in TASK_ROLES:
            errors.append(f"invalid Task role: {role}")
    return errors


def render_issue(kind, fields):
    """Render and validate an Issue body from heading-keyed fields."""
    if kind not in SECTION_ORDER:
        raise ValueError(f"Unknown Issue contract type: {kind}")
    errors = validate_fields(kind, fields)
    if errors:
        raise ValueError("Invalid Issue contract: " + "; ".join(errors))
    sections = [contract_marker(kind)]
    for heading in SECTION_ORDER[kind]:
        sections.append(f"## {heading}\n\n{fields[heading].strip()}")
    body = "\n\n".join(sections) + "\n"
    errors = validate_issue(body, kind)
    if errors:
        raise ValueError("Rendered Issue failed validation: " + "; ".join(errors))
    return body


def validate_issue(body, kind, ai_ready=False):
    """Validate a Markdown Issue body against a native contract type."""
    if kind not in KIND_SLUGS:
        return [f"unknown Issue contract type: {kind}"]
    sections, duplicates = parse_issue(body)
    errors = [f"duplicate section: {heading}" for heading in sorted(duplicates)]
    errors.extend(validate_fields(kind, sections))
    allowed_headings = set(SECTION_ORDER[kind]) | {"契约标记"}
    for heading in sections:
        if heading not in allowed_headings:
            errors.append(f"unknown section heading: {heading}")
    markers = contract_markers(body)
    if len(markers) != 1:
        errors.append("Issue body must contain exactly one contract marker")
    elif markers[0] != contract_marker(kind):
        errors.append(f"contract marker does not match type: {kind}")
    if "契约标记" in sections and contract_marker(kind) not in sections["契约标记"]:
        errors.append("契约标记 section must contain the canonical marker")
    if ai_ready:
        for heading in SECTION_ORDER[kind]:
            if heading not in PLACEHOLDER_SECTIONS:
                continue
            content = (sections.get(heading) or "").strip()
            if PLACEHOLDER_RE.search(content):
                errors.append(f"ai:ready section contains unresolved placeholder: {heading}")
        approval = visible_prose(sections.get("批准记录") or "")
        approval_values, _ = labeled_values(approval, APPROVAL_FIELDS)
        approval_prefixes = tuple(f"{field}{separator}" for field in APPROVAL_FIELDS for separator in ("：", ":"))
        for line in approval.splitlines():
            if line.strip() and not line.startswith(approval_prefixes):
                errors.append("批准记录 contains unrecognized prose")
        for field in APPROVAL_FIELDS:
            value = approval_values[field]
            if meaningless_value(value):
                errors.append(f"批准记录 missing or unapproved field: {field}")
            elif re.search(
                r"(?<!不得)(?<!禁止)(?<!不允许)(?:(?:同时|另行|并)授权|允许)(?:生产|发布|凭据|GitHub|外部)|"
                r"(?<!不得)(?<!禁止)(?<!不允许)(?<!同时)(?<!另行)(?<!并)授权(?:生产|发布|凭据|GitHub|外部)",
                value,
            ):
                errors.append(f"批准记录 contains conflicting inline authorization: {field}")
        if not re.fullmatch(r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", approval_values["批准者"]):
            errors.append("批准者 must be an @GitHub login; dispatcher must verify authorization")
        if not re.search(r"#\d+|https://github\.com/", approval_values["批准引用"]):
            errors.append("批准引用 must be an Issue/PR number or GitHub URL")
        try:
            expiry = date.fromisoformat(approval_values["有效期"])
        except ValueError:
            errors.append("有效期 must be an ISO date (YYYY-MM-DD)")
        else:
            if expiry < date.today():
                errors.append("有效期 must not be in the past")
        ai_constraints = visible_prose(sections.get("AI 执行约束") or "")
        ai_values, _ = labeled_values(ai_constraints, CONSTRAINT_FIELDS)
        missing_policy = [token for token in REQUIRED_PROHIBITION_TOKENS if token not in ai_values["禁止动作"]]
        if missing_policy:
            errors.append("禁止动作 missing required safety policy: " + ", ".join(missing_policy))
        if re.match(r"^(?:允许|可|可以)", ai_values["禁止动作"]) or re.search(
            r"均允许|允许未经授权|允许生产|允许发布|允许.*(?:凭据|GitHub|外部)",
            ai_values["禁止动作"],
        ):
            errors.append("禁止动作 must not grant prohibited permissions")
        readiness_values, _ = labeled_values(ai_constraints, (READINESS_FIELD,))
        if readiness_values[READINESS_FIELD] != "就绪":
            errors.append("ai:ready requires 派发状态：就绪")
    return errors

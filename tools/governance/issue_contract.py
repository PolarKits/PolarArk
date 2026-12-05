"""Canonical Issue contract shared by forms, roadmap import, and validation."""

import re
from datetime import date

CONTRACT_VERSION = "v2"
KIND_SLUGS = {
    "Feature": "feature",
    "Bug": "bug",
    "Task": "task",
    "Milestone": "milestone-tracker",
}
TASK_ROLES = {"实现", "独立 QA", "安全评审", "ADR", "维护", "发布", "待确认"}

EXECUTION_FIELDS = ("允许范围", "禁止动作", "停止条件", "输出格式")
READINESS_FIELD = "派发状态"
CONSTRAINT_FIELDS = EXECUTION_FIELDS + (READINESS_FIELD,)
APPROVAL_FIELDS = ("批准者", "批准范围", "允许工具/环境", "有效期", "批准引用")
EVIDENCE_FIELDS = ("候选 SHA", "基线 SHA", "环境", "命令", "预期", "实际", "证据链接")
TRACKER_EVIDENCE_FIELDS = EVIDENCE_FIELDS + (
    "已合并/发布 SHA", "版本", "平台/渠道矩阵", "批准", "剩余风险", "延期项去向",
)
REQUIRED_PROHIBITION_TOKENS = ("未经授权", "生产", "发布", "GitHub", "外部", "凭据")
REASONED_ABSENCE_FIELDS = {"环境", "平台/渠道矩阵", "剩余风险", "延期项去向"}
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
CONTRACT_MARKER_RE = re.compile(
    r"^<!--\s*polarark-issue-contract:(?P<version>[A-Za-z0-9_.-]+)\s+kind=(?P<kind>[a-z-]+)\s*-->$"
)

# Read-only compatibility with the published v1 contract. No renderer emits these
# headings, and v1 cannot be used for dispatch readiness.
V1_EXECUTION_HEADING = "AI 执行约束"
V1_SECTION_ORDER = {
    "Feature": (
        "目标", "用户场景与交互", "范围与非目标", "依赖", "环境",
        "兼容性与非功能要求", "复现或执行步骤", "预期与验收", "证据",
        "风险、权限与回退", "批准记录", V1_EXECUTION_HEADING,
    ),
    "Bug": (
        "目标", "影响与频率", "范围与非目标", "依赖", "环境",
        "复现或执行步骤", "预期与验收", "回归范围", "证据",
        "风险、权限与回退", "批准记录", V1_EXECUTION_HEADING,
    ),
    "Task": (
        "目标", "任务角色", "交付物", "范围与非目标", "依赖", "环境",
        "复现或执行步骤", "预期与验收", "证据", "风险、权限与回退",
        "批准记录", V1_EXECUTION_HEADING,
    ),
    "Milestone": (
        "目标", "必交项", "范围与非目标", "依赖", "环境",
        "复现或执行步骤", "预期与验收", "结项与延期规则", "证据",
        "风险、权限与回退", "批准记录", V1_EXECUTION_HEADING,
    ),
}
SECTION_ORDER = {
    kind: tuple("执行约束" if heading == V1_EXECUTION_HEADING else heading for heading in headings)
    for kind, headings in V1_SECTION_ORDER.items()
}

DEFAULT_EXECUTION_CONSTRAINTS = """允许范围：仅本 Issue 声明的文件、命令、环境和权限。
禁止动作：不得修改无关文件、访问未授权资源，或执行未经授权的生产、发布、GitHub 管理、外部系统写入；包括 roadmap.py --apply、Issue/Milestone/标签变更和凭据操作。
停止条件：验收歧义、范围冲突、缺少权限或检查失败且无法定位时，停止并记录。
输出格式：变更摘要、验证命令、预期与实际结果、候选 SHA、剩余风险。
派发状态：草稿"""


def contract_marker(kind):
    """Return the canonical v2 body marker for a contract type."""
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


def evidence_prose(text):
    """Hide comments and code blocks but preserve inline-code field values."""
    text = mask_indented_code(mask_fenced_code(text))
    return re.sub(
        r"(?P<ticks>`+)(?P<code>.*?)(?P=ticks)|(?P<comment><!--.*?-->)",
        lambda match: (
            match.group("code")
            if match.group("ticks") and "\n" not in match.group("code") and "\r" not in match.group("code")
            else _blank(match.group(0))
        ),
        text,
        flags=re.DOTALL,
    )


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


def unresolved_evidence_value(field, value):
    """Allow reasoned absence only for evidence fields where it is meaningful."""
    normalized = value.strip()
    if PLACEHOLDER_RE.search(normalized):
        return True
    if field in REASONED_ABSENCE_FIELDS and re.fullmatch(
        r"(?:无|不适用)\s*[（(][^()（）]+[)）]", normalized
    ):
        return False
    return meaningless_value(normalized)


def has_visible_content(content):
    if not mask_html_comments(content).strip():
        return False
    if visible_prose(content).strip():
        return True
    return bool(re.search(r"^ {0,3}(`{3,}|~{3,})", content, re.MULTILINE))


def validate_fields(kind, fields, version=CONTRACT_VERSION):
    """Return contract errors for a heading-keyed field mapping."""
    if kind not in SECTION_ORDER:
        return [f"unknown Issue contract type: {kind}"]
    order = V1_SECTION_ORDER[kind] if version == "v1" else SECTION_ORDER[kind]
    execution_heading = V1_EXECUTION_HEADING if version == "v1" else "执行约束"
    errors = []
    for heading in order:
        content = (fields.get(heading) or "").strip()
        if not has_visible_content(content):
            errors.append(f"missing or empty section: {heading}")
        elif re.search(r"^ {0,3}#{2,3}[ \t]+", visible_prose(content), re.MULTILINE):
            errors.append(f"section must not contain another section heading: {heading}")
    constraints = visible_prose(fields.get(execution_heading) or "")
    constraint_values, constraint_duplicates = labeled_values(constraints, CONSTRAINT_FIELDS)
    for field in CONSTRAINT_FIELDS:
        if meaningless_value(constraint_values[field]):
            errors.append(f"{execution_heading} missing or unsafe field: {field}")
    if constraint_values[READINESS_FIELD] not in {"草稿", "就绪"}:
        errors.append(f"{execution_heading} 派发状态 must be 草稿 or 就绪")
    for field in sorted(constraint_duplicates):
        errors.append(f"{execution_heading} duplicate field: {field}")
    if version == CONTRACT_VERSION:
        evidence_fields = TRACKER_EVIDENCE_FIELDS if kind == "Milestone" else EVIDENCE_FIELDS
        evidence = evidence_prose(fields.get("证据") or "")
        evidence_values, evidence_duplicates = labeled_values(evidence, evidence_fields)
        for field in evidence_fields:
            if not evidence_values[field]:
                errors.append(f"证据 missing or empty field: {field}")
        for field in sorted(evidence_duplicates):
            errors.append(f"证据 duplicate field: {field}")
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
    """Render and validate a v2 Issue body from heading-keyed fields."""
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


def _validate_dispatch(body, kind, sections):
    errors = []
    for heading in SECTION_ORDER[kind]:
        content = sections.get(heading) or ""
        content = re.sub(
            r"文档不得包含\s*(?:TODO|TBD|FIXME)\s*字样", "", content, flags=re.IGNORECASE
        )
        if PLACEHOLDER_RE.search(content):
            errors.append(f"--dispatch-ready section contains unresolved placeholder: {heading}")
    evidence_fields = TRACKER_EVIDENCE_FIELDS if kind == "Milestone" else EVIDENCE_FIELDS
    evidence = evidence_prose(sections.get("证据") or "")
    evidence_values, _ = labeled_values(evidence, evidence_fields)
    for field in evidence_fields:
        if unresolved_evidence_value(field, evidence_values[field]):
            errors.append(f"--dispatch-ready 证据 missing or unresolved field: {field}")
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
    constraints = visible_prose(sections.get("执行约束") or "")
    constraint_values, _ = labeled_values(constraints, CONSTRAINT_FIELDS)
    missing_policy = [token for token in REQUIRED_PROHIBITION_TOKENS if token not in constraint_values["禁止动作"]]
    if missing_policy:
        errors.append("禁止动作 missing required safety policy: " + ", ".join(missing_policy))
    if re.match(r"^(?:允许|可|可以)", constraint_values["禁止动作"]) or re.search(
        r"均允许|允许未经授权|允许生产|允许发布|允许.*(?:凭据|GitHub|外部)",
        constraint_values["禁止动作"],
    ):
        errors.append("禁止动作 must not grant prohibited permissions")
    if constraint_values[READINESS_FIELD] != "就绪":
        errors.append("--dispatch-ready requires 派发状态：就绪")
    return errors


def validate_issue(body, kind, dispatch_ready=False):
    """Validate a Markdown Issue body; v1 is read-only and never dispatchable."""
    if kind not in KIND_SLUGS:
        return [f"unknown Issue contract type: {kind}"]
    sections, duplicates = parse_issue(body)
    errors = [f"duplicate section: {heading}" for heading in sorted(duplicates)]
    markers = contract_markers(body)
    version = None
    if len(markers) != 1:
        errors.append("Issue body must contain exactly one contract marker")
    else:
        match = CONTRACT_MARKER_RE.fullmatch(markers[0])
        if match is None or match.group("kind") != KIND_SLUGS[kind]:
            errors.append("contract marker is malformed or does not match type")
        else:
            version = match.group("version")
            if version not in {"v1", CONTRACT_VERSION}:
                errors.append(f"unsupported Issue contract version: {version}")
            elif markers[0] != f"<!-- polarark-issue-contract:{version} kind={KIND_SLUGS[kind]} -->":
                errors.append("contract marker does not match type")
    if version not in {"v1", CONTRACT_VERSION}:
        # Still validate fields to return useful errors, using v2 semantics for
        # missing/unknown versions. Unknown markers never authorize dispatch.
        version = CONTRACT_VERSION
        order = SECTION_ORDER[kind]
    else:
        order = V1_SECTION_ORDER[kind] if version == "v1" else SECTION_ORDER[kind]
    errors.extend(validate_fields(kind, sections, version))
    allowed_headings = set(order) | {"契约标记"}
    for heading in sections:
        if heading not in allowed_headings:
            errors.append(f"unknown section heading: {heading}")
    if "契约标记" in sections and markers and markers[0] not in sections["契约标记"]:
        errors.append("契约标记 section must contain the canonical marker")
    if dispatch_ready and version == "v1":
        errors.append("--dispatch-ready does not accept read-only v1 contracts; migrate to v2")
    elif dispatch_ready:
        errors.extend(_validate_dispatch(body, kind, sections))
    return errors

# GitHub Issue 与 Milestone 规范

## 原生结构

| GitHub 对象 | 用途与格式 |
| --- | --- |
| Milestone | 每个独立交付阶段一个原生 Milestone，标题 `M02 · Vault 与资产底座` 或 `D04 · Microsoft Store 探针/内测`。描述记录依赖、整体验收及跟踪 Issue。只有承诺日期才填 due date；添加阶段 PR 的 milestone 仅用于必要的交付跟踪 |
| 跟踪 Issue | 原生 Task，标题与原生 Milestone 一致，例如 `M02 · Vault 与资产底座`，记录目标、范围、硬依赖、整体验收、结项证据和延期处理。与其子 Issue 分配同一个 Milestone |
| 子 Issue | 用户可感知功能用 Feature，可复现缺陷用 Bug，工程、QA、安全评审及 ADR 用 Task。原生 sub-issue 用于分解成果。标题直接写交付物，例如 `定义跨渠道密文迁移与恢复契约`。计划编码（如 `VAULT-3`）保留在 Issue 正文的种子标记中，PR 与讨论使用 GitHub 原生 Issue 编号 |
| Blocked by | 用 GitHub 原生依赖表达必须先交付的前置条件。阶段依赖链接对应跟踪 Issue，阶段内公用规格可链接特定子 Issue。独立 QA 可以先开发夹具与预期，最后用候选 SHA 做验证 |
| Labels 与身份 | 标签只表达横向属性和状态，由 [标签清单](../../tools/governance/labels.json) 统一维护。标签名称采用 `分组:名称`。通常每个 Issue 最多一个 `area:` 标签；独立验收用 `work:qa`，高风险用 `risk:high`，已批准自动派发用 `ai:ready`。类别、完成状态及优先级分别使用 GitHub 原生类型、状态或工作板字段。Issue Type 表达类别，Milestone 表达交付阶段。单人组织里 assignee 记录责任归属，执行租约记录机器和工具 |

GitHub Forms 仅在网页创建时提供结构化输入，API 和事后编辑也要由调度器校验。原生 Blocked by 展示关系，调度器在认领和状态推进时读取依赖、冻结验收摘要并核对批准。Milestone 进度是 GitHub 的完成统计，项目收尾需要独立 QA 与验收证据。 [GitHub Milestones](https://docs.github.com/en/issues/using-labels-and-milestones-to-track-work/about-milestones) · [Sub-issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues) · [Issue Dependencies](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-dependencies) · [Issue Forms](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms)

## 写作与验收

- 路线图为每项任务单独写明标题。标题描述行为、交付物或故障现象。类别使用原生 Issue Type，步骤与验收写入正文。正文记录目标和用户结果、范围与排除项、依赖、受影响的数据和权限、环境、步骤、真实预期、证据路径及失败恢复。Bug 额外列最小复现、实测、预期和受影响版本。PR 待合并为完整实现时用 `Closes #123`，部分完成、任意长期跟踪或验收只用普通引用。
- 里程碑计划先写目标、必交项、验收和未完成项处理。进入结项时，所有必交项合入，QA 归档候选与发布 SHA、版本、平台/渠道矩阵、证据链接、批准、剩余风险和去向。延期项移入下一里程碑并保留历史，完成后先关闭跟踪 Issue，再关闭原生 Milestone。
- 实现与测试同步认领，独立 QA 可提交测试向量、负例和性能基线。验收回执绑定 SHA、策略版本和动作为可复现证据。涉及安全契约的渠道，QA 未通过时不启用发布。
- `python3 tools/governance/roadmap.py` 预览。Windows/Apple 商店与移动端里程碑的硬依赖写在发行计划。导入时绑定原生类型、Milestone、sub-issues 与 blocked-by，并在 Milestone 描述写入跟踪链接。状态与讨论继续由 GitHub 维护。

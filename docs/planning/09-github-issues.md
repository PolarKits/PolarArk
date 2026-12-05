# GitHub Issue 与 Milestone 规范

## 原生结构

| GitHub 对象 | 用途与格式 |
| --- | --- |
| Milestone | 每个独立交付阶段一个原生 Milestone，标题 `M02 · Vault 与资产底座` 或 `D04 · Microsoft Store 探针/内测`。描述记录依赖、整体验收及跟踪 Issue。只有承诺日期才填 due date；添加阶段 PR 的 milestone 仅用于必要的交付跟踪 |
| 跟踪 Issue | 原生 Task，标题与原生 Milestone 一致，例如 `M02 · Vault 与资产底座`，记录目标、范围、硬依赖、整体验收、结项证据和延期处理。与其子 Issue 分配同一个 Milestone。契约标记使用 `kind=milestone-tracker`；消费者按正文标记识别契约类型，不把原生 Task 误判为普通 Task 契约 |
| 子 Issue | 用户可感知功能用 Feature，可复现缺陷用 Bug，工程、QA、安全评审及 ADR 用 Task。原生 sub-issue 用于分解成果。标题直接写交付物，例如 `定义跨渠道密文迁移与恢复契约`。计划编码（如 `VAULT-3`）保留在 Issue 正文的种子标记中，PR 与讨论使用 GitHub 原生 Issue 编号 |
| Blocked by | 用 GitHub 原生依赖表达必须先交付的前置条件。阶段依赖链接对应跟踪 Issue，阶段内公用规格可链接特定子 Issue。独立 QA 可以先开发夹具与预期，最后用候选 SHA 做验证 |
| Labels 与身份 | 标签只表达横向属性和状态，由 [标签清单](../../tools/governance/labels.json) 单一维护，名称、颜色、描述及 area/work 映射均不在代码中重复定义。标签采用 `分组:名称`；类别由原生 Issue Type 表达。通常每个 Issue 最多一个 `area:`；独立验收用 `work:qa`，高风险用 `risk:high`。`needs:triage` 等待分类，`contract:invalid` 表示契约或证据不完整，`dispatch:ready` 是未来协调器完成批准身份/引用/范围、依赖、租约与 epoch 校验后才可设置的状态标签，不授予执行权限；当前任务派发尚未启用，人工添加会被 triage 移除。assignee 记录责任归属，执行租约记录机器和环境 |

GitHub Forms 只在网页创建时提供结构化输入，API 和事后编辑也要由 triage 或派发控制器校验。原生 Blocked by 展示关系，调度器在认领和状态推进时读取依赖、冻结验收摘要并核对批准。Milestone 进度是 GitHub 的完成统计，项目收尾需要独立 QA 与验收证据。 [GitHub Milestones](https://docs.github.com/en/issues/using-labels-and-milestones-to-track-work/about-milestones) · [Sub-issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/adding-sub-issues) · [Issue Dependencies](https://docs.github.com/en/issues/tracking-your-work-with-issues/creating-issue-dependencies) · [Issue Forms](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms)

## 统一 Issue 契约

所有新建 Issue 使用 `v2` 契约。正文必须包含且只包含一个类型匹配的标记，例如 `<!-- polarark-issue-contract:v2 kind=task -->`；路线图导入还会附带 `<!-- polarark-seed:CODE -->`。网页表单通过预填的“契约标记”文本域和字段标签生成相同语义的章节。校验器接受二级或三级 Markdown 标题。

`v1` 仅只读兼容：普通校验仍能识别历史 v1 正文，但不会将其视为当前契约；`--dispatch-ready` 明确拒绝 v1，要求迁移到 v2。未知版本、多个混合版本标记、缺失标记或类型不匹配均不通过。新表单、渲染器和路线图只生成 v2，不提供旧参数的公开别名。

### 公共字段

| 字段 | 必须说明的内容 |
| --- | --- |
| 目标 | 用户结果或工程交付物，以及完成后的可观察信号 |
| 范围与非目标 | 包含项、排除项、受影响的数据、权限和兼容边界 |
| 依赖 | 前置 Issue、Blocked by、ADR、外部条件；没有则写“无” |
| 环境 | 平台、版本、渠道、架构、权限、数据集和工具链；不适用项写明原因 |
| 复现或执行步骤 | 最小复现、实现或验证步骤、命令和夹具；只包含脱敏信息 |
| 预期与验收 | 使用 `- [ ]` 列出可由命令、测试或人工步骤验证的通过条件 |
| 证据 | 普通证据逐项包含 `候选 SHA：基线 SHA：环境：命令：预期：实际：证据链接：`；标签存在且非空，未知值可暂写“待填” |
| 风险、权限与回退 | 数据/权限影响、风险等级、回退或补偿；不可逆操作必须给出审计和补偿 |
| 批准记录 | 未批准时明确写“未批准”；派发前填写批准者、批准范围、允许工具/环境、有效期和批准引用 |
| 执行约束 | 允许范围、禁止动作、停止条件、输出格式、派发状态五项 |

证据字段必须每项独占一行，使用全角或半角冒号；重复标签拒绝。只写“证据：完成”不能替代这些字段。执行前允许未知值，但派发前所有证据值必须具体且不得含未决占位。环境、平台/渠道矩阵、剩余风险和延期项去向可写带理由的“无（理由）”或“不适用（理由）”；裸“无”“不适用”和“待填”仍不通过。

Milestone 跟踪 Issue 在普通证据之外还必须有 `已合并/发布 SHA：版本：平台/渠道矩阵：批准：剩余风险：延期项去向：` 六项，不得用合并字段代替。没有延期项时明确写“无”并说明理由。

### 类型专属字段

| 类型 | 额外必填字段 |
| --- | --- |
| Feature | 用户场景与交互；兼容性与非功能要求 |
| Bug | 影响与频率；回归范围 |
| Task | 任务角色；交付物。角色覆盖实现、独立 QA、安全评审、ADR、维护、发布和待确认 |
| Milestone 跟踪 | 必交项；结项与延期规则。跟踪 Issue 仅协调、验收和归档，不直接实现子 Issue；缺少 Sub-issue、QA、证据或批准时不得结项 |

验收项必须描述可观察结果，不能只写“完成”“修复”“测试通过”。涉及失败、取消、恢复、权限或安全边界时，必须列出对应负例。

### 执行约束

每项 Issue 的 `执行约束` 必须包含：

```text
允许范围：仅本 Issue 声明的文件、命令、环境和权限。
禁止动作：不得修改无关文件、访问未授权资源，或执行未经授权的生产、发布、GitHub 管理、外部系统写入；包括 roadmap.py --apply、Issue/Milestone/标签变更和凭据操作。
停止条件：验收歧义、范围冲突、缺少权限或检查失败且无法定位时，停止并记录。
输出格式：变更摘要、验证命令、预期与实际结果、候选 SHA、剩余风险。
派发状态：草稿
```

Issue 可以补充更严格的限制，但不能删除这五项。`禁止动作` 至少必须明确覆盖未经授权的生产、发布、GitHub 管理、外部系统写入和凭据操作。`派发状态` 在草稿阶段写 `草稿`；只有维护者完成审批并明确改为 `就绪` 后，才能通过 `--dispatch-ready` 纯结构预检；预检不设置标签，也不授予执行权限。

## 写作与标题

- 标题描述行为、交付物或故障现象。类别使用原生 Issue Type，步骤与验收写入正文。标签使用 `area:security` 这类 `分组:名称`，不使用方括号类别前缀。
- 正文记录目标和用户结果、范围与排除项、依赖、受影响的数据和权限、环境、步骤、真实预期、证据路径及失败恢复。Bug 额外列最小复现、实测、预期和受影响版本。
- PR 待合并为完整实现时用 `Closes #123`，部分完成、任意长期跟踪或验收只用普通引用。PR 必须映射 Issue 验收项，并记录候选 SHA、基线 SHA 和未验证项。
- 网页创建 Issue 时使用表单。空白 Issue 配置只对无写权限用户隐藏；有写权限用户和 API 仍可创建，必须进入 triage 校验。表单的 `required` 只保证字段非空，不代表契约通过；表单自动添加 `needs:triage`。API 创建的合法 Issue 在 `opened`/`reopened` 事件中缺少该标签时由 triage 补加；人工 `unlabeled` 后不得立即加回，`edited`/`labeled` 也不无条件补标签。校验失败添加 `contract:invalid`，修复后移除并更新旧错误评论。
- 正文只允许契约定义的章节和表单生成的“契约标记”章节。额外的授权、审批或执行说明必须写入对应规范字段，不能用未知标题覆盖或补充 canonical 契约。

## `dispatch:ready` 准入

`dispatch:ready` 不是内容完整性的展示标签，也不单独构成授权。未来派发控制器只有同时满足以下条件才能认领并设置该状态标签：

1. v2 契约校验通过，类型与字段完整；使用 `--dispatch-ready` 确认证据、批准和执行约束没有 `待填`、`待填写`、`待评审`、`待定`、`待确认`、`待补充`、`待完善`、`待实现`、`稍后提供`、`后续补充`、`稍后填写`、`草稿`、`TBD`、`TODO` 或 `FIXME` 等未决占位。
2. Blocked by 已清空，前置验收已冻结。
3. `批准记录` 只包含五个规范字段，不使用额外 prose 追加授权。批准者使用 `@GitHub 登录`，有效期使用 `YYYY-MM-DD`，批准引用使用 Issue/PR 编号或 GitHub 链接；不能使用 `无`、`未批准`、`未获批准`、`待批准`、`不适用`、`none`、`N/A`、`任意`、`所有`、`永久` 等空泛、未批准或过度宽泛值。控制器还必须核对批准者身份、批准引用和批准范围与允许范围的一致性。
4. `派发状态` 明确为 `就绪`；高风险 Issue 已有显式授权、回退或补偿，没有授权不得派发。
5. 执行者使用独立 worktree，基线与候选 SHA 可追溯；有效租约和当前 epoch 已由协调器校验。
6. 不包含密钥、用户数据、生产凭据或商业受限夹具。

当前任务派发尚未启用，triage 会移除人工添加的 `dispatch:ready`；标签存在不代表以上条件已经通过，更不代表执行者获得权限。

执行中遇到验收歧义、范围冲突、权限不足、依赖变化或无法解释的检查失败时，必须停止并更新 Issue，不得自行扩大范围或把未经独立验证的工具输出解释为通过。

普通校验只证明结构完整，不证明内容已批准或可派发。`--dispatch-ready` 也只是 v2 纯结构预检；它检查格式、日期、引用形态、重复字段、证据和未决占位，但不能证明批准者身份、引用真实性、范围语义、依赖状态、租约或 epoch，也不会设置标签或授予执行权限。只有未来协调器完成这些运行时核对后，才可设置 `dispatch:ready` 并派发；当前任务派发尚未启用，人工添加标签会被 triage 移除。路线图导入的草稿保留 `派发状态：草稿` 和 `待补充` 字段；只有维护者补全并改为 `就绪` 后，才能通过结构预检。

## 标签同步与校验

- `python3 tools/governance/roadmap.py --check-labels` 本地校验清单 schema、颜色、描述长度、唯一性、映射引用和表单标签，不访问网络。
- `python3 tools/governance/roadmap.py --check-remote OWNER/REPO` 只读回读远端标签、主规则集、任务分支规则集和仓库基本设置，报告漂移，不修改远端。默认不检查 Actions administration 权限并明确标为未验证；具备 Administration read 的维护者或 App 可加 `--include-admin`（别名 `--require-admin`）完整核验，`--require-full-ruleset` 可单独强制核验 bypass actors。定时工作流不证明 administration 权限已核验。
- 同步只向 Labels API 发送 `name`、`color`、`description`。`rename_from` 表示稳定迁移：新旧名称同时存在时 fail closed；仅旧名称存在时，先查询其关联 Issue，非零关联不得 PATCH，零关联才允许以 `new_name` 重命名。所有重命名预检完成后才执行写入，不擅自删除。
- 既有 Issue 只移除“受管且不再需要”的 area/work 标签，逐项 DELETE；保留人工标签、未知标签、`risk:` 和 `dispatch:` 等状态标签。不得根据正文猜测或移除人工分类。

## 导入与校验

- `python3 tools/governance/roadmap.py` 预览路线图。
- `python3 -m unittest discover -s tools/governance -p 'test_*.py'` 校验契约渲染器、版本兼容、证据、标签和路线图导入正文。
- `python3 tools/governance/check_issue.py --type Task path/to/issue.md` 校验单份 Issue 正文；类型可为 `Feature`、`Bug`、`Task` 或 `Milestone`。提交候选前可加 `--dispatch-ready` 做纯结构预检，同时检查 v2、批准记录、`派发状态：就绪`、证据和未决占位；它不授权、不设置标签、不触发派发。
- `roadmap.py --apply` 只为新 Issue 生成契约正文，不自动改写既有 Issue 历史。导入正文明确标记为草稿；环境、步骤、风险和批准记录补全前不得通过 `--dispatch-ready` 结构预检，也不得由协调器设置 `dispatch:ready`。路线图未提供可靠角色元信息时，Task 角色写 `待确认`，由维护者确认后派发。既有 Issue 被认领前，由维护者或控制器补全契约并记录版本；升级时必须保留 `<!-- polarark-seed:CODE -->`，否则下次导入可能创建重复 Issue。

## 正反例

不合法：

```text
实现 Vault 解锁。
```

结构不完整（不合法）：

```text
## 目标
实现 Vault 解锁。
## 预期与验收
测试通过。
```

证据不完整（不合法）：

```text
## 证据
完成
```

以下仅展示关键字段的写法，不是可直接通过校验的完整 Issue；完整正文还必须包含全部公共字段、类型专属字段、批准记录和契约标记：

```text
## 目标
用户在主密码和设备保管秘密均正确时解锁 Vault；错误口令、篡改和密钥缺失时保持锁定。
## 范围与非目标
交付双秘密解锁、错误状态和审计事件；不包含同步和硬件保护器扩展。
## 预期与验收
- [ ] 正确口令与保管秘密解锁成功。
- [ ] 错误口令、篡改密文和缺失密钥均被拒绝且不泄露明文。
## 证据
候选 SHA：待填
基线 SHA：待填
环境：待填
命令：待填
预期：待填
实际：待填
证据链接：待填
## 执行约束
允许范围：vault crate、对应测试和本 Issue 文档。
禁止动作：不得修改发布密钥、同步格式或无关模块。
停止条件：验收定义冲突、缺少测试向量或安全测试失败时停止。
输出格式：变更摘要、测试命令、预期/实际、候选 SHA、剩余风险。
```

## 里程碑结项

里程碑计划先写目标、必交项、验收和未完成项处理。进入结项时，所有必交项合入，QA 归档候选与发布 SHA、版本、平台/渠道矩阵、证据链接、批准、剩余风险和去向。延期项移入下一里程碑并保留历史，完成后先关闭跟踪 Issue，再关闭原生 Milestone。

实现与测试同步认领，独立 QA 可提交测试向量、负例和性能基线。验收回执绑定 SHA、策略版本和动作为可复现证据。涉及安全契约的渠道，QA 未通过时不启用发布。

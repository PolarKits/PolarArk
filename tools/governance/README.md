# GitHub 治理引导

本目录保存 Issue 契约、标签、路线图和 GitHub 配置的本地样板。除明确写出的 `--apply` 和远端迁移命令外，默认命令只读或只生成本地预览；远端写入只由维护者在批准窗口内执行。

## 本地校验

- `python3 tools/governance/roadmap.py` 校验并预览产品和发布路线图，`--milestone M00` 用于预览单个阶段。
- `python3 tools/governance/roadmap.py --check-labels` 校验标签清单、路线图映射和表单引用，不访问远端。
- `python3 tools/governance/roadmap.py --check-remote OWNER/REPO` 只读比较远端标签、主规则集、任务分支规则集和仓库基本设置；需要有效 GitHub 认证，不写入远端。默认不请求 Actions administration 权限端点，并明确将该检查标为未验证。需要完整核验时由具备 Administration read 的维护者或 App 显式运行 `--check-remote OWNER/REPO --include-admin`（别名 `--require-admin`）；`--require-full-ruleset` 可单独要求两套规则集的 bypass actors 必须可读。
- `python3 tools/governance/check_issue.py --type Task path/to/issue.md` 校验单份 v2 Issue 正文；省略路径时从标准输入读取。类型支持 `Feature`、`Bug`、`Task` 和 `Milestone`。提交候选前可加 `--dispatch-ready` 做纯结构预检，同时检查批准记录、`派发状态：就绪`、证据字段和未决占位。
- `python3 -m unittest discover -s tools/governance -p 'test_*.py'` 校验 Issue 契约、四类表单对应的章节结构、路线图生成正文和本地治理配置。
- `python3 -m json.tool tools/governance/main-ruleset.json`、`task-branches-ruleset.json` 和 `repository-settings.json` 用于检查 JSON 语法。

`--dispatch-ready` 只是 v2 结构预检，不能证明批准者身份、引用真实性、范围语义或 Blocked by 已清空。即使预检通过，也不会授予执行权限、设置标签或触发任务派发。`dispatch:ready` 是未来协调器完成批准身份/引用/范围、依赖、租约与 epoch 校验后才可设置的状态标签，标签本身不授权；当前任务派发尚未启用，人工添加会被 triage 移除。

定时 `governance-drift` 工作流使用默认只读模式，不证明 Actions administration 权限已核验；该权限须由 privileged 人工或 App 显式执行 `--include-admin` 检查。规则集响应省略 `bypass_actors` 时，默认模式报告未验证警告，严格模式非零退出，不将其误报为配置漂移。

## 当前控制状态

任务派发尚未启用。当前没有调度器、机器级租约、心跳或 fencing，所有认领、交接、撤销和合并按 [开发手册](../../docs/runbooks/development.md) 的人工审计流程执行；机器级协调仍由 M00 #4 实现。

自动合并的期望值为关闭。独立 verifier、隔离 worker、门禁负例、机器级租约/fencing 和 M00 #6 独立 QA 验收前不得开启；高风险工作始终人工合并。`dispatch:ready` 标签不改变这一状态。

## 配置样板

- `main-ruleset.json` 保护默认分支：active、无 bypass、PR、squash、线性历史、严格必需检查、review thread resolution，并显式声明 `require_extra_approval_for_unattributed_changes: true`。唯一当前必需检查是 GitHub Actions 的 interim CI；独立 verifier 完成前不得称其为独立门禁。
- `task-branches-ruleset.json` 保护 `refs/heads/issue/*`，只启用 deletion 与 non-fast-forward，无 bypass。任务分支统一使用扁平名称 `issue/<n>-e<epoch>-<machine-id>`；人工阶段的 epoch 与机器标识只用于审计。
- `repository-settings.json` 是期望设置源，不是可直接提交给单个端点的 API body。`repository` 字段映射仓库更新端点；`actions.default_workflow_permissions` 与 `actions.can_approve_pull_request_reviews` 映射 Actions workflow permissions 端点；`actions.sha_pinning_required` 映射 Actions permissions 端点。
- `.github/CODEOWNERS` 将关键路径映射到当前唯一管理员。规则集保持 `require_code_owner_review: false`；这是单账户阶段的通知与责任映射，不是自批准门禁。第二个可信身份到位后再评估强制 review。
- `.github/SECURITY.md` 定义支持版本、范围、私密报告和协调披露。远端必须启用 GitHub Private Vulnerability Reporting 后再复验路线。

## 远端迁移顺序

以下步骤会改变 GitHub 资源，本包不执行；只有维护者完成批准后按顺序操作。

1. 合入治理工具和文档，运行本地单测、JSON 校验、`--check-labels` 与 `git diff --check`。先确认 v2 契约和标签工具已就位。
2. 只读快照当前仓库设置、Actions 权限、规则集 ID、标签和活跃 Issue 契约；确认回滚路径和审计记录位置。
3. 先应用 `repository-settings.json`：关闭自动合并，保留合并后删除分支，确保 Actions 默认只读、禁止自动批准 PR 并要求完整 SHA 固定。
4. 按名称找到现有 `PolarArk protected main` 规则并原位更新，保留规则 ID；不要创建同名重复规则。确认 active、无 bypass、PR/squash/线性历史/严格检查和 unattributed changes 字段与样板一致。
5. 创建 `PolarArk protected issue task branches` 规则，确认仅匹配 `refs/heads/issue/*` 且只有 deletion 与 non-fast-forward。
6. 启用 GitHub Private Vulnerability Reporting，确认 GitHub 识别 `.github/SECURITY.md` 与 `.github/CODEOWNERS`，并保持 code-owner review 为 false。
7. 在维护者批准后迁移活跃 Issue 到 v2 和 `dispatch:ready` 标签体系；迁移期 triage 同时移除旧 `ai:ready`，保留稳定 seed 标记和历史证据，不批量改写已完成记录。
8. 用 `--check-remote OWNER/REPO` 回读漂移，并完成失败检查、同名伪造检查、过期回执、新 SHA、直接推送 `main`、强推/删除任务分支等负例。
9. 只有在 M00 #3、#4、#6 及相应独立 QA 全部验收后，才由维护者另行决定是否开放低风险自动合并或任务派发。

`roadmap.py --apply PolarKits/PolarArk --milestone M00` 会显式写入目标仓库，仅限维护者单机串行的一次性引导或修复操作。首次切换只导入 M00，验收后可移除筛选项分批导入；本地 journal 只是恢复提示，不是跨机互斥，也不得替代派发租约。

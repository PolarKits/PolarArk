# GitHub 治理与独立复核

适用于公开产品仓 `PolarKits/PolarArk`。GitHub Issue 与 PR 是唯一持久事实源，保存范围、批准、候选 SHA、验收、证据和合并结果；阶段验收与独立 QA 状态由 Issue 跟踪。

## 当前状态与信任边界

- 基础 `main` 规则集处于 active、无 bypass，要求 PR、squash、线性历史、严格必需检查和 review thread resolution。它提供基础合并边界，不等于独立验证已经完成。
- 当前采用**人工审计流程**：维护者指定单一执行者，执行者使用独立 worktree，所有认领、交接、撤销和合并由人工记录与核对。仓库内没有已启用的调度器、任务派发、机器级租约或 fencing。
- `--dispatch-ready` 只是 CLI 对 v2 Issue 正文的纯结构预检，检查批准、证据和执行约束的格式与完整性；它不授予执行权限，不读取或设置 GitHub 标签，也不触发任务派发。
- `dispatch:ready` 是未来协调器完成批准身份、批准引用、范围、依赖、租约与 epoch 校验后才可设置的状态标签，标签本身不授予执行权限。当前任务派发尚未启用，人工添加该标签会被 triage 移除。
- GitHub Actions 聚合检查是 interim CI，不是独立可信根。独立 verifier 与隔离 worker 仍由 M00 #3 实现；机器级租约、心跳和 fencing 仍由 M00 #4 实现；Vault 威胁模型由 M00 #5 完成；M00 #6 独立 QA 通过后才会结项。
- 自动合并的期望值为关闭。独立 verifier、隔离 worker、门禁负例、机器级租约/fencing 和独立 QA 验收前不得开启；高风险工作始终由维护者显式合并。
- 本文件只治理项目推进。产品自身的智能功能、模型安全、授权与隐私边界仍由产品安全和产品规划文档维护，不因治理术语整理而删除或改写。

## 角色与单账户例外

| 主体 | 权限与职责 |
| --- | --- |
| 人类维护者 | 唯一 GitHub 人类账户，持组织管理权，批准里程碑、修改治理策略以及例外和发布。账号 2FA 和凭据用设备管理 |
| 开发执行 | 获授权执行者使用统一 Issue 文件、版本化任务契约和独立 worktree；按角色使用短时凭据。可提交候选分支/PR，仅在授权范围认领 |
| 独立 QA | 由非实现角色在干净 checkout 和独立执行环境中复验同一基线 SHA 与候选 SHA，记录环境、命令、预期、实际、证据和剩余风险 |
| GitHub 托管 Actions | 对 PR 运行公开无秘密测试，默认 token 只读，固定 action 到完整 SHA，无持久 Git 凭据。在主仓运行但不作独立可信根 |
| 独立 worker/verifier | 由维护者控制的治理仓固定 verifier、测试向量和镜像摘要。构建候选代码在临时 VM 或同等隔离环境，使用只读源码和离线夹具，禁止接触主机密钥、签发私钥、云元数据或生产网。当前尚未完成 |
| 发布身份 | 独立环境或外部签名服务，从保护分支的指定提交构建、签名及 attest；商店、官网下载和 Server 凭据各自最小化。按平台验证环境审批是否适用 |

GitHub 单账户无法批准自己的 PR。当前必需批准数为 0、`require_code_owner_review` 为 `false`、`require_last_push_approval` 为 `false`，是单人阶段的明确例外，不伪造独立人工批准。`.github/CODEOWNERS` 只建立关键路径的责任映射和通知；出现第二个可信审核身份后，再评估启用强制 code-owner review、非作者批准和 last-push approval。

单账户下的独立 QA 是**技术独立性**：QA 必须与实现角色分离，从候选 SHA 重新获取源码和锁定依赖，不依赖实现者的未提交产物，在独立环境重跑验收并保留可复现证据。它不等同于第二名人类批准，也不能替代发布前的第二可信身份或独立 verifier。

## Issue 启动与接力

1. 读取根目录 `AGENTS.md`、目标 Issue、前置依赖、契约版本、批准记录、允许范围和已有候选 SHA。缺少批准、范围冲突或验收歧义时停止。
2. 人工确认没有其他执行者正在写同一 Issue，并在 Issue 中记录认领事件。当前没有机器级租约，维护者的单一写者指定是唯一并发边界。
3. 从已核对的基线创建独立 worktree。任务分支统一使用扁平名称 `issue/<n>-e<epoch>-<machine-id>`，例如 `issue/123-e1-buildbox-a`；不再使用额外斜杠。人工阶段由维护者分配 `epoch` 和 `machine-id`，它们只是审计标识，不是已实现的 fencing token。
4. 在 Issue 中记录基线 SHA、候选 HEAD、环境、命令、预期、实际、证据链接和未验证项。基线或批准范围变化时停止并重新核对。
5. 接力时旧执行者先停止写入并归档 HEAD、测试结果和待办；新执行者 fetch 后重新核对基线、HEAD、批准摘要和依赖，再以新 `epoch` 创建分支。禁止强推或删除他人任务分支。

任务分支规则集只对 `refs/heads/issue/*` 启用 deletion 与 non-fast-forward 保护。它防止误删和强推，但不提供原子认领、心跳或旧 epoch 写入拒绝；这些能力仍由 M00 #4 实现。

## 人工控制最小流程

| 动作 | 最小流程 | 必须记录 |
| --- | --- | --- |
| 暂停 `pause` | 停止新认领；让在途写入到达已记录的安全点，或立即停止；保持自动合并关闭 | 暂停范围、操作者、时间、在途状态和恢复条件 |
| 恢复 `resume` | 确认范围、批准、依赖、候选 SHA 和检查未变；规则和设置已恢复；旧 epoch 不得复活，必要时以新 epoch 重新认领 | 恢复依据、新 epoch、检查结果和剩余风险 |
| 撤销 `revoke` | 停止新写入；等待在途操作完成或取消；使旧 epoch 失效；如需立即收回 GitHub 写能力，回收凭据并核对 GitHub 审计记录 | 撤销原因、旧 epoch、凭据处理、在途结果和证据 |
| 接力 `handoff` | 旧执行者释放写权并归档 HEAD；新执行者 fetch、复验、记录批准摘要，再以新 epoch 接手 | 旧/新执行者、base/HEAD、测试结果、待办和交接链接 |
| 紧急绕过 `break-glass` | 先暂停并撤销活跃写入；创建 break-glass Issue，记录原因、范围、候选 SHA、风险、临时规则变更和恢复条件；维护者做最小临时变更；操作后立即恢复规则和设置、回读、重跑检查、归档证据，再以新 epoch 恢复 | 前后规则/设置、原因、范围、候选 SHA、有效期、恢复时间、复验结果和批准 |

当前没有机器级 fencing，`revoke` 不能只靠修改分支名或口头约定；必须人工停止执行、回收必要凭据并核对远端审计。机器级强制撤销和旧 epoch 拒绝由 M00 #4 验收。

每次控制动作写一条结构化审计事件，并镜像到对应 Issue 或 PR。最小审计字段为：时间、仓库、Issue、动作、操作者、租约/epoch（人工阶段可为手动标识）、分支、基线 SHA、候选 HEAD、契约摘要、批准摘要、原因、前后状态、结果、证据链接和剩余风险。审计内容不得包含秘密或真实用户数据。

## 自动合并与派发门禁

自动合并必须保持关闭，直到同时满足以下条件：

1. M00 #3 的独立 verifier、隔离 worker 和候选篡改负例通过，必需检查绑定预期独立 App；失败、同名伪造、过期回执、新 SHA 和直接推送 `main` 均有阻断证据。
2. M00 #4 的原子认领、幂等重试、心跳过期、旧 epoch fencing、暂停/恢复和协调器失效流程通过。
3. M00 #6 对同一基线和候选 SHA 完成独立 QA，并归档正常路径与负例证据。
4. 批准有效、范围未变、Blocked by 已清空、检查成功且来源可信、候选仍是当前 SHA；自动推进预算未耗尽。
5. 仅低风险工作可由维护者明确授权自动合并；高风险工作始终人工合并。

出现全局暂停、撤销、break-glass、协调器或 verifier 不可用、批准/依赖/检查不确定时，自动合并立即保持关闭，不得自动扩大权限。任务派发当前未启用；本流程不构成调度器授权。

## 部署与变更

- `tools/governance/repository-settings.json` 是仓库与 Actions 期望设置源；`main-ruleset.json` 和 `task-branches-ruleset.json` 是分支规则样板。远端应用顺序见 [治理引导](../../tools/governance/README.md)。
- 独立 App 先验证来源绑定、失败、过期回执、候选篡改验收基线和当前 SHA 可合并，再加入正式必需检查。验证候选代码不得接触签发私钥，发布从受保护提交另行构建和验签。
- `.github/SECURITY.md` 定义私密漏洞报告和协调披露；远端须启用 GitHub Private Vulnerability Reporting 后复验。CODEOWNERS 在第二可信身份到位前不强制 review。
- 一次性审计、试验日志和临时评审意见保存在仓库外，交付所需证据链接到对应 Issue 或 Actions 运行。

[GitHub Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) · [Checks API](https://docs.github.com/en/rest/checks/runs) · [App 安装身份](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation) · [Actions 安全用法](https://docs.github.com/en/actions/reference/security/secure-use)

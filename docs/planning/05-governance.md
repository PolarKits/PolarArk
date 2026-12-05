# GitHub 治理与独立复核

适用于公开产品仓 `PolarKits/PolarArk`。阶段验收和独立 QA 状态由 GitHub Issue 跟踪。

## 目标权限和工作流

| 主体 | 权限与职责 |
| --- | --- |
| 人类维护者 | 唯一 GitHub 人类账户，持组织管理权，批准里程碑、修改治理策略以及例外和发布。账号 2FA 和凭据用设备管理 |
| 开发执行 | Codex CLI、Claude Code、Antigravity、ZCode 使用统一 Issue 文件、版本化任务契约和独立 worktree；按角色发短时凭据。可提交候选分支/PR，仅在授权范围认领 |
| GitHub 托管 Actions | 对 PR 运行公开无秘密测试，默认 token 只读，固定 action 到完整 SHA，无持久 Git 凭据。在主仓运行但不作独立可信根 |
| 独立 worker | 由维护者控制的治理仓固定 verifier、测试向量和镜像摘要。构建候选代码在临时 VM 或同等隔离环境，使用只读源码和离线夹具，禁止接触主机密钥、签发私钥、云元数据或生产网 |
| Verifier GitHub App | 仅安装指定产品仓。Contents/Pull requests/Metadata read、Checks write，签发层与候选运行器隔离。App 安装 token 只在签发层持有，Checks 必需项绑定预期 App ID，无常设 bypass |
| 调度/合并身份 | 与 App 签发分离。按已批准 Issue 执行并更新接力记录。常规低风险合并走必需检查，高风险附显式维护者授权。使用 GitHub merge API 的 `sha` 参数锁当前候选 |
| 发布身份 | 独立环境或外部签名服务，从保护分支的指定提交构建、签名及 attest；商店、官网下载和 Server 凭据各自最小化。按平台验证环境审批是否适用 |

GitHub App 是签发身份，worker 是执行位置，两者配合。保留规则的必需人类 Approvals 为 0。GitHub 单账户无法批准自己的 PR。自动测试合并不伪造人工批准。GitHub Free 组织下按公开仓可用能力部署。需要私有仓和服务器强制分支管控时，先核验付费计划限制。 [GitHub Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) · [Checks API](https://docs.github.com/en/rest/checks/runs) · [App 安装身份](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation)

### 状态与信任

- Webhook 校验原始请求签名和仓库 ID，重放去重；首版也可由可信 worker 使用只读 PR API 定时取任务。读取 repo ID、PR、base SHA、head SHA、候选合并点、策略版本和 Issue 验收摘要；回执同时绑定这些数据和产物 digest。校验前后复查。基线变更触发失效与复验，严格 required check 要求候选跟进 base。候选不可定义 verifier 的条目选择、成功条件和版本。发布前在已合并 SHA 独立复验。
- 所有代码执行和 fixture 在隔离环境；签发服务依据受控测试控制器的结构化结果签发，任何缺失、超时、失败和证据无法验证均不得 success。保护 App 身份之外还要测试候选伪造结果、篡改受信路径和直接向 main 推送。仓主仍能修改规则，变更审计和独立信任域决定承诺。
- Issue 标签不替代审批。调度器先校验 Issue 类型、契约版本和必填字段，再校验批准者、批准正文摘要、允许工具和范围；`ai:ready` 必须由调度器在批准记录通过后设置，不能由执行者自行添加。使用事务型租约、心跳及递增 fencing epoch，状态由机器对 Issue ID 与分支串行认领。交接时记录 Issue、base/HEAD SHA、分支、测试结果、待办和租约；新机 fetch、验证再接手。调度器再检查 epoch 才接受写入。
- 配置变更和涉及 Vault、许可、供应链、发布的 PR 走维护者显式授权。未授权时只停留候选。普通测试、修复、复核可自动；测试代理根据验收定义先写用例并与实现并行。GitHub Actions 不在带秘密的特权事件中检出候选代码。 [Actions 安全用法](https://docs.github.com/en/actions/reference/security/secure-use) · [构建溯源](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations)

## 部署与变更

- 基础 Ruleset 强制 PR、squash、当前提交的来源绑定检查及无常设 bypass。只读 Actions token 不允许自动批准 PR。部署样板及命令见 [治理引导](../../tools/governance/README.md)。
- 独立 App 先验证来源绑定、失败、过期回执、候选篡改验收基线和目前 SHA 可合并，再加入正式必需检查。验证候选代码不得接触签发私钥，发布从受保护提交另行构建和验签。
- 一次性审计、试验日志和模型意见保存在仓库外，交付所需证据链接到对应 Issue 或 Actions 运行。

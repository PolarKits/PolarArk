# PolarArk 开发约定

## 四项开发原则

本节采用受 Andrej Karpathy 对 AI 编码问题的观察启发的四段式。 [四项原则的整理来源](https://github.com/multica-ai/andrej-karpathy-skills)

1. **先思考，再编码。** 用户输入可能包含错误、冲突或遗漏。先核对代码、Issue、ADR 和实际证据，再给出独立结论。表述影响结果的假设和取舍。遇到明确矛盾时说明理由；可逆且影响有限的选择可以说明假设后推进。对话保持专业，不吹捧、逢迎或讨好用户。改动依据证据、目标和授权，不能因迎合而随意更改。
2. **简单优先。** 选择能完整满足目标、安全要求与现有契约的最简单方案。优先复用现有实现，按需要引入接口、依赖与配置。未来需求有明确证据时再扩展。
3. **精准修改。** 将每个改动与当前目标对应。遵守现有结构和命名，保留无关行为、格式和用户未提交的变更。清理本次修改产生的失效代码与链接；独立问题进入对应 Issue。
4. **按可验证目标推进。** 把任务拆成带通过条件的步骤，先确认基线。修缺陷时在可行处先复现，开发与独立 QA 并行。对候选 SHA 运行适用检查，从失败证据定位并复验，记录已通过、仍未验证与实际阻塞。

## 每次启动

1. 从仓库根目录读取 `AGENTS.md` 和目标路径适用的说明。核对 `git status --short --branch`、远程基线、当前分支和未提交改动。Claude Code 与 Gemini CLI 的入口文件均导入本页。
2. 定位明确指定或已获授权派发的 GitHub Issue。读取正文、评论、里程碑、Blocked by、关联 PR 与交接证据。任务编号可用 `gh issue view <编号> --comments` 确认。核对 Issue 类型、契约版本和 `ai:ready` 授权；缺少必填字段时停止并请求维护者补全，批准记录只能由维护者填写，执行者不得自行授权或派发。没有明确任务时，查看当前里程碑的可执行项与阻塞；按已获授权的优先级继续，缺少关键决策时说明阻塞。
3. 在独立 worktree 确认目标基线，按 Issue 写清范围、实现步骤、验证方式与候选 SHA。需要校验 Issue 正文时运行 `python3 tools/governance/check_issue.py --type <Feature|Bug|Task|Milestone> <文件>`；自动派发前加 `--ai-ready`。需要阶段背景时读 [交付路线图](docs/planning/04-roadmap.md)，需要本地命令时读 [开发手册](docs/runbooks/development.md)。
4. 将命令、环境、结果、候选 SHA 与剩余事项写入工作允许的 Issue 或 PR，换机时交接这些信息。完成态由独立 QA 与 CI 证据支持，按阶段更新 GitHub 和 README 的已验证进展。

## 项目边界

- 使用真实提交身份并保留可追溯来源。重要设计记 ADR。公共 API 注释说明契约、失败、取消和所有权，unsafe 块附 SAFETY 说明。
- 所有发布渠道按各自组合根和依赖图构建。Serial 只在桌面直装启用。各渠道共用 Vault 格式和安全策略，遵守 [全渠道安全契约](docs/planning/08-channel-security.md)。
- 密钥、用户数据、生产凭据与商业受限夹具留在仓库外。候选 PR 无权管理发布密钥与独立 verifier。
- 遵守 [文件骨架与命名规范](docs/planning/10-repository-layout.md) 和 [GitHub Issue 与 Milestone 规范](docs/planning/09-github-issues.md)。临时分析、模型输出与日志留在仓库外，已采纳的结论更新到对应正式文档。
- 根 `README.md` 面向项目读者，维护项目介绍、当前里程碑、已验证进展和必要入口。完成态以 GitHub Issue、发布或 CI 证据为准。开发步骤、详细设计和操作手册写入对应文档。

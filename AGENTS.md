# PolarArk 开发约定

- 从关联 Milestone 和已确认验收的 Issue 开始。为每个任务创建独立 worktree，确认目标基线并记录候选 SHA。
- 实现和独立 QA 并行。把交互步骤、夹具、运行命令、预期和结果写入 Issue 或 PR，换机时将候选 SHA 与剩余工作交接。
- 真实提交身份与可追溯来源。重要设计记 ADR，公共 API 注释说明契约、失败、取消和所有权，unsafe 块附 SAFETY 说明。
- 所有发布渠道按其组合根和依赖图构建。Serial 只在桌面直装启用。核心与安全边界见规划。
- 密钥、用户数据、生产凭据与商业受限夹具不提交到产品主仓。候选 PR 无权管理发布密钥与独立 verifier。

- 遵守 [文件骨架与命名规范](planning/10-repository-layout.md) 和 [GitHub Issue 与 Milestone 规范](planning/09-github-issues.md)。
- 临时分析、模型输出、验证日志和反复生成的报告放在仓库外。已有正式文档能承载的结论直接更新来源文件。
- 根 `README.md` 面向项目读者，维护项目介绍、当前里程碑、已验证进展和必要入口。完成态以 GitHub Issue、发布或 CI 证据为准。开发步骤、详细设计和操作手册写入对应文档。

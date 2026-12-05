# 本地开发

使用根目录 `rust-toolchain.toml` 固定的 Rust 和 `.fvmrc` 固定的 Flutter。Flutter 的平台 SDK 和构建依赖按目标系统安装。目录职责、crate 和文件命名见 [仓库骨架](../planning/10-repository-layout.md)。

## 构建与测试

从仓库根目录运行 Rust 检查。Dart 包在各自目录解析锁定的依赖。

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
(cd apps/shared && flutter pub get --enforce-lockfile && flutter test)
(cd apps/desktop && flutter pub get --enforce-lockfile && flutter run -d linux)
```

桌面入口在 `apps/desktop`，移动入口在 `apps/mobile`，共享 Flutter 界面在 `apps/shared`。改变宿主或发布渠道时按 [发行规划](../planning/06-distribution.md) 验证对应的安装、签名和能力边界。

## 提交

工作从 GitHub Issue 和独立 worktree 开始。建 PR 时写明候选 SHA 和实际验证结果。产品概况与已证实的阶段进度更新到 [项目 README](../../README.md)，执行证据保存在 Issue、PR 或 Actions。

[Issue 与 Milestone 规范](../planning/09-github-issues.md) · [治理引导](../../tools/governance/README.md)

## 启动 AI 开发会话

在仓库根目录启动工具，然后指定 GitHub Issue 编号、实施或复核角色，以及已有的候选 SHA 或交接链接。

| 工具 | 项目规则入口 | 检查已加载内容 |
| --- | --- | --- |
| Codex | 自动发现根目录 `AGENTS.md` | 新会话中确认项目规则及当前任务 |
| Claude Code | `CLAUDE.md` 导入 `AGENTS.md` | `/context all` 查看项目说明 |
| Gemini CLI | `GEMINI.md` 导入 `AGENTS.md` | `/memory show` 查看展开的内容 |
| 其他工具 | 在首条消息中明确要求读取根目录 `AGENTS.md` | 确认工具读取了文件并按最新 Issue 继续 |

可用同一条启动指令接力开发或复核。

> 读取仓库根目录的 AGENTS.md。读取 GitHub Issue #N、前置依赖及已有候选 SHA。按该 Issue 的验收执行实现或独立复核，报告实际证据与未完成项。

[Codex 项目说明](https://developers.openai.com/codex/guides/agents-md) · [Claude Code 项目说明](https://code.claude.com/docs/en/memory) · [Gemini CLI 项目说明](https://geminicli.com/docs/cli/gemini-md/)

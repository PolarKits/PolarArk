# 本地开发

使用根目录 `rust-toolchain.toml` 固定的 Rust 和 `.fvmrc` 固定的 Flutter。Flutter 的平台 SDK 和构建依赖按目标系统安装。目录职责、crate 和文件命名见 [仓库骨架](../../planning/10-repository-layout.md)。

## 构建与测试

从仓库根目录运行 Rust 检查。Dart 包在各自目录解析锁定的依赖。

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
(cd apps/shared && flutter pub get --enforce-lockfile && flutter test)
(cd apps/desktop && flutter pub get --enforce-lockfile && flutter run -d linux)
```

桌面入口在 `apps/desktop`，移动入口在 `apps/mobile`，共享 Flutter 界面在 `apps/shared`。改变宿主或发布渠道时按 [发行规划](../../planning/06-distribution.md) 验证对应的安装、签名和能力边界。

## 提交

工作从 GitHub Issue 和独立 worktree 开始。建 PR 时写明候选 SHA 和实际验证结果。产品概况与已证实的阶段进度更新到 [项目 README](../../README.md)，执行证据保存在 Issue、PR 或 Actions。

[Issue 与 Milestone 规范](../../planning/09-github-issues.md) · [治理引导](../../governance/README.md)

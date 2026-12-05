# PolarArk · 极地方舟

本地优先的跨平台运维与数据工作台。以资产为中心管理数据库、远程会话、文件、隧道、笔记和凭据。

- [产品、技术与发布规划](planning/README.md)
- [治理引导与 Issue 种子](governance/README.md)

## 开发

工具链固定为 Rust 1.100.1 与 Flutter 3.50.2。目录职责与命名见 [仓库骨架](planning/10-repository-layout.md)。

| 目录 | 内容 |
| --- | --- |
| `apps/desktop`、`apps/mobile`、`apps/shared` | Flutter 桌面、移动入口与共用界面 |
| `apps/server`、`apps/runner` | Rust 服务与独立执行入口 |
| `crates`、`adapters` | 领域边界、协议与平台适配器 |
| `packaging`、`tests` | 发布渠道、集成测试、夹具与兼容验证 |
| `planning`、`governance` | 项目设计、Issue 路线图和 GitHub 引导 |

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
(cd apps/shared && flutter pub get && flutter test)
(cd apps/desktop && flutter pub get && flutter run -d linux)
```

当前交付为可构建的界面和应用骨架。Vault、驱动、Rust/Dart 业务桥接和发布包按 [路线图](planning/04-roadmap.md) 进入各自的 Issue。

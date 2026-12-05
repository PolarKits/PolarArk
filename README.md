# PolarArk · 极地方舟

**一个以资产为中心的本地优先运维工作台。** 在同一个地方查看数据库、打开远程会话、管理文件，并把笔记、隧道和访问策略关联到对应资产。

PolarArk 采用 Rust 核心与 Flutter 界面。产品计划覆盖 Windows、macOS、Linux、iOS 和 Android，支持需要时通过 PolarArk Server 同步和协作。

## 产品方向

- **数据工作台** · 首批对接 PostgreSQL 和 SQLite，逐步提供大表浏览、ER 图和迁移。
- **运维连接** · 从 SSH 和 SFTP 起步，逐步加入远程桌面、文件协议和可复用的资产隧道。
- **资产与安全** · 统一管理资产、笔记与加密 Vault，规划跨设备恢复、密文同步和受控的 AI 操作。

## 项目进度

| 阶段 | 进度 |
| --- | --- |
| [M00 · 治理与安全设计](https://github.com/PolarKits/PolarArk/milestone/1) | **进行中。** Rust 工作区、Flutter 桌面与移动入口、基础分支保护与 GitHub Actions 聚合检查已建立。Linux 调试构建与共享 widget smoke test 已通过 CI；原生桌面/移动启动未纳入 CI。Vault 威胁模型、独立 verifier、多机租约、独立 QA 未完成。 |
| M01–M02 · 数据通路与 Vault | **规划中。** 验证桌面交互与大表性能，落实 Vault、资产模型和恢复。 |
| M03–M04 · 首批连接与查询 | **规划中。** 交付 SSH/SFTP 和 PostgreSQL/SQLite 工作台。 |

[查看路线图](docs/planning/04-roadmap.md) · [查看当前 Issues](https://github.com/PolarKits/PolarArk/issues) · [开发手册](docs/runbooks/development.md) · [安全政策](.github/SECURITY.md)

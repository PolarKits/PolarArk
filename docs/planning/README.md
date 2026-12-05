# 极地方舟 PolarArk

目标是本地优先的桌面运维工作台。数据、远程、文件和笔记通过统一资产入口组织。先交付 Vault、SSH/SFTP 和 PostgreSQL/SQLite，再扩展到 ER、迁移、远程桌面、密文同步与团队 Server。

| 文件 | 内容 |
| --- | --- |
| [安全架构](01-security.md) | Vault、硬件、恢复、同步信任边界、AI 与基线 |
| [数据库与桌面](02-data-desktop.md) | 数据库矩阵、ER、迁移、性能和 UI 选型实验 |
| [运维产品](03-product.md) | 资产、隧道、远程、文件、笔记、主题和语言 |
| [里程碑与 Issue](04-roadmap.md) | 16 个产品阶段及任务级、阶段级验收 |
| [GitHub 治理](05-governance.md) | 基础保护、权限与独立复核 |
| [发行渠道和 Serial](06-distribution.md) | 桌面直装、商店、移动端和鸿蒙的 10 个发行阶段 |
| [仓库拓扑](07-repository-topology.md) | 产品单仓与治理、授权拆分标准 |
| [全渠道安全契约](08-channel-security.md) | 同一 Vault、策略、加密迁移协议和渠道验收 |
| [GitHub Issue 与 Milestone 规范](09-github-issues.md) | 原生对象、依赖、表单和结项标准 |
| [文件骨架与命名规范](10-repository-layout.md) | 产品目录、语言约定、发布命名和校验 |

采用 Rust 业务核心与 Flutter/Dart 界面。桌面和移动共用设计与原生桥接约定。中文输入、无障碍、RDP 帧、虚拟表格和跨平台发布纳入验收。

安全评审贯穿 M00 起的每个里程碑。Vault 默认由主密码与自动生成的设备保管秘密共同解锁。单密码属于显式降级。远程协议和数据库连接遵循统一路由计划，AI 通过受控工具入口操作，Server 委托执行使用隔离 runner 与独立审计边界。

## 文档维护

只保留持续使用的设计、规则、路线图和操作说明。一次性调研、原始生成内容、临时方案、审计快照与重复验收表放在仓库外的可清理工作目录。运行结果留在 GitHub Issue、PR 或 Actions。被采纳的结论更新到对应正式文件，避免另写一份报告。

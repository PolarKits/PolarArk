# 仓库拓扑与构建边界

**采用混合拓扑。一个产品主仓，一个独立治理仓，商业受控组件达到条件后再拆。** 桌面、移动、Server、runner、数据库与远程/文件适配器的可公开源码先共用主仓。分发渠道、信任边界和仓库边界分别决策。同一套代码可以生成隔离的制品，公开主仓中的内容对所有访问者可读。

| 方案 | 开发 | 维护与权限 |
| --- | --- | --- |
| 一切单仓 | 资产、Vault、各端、协议和测试可在一条 PR 原子修改 | PR 能同时触及验证策略；公开仓无法按目录撤回可见性。密钥、特权验证和受限材料需要外部边界 |
| 一开始按模块多仓 | 各仓独立权限、版本和维护团队 | 取消、证书、流接口、资产 schema 或协议每次调整都需要多个 PR 和可兼容窗口。依赖发布、夹具、SBOM、工位接力与回归显著增多 |
| 产品单仓加治理仓 | 保留共用契约和原子演进，独立基础验收策略与测试数据在候选 PR 写权限之外 | 额外维护一套访问和部署记录。签发密钥、执行环境和治理仓权限仍须分别隔离 |

## 构建边界

目录与命名以 [仓库骨架](10-repository-layout.md) 为准。驱动独立成 crate，宿主按渠道组合，核心安全格式由同一实现维护。

Cargo workspace 共用锁文件、lint、元数据和工具链策略。针对每个发布目标与渠道，分别构建特定包和 feature，检查 `cargo tree -e features`、最终 SBOM、二进制依赖、entitlements 和启动能力。单次构建选择多个成员可能引起 feature 合并，发布禁用统一的 `--workspace --all-features`。商店能力通过独立组合根剔除依赖。每个商店制品均核对 Serial 依赖和入口为零，直装版另作硬件回归。Flutter/移动 C ABI 仅暴露版本化业务类型、取消、错误和所有权语义。[Cargo Workspace](https://doc.rust-lang.org/cargo/reference/workspaces.html) · [Cargo Resolver](https://doc.rust-lang.org/cargo/reference/resolver.html)

## 维护与拆分

- 多机只交换 PR、commit、Issue 和证据，每台独立 checkout/worktree 与可撤销身份。关键路径通知按 CODEOWNERS 配置；私密代码与生产签名依赖实际权限隔离。
- 主仓始终产出固定名称的聚合检查，内部按影响面分流。核心、Cargo.lock、构建制度变更扩大矩阵，夜间定时全矩阵。工作流级路径过滤可能令必需检查长期 pending。厂商授权夹具和真实数据库仅进受控 runner。 [GitHub Required Status Checks](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)
- 治理仓保管 verifier 策略及夹具，App 私钥和发布凭据由外部密钥存储保管。普通 Codex、Claude Code 等代理没有治理仓写入权限；组织唯一所有者仍是信任根，其规则改动有记录。
- 保密、分发限制或外部维护者权限不同，且无法用无授权桩与外部安装解决时，才拆商业适配器。用户可自行装可授权 SDK 时，直装版可试验独立进程桥，商店版默认保持禁用。商业秘密不能靠 Cargo feature 保密。
- Server 因产权、客户访问、托管组织或 SLA 需要独立，且已有稳定协议和兼容窗口时再拆。独立容器发布和渠道矩阵可在同仓实现。CI 变慢先做受影响构建与缓存隔离。
- 拆分前实测旧客户端 + 新服务和反向组合，校验契约、兼容矩阵、制品溯源、授权、升级和回滚。能用稳定版 API 与自动化依赖更新解决日常跨仓改动，才迁移。

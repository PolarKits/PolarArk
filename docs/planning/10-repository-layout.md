# 文件骨架与命名规范

采用产品主仓内的 Cargo workspace。基础骨架提供真实可构建入口与工作区。尚无实现的目录以空目录标记保留，代码随对应 Issue 进入。仓库里同一信息有唯一维护位置。根 README 负责导航，架构决策、规划、接口契约和操作手册各自引用原始定义。

```text
.
├── .github/
│   ├── CODEOWNERS                        # 关键路径责任映射
│   ├── ISSUE_TEMPLATE/
│   ├── SECURITY.md                       # 私密漏洞报告与协调披露
│   ├── workflows/
│   └── pull_request_template.md
├── AGENTS.md                          # 共用项目规则
├── CLAUDE.md                          # 工具入口
├── GEMINI.md                          # 工具入口
├── Cargo.toml                         # Rust workspace
├── Cargo.lock
├── README.md
├── apps/
│   ├── desktop/                       # 桌面壳、应用入口和组合根
│   ├── mobile/                        # 移动壳和桥接
│   ├── shared/                        # Flutter 共用 UI
│   ├── server/                        # API、同步和团队控制面
│   └── runner/                        # 独立运行的受权执行器
├── crates/                            # 与宿主和厂商实现隔离的 Rust 核心
│   ├── asset/
│   ├── vault/
│   ├── policy/
│   ├── routing/
│   └── protocol/
├── adapters/
│   ├── db/postgres/
│   ├── remote/ssh/
│   ├── remote/serial/
│   ├── file/sftp/
│   └── platform/                      # Keyring、硬件、系统权限
├── packaging/<platform>/<channel>/    # 平台×渠道的构建和签名声明
├── tests/
│   ├── integration/                   # 跨 crate 和协议集成
│   ├── fixtures/                      # 合成测试样本与生成说明
│   └── compatibility/                 # Vault、协议和各渠道互迁
├── docs/
│   ├── adr/                           # 已批准的不可变决策记录
│   ├── architecture/                  # 已实现设计
│   ├── interfaces/                    # 版本化格式、API、能力表
│   ├── planning/                      # 项目规划
│   └── runbooks/                      # 可执行运维与发布手册
└── tools/
    └── governance/                    # GitHub 引导、Issue 导入与本地校验
```

## 命名规则

| 对象 | 规则 | 示例 |
| --- | --- | --- |
| 目录和通用文件 | 小写 ASCII kebab-case。语言、平台或工具约定有专用名字时按该标准 | `adapters/db/sql-server/`、`docs/interfaces/vault-envelope.md`、`.github/workflows/release-desktop.yml` |
| 根约定文件 | 保留工具和生态识别的名称 | `README.md`、`AGENTS.md`、`CLAUDE.md`、`GEMINI.md`、`Cargo.toml`、`Cargo.lock`、`LICENSE` |
| Rust | package `polarark-<角色或模块>`，内部 use 名、模块、函数、文件用 snake_case；类型 UpperCamelCase；常量 SCREAMING_SNAKE_CASE。适配器包按领域命名 | `polarark-vault`、`polarark-db-postgres`、`key_envelope.rs`、`VaultFormatVersion` |
| Dart | package、目录、文件 snake_case，类型 UpperCamelCase，成员 lowerCamelCase。生成物用标准后缀 | `polarark_mobile`、`vault_session.dart`、`vault_session.g.dart` |
| 平台原生文件 | 官方构建工具规定的文件名和目录优先 | `Info.plist`、`AndroidManifest.xml`、`build-profile.json5` |
| ADR 与规划 | ADR 编号固定四位，规划文件按现有两位数字前缀，使用英文短标题。已接受 ADR 的重大修订新建记录并链接 | `docs/adr/0001-vault-format.md`、`docs/planning/08-channel-security.md` |
| 数据与协议 | Rust、同步文档、JSON/SQL 按其契约分层；新 JSON 与 SQL 字段用 snake_case。现有字段改名需要版本与兼容策略 | `asset_id`、`vault_epoch`、`schema_version` |
| 生成物和夹具 | 生成器与源定义相邻或清楚链接。生成文件按工具标准命名。测试夹具按域、版本、场景组织 | `tests/fixtures/vault/v1/wrong-password/` |
| Git 分支与标签 | 采用短 ASCII 标识。分支绑定原生 Issue 号；不同制品使用组件版本。安全格式版本独立于应用发布 | `issue/123-e1-machine-a`、`desktop-v0.3.0`、`server-v0.3.0` |

- Rust 模块以责任划分，`lib.rs` 暴露边界，`main.rs` 装配程序，业务代码按域命名。避免 `misc`、`utils`、`common` 兜底堆放和以日期、作者命名的生产目录。确实需要跨域公共模块时，名称描述它拥有的契约。
- 统一 UTF-8、LF、文件末尾换行，禁用同目录大小写碰撞与尾随空格/点。第三方、平台生成、构建文件按实际规范设例外；例外写明所属工具与路径，仍校验跨平台可移植性。
- crate 内单元测试与逻辑相邻，跨 crate 测试放在根 `tests/`，Rust 集成套件按需建立为 workspace 成员，超大夹具由可复现生成器生成。生产数据库、签名私钥、账号导出和运行日志留在仓外。
- 共用的安全模型与 Vault 版本只在 Rust 核心定义。平台原生包装调用该核心并接管设备保护器和系统授权，渠道目录不得复制一份 Vault 实现。制品名和 SBOM 使用同一 app、version、os、arch、channel 元组。
- 当前 CI 检查可机械判断的目录和命名规则，代码出现后用 rustfmt、Clippy、Dart 分析和平台原生工具守语言约定。涉及目录移动、公开模块或包重命名时，在关联 Issue 写迁移与兼容影响。

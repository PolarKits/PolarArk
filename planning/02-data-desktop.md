# PolarArk 数据工作台与桌面技术选型

## 桌面决策

采用 Rust 通用内核。桌面以 Flutter + Rust 为保守的首选候选，并行实现 GPUI + GPUI Kit 对照壳；两个壳共享数据和 Rust 适配器。Flutter 的 Material 3、国际化和无障碍基础通常能减少通用界面工作量。GPUI 单语言路径适合结果表格、终端和 ER 画布共享 Rust 侧状态，现有组件包括 Dock、Editor 和虚拟 DataTable。原型以三平台核心用例和实测工作量作为最终选择依据。自研范围适合控制在网格增强、ER 画布、适配器和产品组件。 [GPUI](https://docs.rs/gpui/latest/gpui/) · [GPUI Kit](https://github.com/longbridge/gpui-kit) · [DataTable](https://gpui-kit.com/component/data-table/) · [Flutter 桌面](https://docs.flutter.dev/platform-integration/desktop)

| 事项 | GPUI + GPUI Kit | Flutter + Rust |
| --- | --- | --- |
| 通用界面 | Dock、编辑器、虚拟表格和主题已有公开组件。核查版本更新、定制和平台成本。 | Material 3、主题、国际化、无障碍基础成熟，二维 TableView 支持可见单元格惰性构建及冻结行列。 |
| 查询和渲染 | 在同进程共享 Rust 批。验证 DataTable 是否为全部行存储尺寸，以及大坐标、文本裁剪和焦点。 | 外部 TypedData 可在指定 Rust→Dart 异步路径避免拷贝。文本格式化、桥接和双运行时成本需实测。 |
| 桌面验证 | Windows 中文 IME、macOS VoiceOver、Linux X11/Wayland、复杂文本、GPU、打包。固定兼容版本。 | 验证终端、RDP 纹理、网格和 ER 交互、Linux 分发、macOS 签名。跨边界按批。 |

原型各预算一周，包含对象树、1000 万行与 200 列定位、SQL 编辑、冻结列、中文输入、键盘、屏幕阅读器、终端吞吐与 ER 拖放。记录每平台缺陷、参考机性能、独立打包和修复工时，GPUI 在通过平台门槛后，若明显降低桌面热路径成本或总维护工作量，则选 GPUI。GPUI 如果存在超出预算的输入、无障碍或打包障碍，使用 Flutter 外壳继续沿用 Rust 内核。 [Flutter TableView](https://pub.dev/documentation/two_dimensional_scrollables/latest/two_dimensional_scrollables/TableView-class.html) · [Flutter Rust Bridge 零拷贝](https://cjycode.com/flutter_rust_bridge/guides/types/translatable/zero-copy) · [Flutter 无障碍](https://docs.flutter.dev/ui/accessibility)

移动端、商店和 Serial 的能力与验收见 [发行渠道](06-distribution.md)。

## 引擎覆盖与推进

引擎能力声明按产品、版本、OS/架构、驱动和认证组合标注。连接、对象浏览、查询、结果流、编辑、DDL、ER 元数据、导入导出、脚本、迁移、空间和基线分别标成已验证、实验性、依赖可选驱动或待支持。界面开放相应能力，未知类型提供带厂商类型信息的有界只读预览。

| 顺序 | 引擎族 | 交付说明 |
| --- | --- | --- |
| 首发 | PostgreSQL、SQLite | 打通资产、凭据、隧道、对象树、只读 SQL 和有界查询网格。PostgreSQL 验证 TLS、游标、取消、COPY、JSONB、数组和目录。SQLite 验证 WAL、锁、只读与无 rowid 表。SQLx 可作为 Rust 接入候选。 [SQLx](https://docs.rs/crate/sqlx/latest) |
| 后续关系型 | MySQL、MariaDB、SQL Server、Oracle，随后 Db2 | MySQL 与 MariaDB 按各自认证、类型、权限和方言验收。SQL Server 以 Microsoft ODBC 作为对照，比较 mssql-rs、Tiberius，明确 Entra/集成认证、证书、批量和取消。Oracle 评估 OCI/ODPI-C、JDBC 或 ODBC，验证 TCPS、钱包、NUMBER、LOB 与再分发。 [Microsoft ODBC](https://learn.microsoft.com/en-us/sql/connect/odbc/dsn-connection-string-attribute) · [mssql-rs](https://github.com/microsoft/mssql-rs) · [Tiberius](https://github.com/tiberius-rs/tiberius) · [Oracle ODPI-C](https://github.com/oracle/odpi) |
| 文档、搜索、KV | MongoDB、Elasticsearch、OpenSearch、Redis、Valkey，随后 Couchbase | MongoDB 用 BSON、聚合和索引视图。搜索引擎各自验证 DSL、映射、PIT 和 search_after。KV 保留 TTL 和集群语义，通过游标浏览。文档结构按采样生成图并显示置信度。 |
| 时序与分析 | TimescaleDB、InfluxDB、VictoriaMetrics、Prometheus、ClickHouse、DuckDB，随后 Trino、BigQuery、Snowflake、Redshift、Databricks SQL、Doris、StarRocks | TimescaleDB 验证 PostgreSQL 扩展元数据。InfluxDB 按主版本划分。优先时间窗口、标签、采样和原生查询。DuckDB 与 Parquet 用于本地分析，云数仓关注 OAuth、配额、费用和取消。 |
| 分布式与专用 | TiDB、CockroachDB、YugabyteDB、Cassandra、ScyllaDB、Neo4j | 每引擎验证兼容方言和实际能力。宽列、图和时序使用对应的模式浏览方式。 |
| 空间与文件 | PostGIS、GeoPackage、SpatiaLite、FileGDB、SQL Server Spatial、Oracle Spatial、ArcGIS Enterprise Geodatabase、超图 UDB/UDBX | GDAL OpenFileGDB 提供版本相关读写能力。先交付只读目录、字段和几何，再按格式版本测试编辑。Esri 企业库把普通 SQL、空间查询和版本化/关系类/拓扑行为分开，企业级编辑使用经验证的 Esri 服务或授权 SDK。超图评估许可明确的 iObjects SDK 或转换流程。 [GDAL OpenFileGDB](https://gdal.org/en/stable/drivers/vector/openfilegdb.html) · [Esri 企业地理库](https://pro.arcgis.com/en/pro-app/latest/tool-reference/data-management/enable-enterprise-geodatabase.htm) · [SuperMap 产品线](https://help.supermap.com/iDesktop/en/guides/ProductIntro/ProductLine/) |
| 国产关系型 | 瀚高、人大金仓、达梦，随后 openGauss、OceanBase 对应模式、GaussDB、GBase 8a/8s | 优先厂商驱动和已验证的 ODBC/JDBC 接入路径，目录和方言独立测试，按 SKU 和版本公布能力。 [瀚高](https://www.highgo.com/document/v9/zh-cn/productAbility/index.html) · [金仓](https://help.kingbase.com.cn/v9/safety/safety-guide/network-data-security.html) · [达梦](https://eco.dameng.com/document/dm/zh-cn/pm/communication-encryption.html) |

空间结果保留原始几何类型、WKB/EWKB、SRID、坐标轴顺序和维度，地图按视域和缩放请求。文件型数据库采用适配器专属的锁、备份和写入策略。专有驱动采用产权许可核实和可选隔离宿主，结果按批跨进程。国密按引擎 SKU、服务器构建、驱动、OS/架构单独送验。测试覆盖 SM2 X.509、TLCP 或厂商指定协议、单／双证书组合、协商算法、目标名称、证书链、过期、吊销策略、禁用自动协议降级和轮换。存储国密、普通 TLS 与国密传输独立出证据。

## 工作台流程

- 资产连接可保存多个数据库、模式和工作区。对象树按需获取并可搜索、收藏、过滤、查看 DDL、引用关系和权限。对象范围包括表、视图、索引、约束、序列、函数、存储过程、触发器、角色和扩展。
- SQL 编辑器支持方言高亮、对象补全、参数、格式化、选区／单句／脚本运行、取消、历史、多个结果集、计划展示与收藏。将估计计划和实际计划作为独立操作，按引擎解释执行副作用。凭据和历史内容分别管理。
- 网格支持列显隐、冻结、调整宽度、选区复制、查找、服务端排序过滤、主键定位和 LOB 预览。编辑走变更预览、提交与回滚。用主键或稳定唯一键定位并验证并发条件。冲突展示原值、当前值和拟写入值。无稳定键时保持只读或启用专用适配路径。
- 分阶段补结构比较与同步、对象模板、备份恢复和计划管理。每次变更显示目标、影响、执行摘要与可用回滚信息。
- 导入导出先支持 CSV、TSV、JSON Lines、SQL、Parquet，之后 XLSX。包括字段映射、类型推断、编码、时区、NULL 和空字符串区分、坏行隔离、进度和取消。可选择电子表格安全导出或按原值交付。

## 结果流与大表

驱动优先以协议原生类型读入，解码到只读类型化批。内核使用引用计数和借用切片共享批，UI 在视口及小范围预取内格式化。保留精确 decimal、时区或无时区含义、精度、NULL 位图、变长字段偏移和厂商类型。落盘、导出与额外进程边界各做一次所需编码。可评估 Arrow 或较薄的原生批类型，以实测决定覆盖范围。 [SQLx 查询流](https://docs.rs/sqlx/latest/sqlx/query/struct.Query.html) · [Arrow ADBC](https://arrow.apache.org/adbc/current/)

I/O 不占 UI 线程。按字节对队列、预取、结果和视口缓存设置预算，让消费者对上游施加背压。每次查询跟踪输入条件和世代，切换后淘汰旧批。取消覆盖驱动和尽可能覆盖服务器执行，并检测连接能否继续使用。大文本、JSON、LOB 与几何使用受限预览，按需取全文。可选的加密缓存按限额写盘并考虑崩溃清理和锁屏。

已知稳定排序键的表以键集分页，处理重复排序值、NULL、降序、复合键和排序规则。借助已有索引锚点或另外构建的定位结构支持随机跳转。任意 SQL 优先顺序流或数据库游标，后退依赖缓存或适用游标，物化并建立索引后再承诺任意跳转。未知行数或估算值在界面显式标记，高代价全量计数单独触发。快照语义、并发写入和长游标生命周期单独定义。 [PostgreSQL LIMIT/OFFSET](https://www.postgresql.org/docs/current/queries-limit.html) · [PostgreSQL DECLARE](https://www.postgresql.org/docs/current/sql-declare.html)

采用固定行高、二维虚拟化、整数逻辑行与滚动条位置映射。深滚动测试避免大像素坐标精度丢失。键盘按行／页移动或跳到行号，虚拟化无障碍态追踪当前位置。候选框、焦点、宽度量化行为和缓存命中率实际测量。

以下为拟议目标，以参考硬件实际跑批后冻结。

| 验收项 | 建议 |
| --- | --- |
| 样本 | 100 万、1000 万行，常规 24 列和宽表 200 列。加入 CJK、Emoji、decimal、大文本、NULL、时间、JSON、二进制。固定种子、版本和索引。 |
| 环境 | 16 GB 参考机，1080p 60 Hz，发行构建。记录操作系统、硬件、冷热缓存、直连和模拟 50 ms RTT。使用同一 Rust 适配层对照。 |
| 首屏与滚动 | 本地固定索引查询触发到首屏绘制 p95 ≤ 300 ms，分别记录服务器首批与 UI 延迟。缓存命中滚动 p95 帧间隔 ≤ 16.7 ms，超过 33 ms 的帧 < 1%。 |
| 内存与拷贝 | 相对空工作台常规场景增量 RSS 初定 ≤ 150 MiB，GPU 占用和 Rust/Dart 堆单列。100 万增到 1000 万后维持同一内存数量级。记录跨边界复制次数和字节。 |
| 功能极限 | 千万级末行定位、无索引反馈、快速切换、取消后服务器状态、背压期 UI、内存收敛。导入导出另测吞吐与清理。 |

## ER 和数据库文档

ER 复用稳定对象标识和 schema 快照。图层保存位置、大小、分组、端口、锁定节点和手工连线。支持真实外键、手工关系、推断关系、视图依赖与未解析引用，分别显示类型来源。采集复合键顺序、唯一性、跨 schema、循环、视图、物化视图和可空性。图节点可跳到表格、SQL、DDL 或主从关系。编辑约束或对象先生成变更计划和 DDL 预览，执行后重拉快照。模型文档支持逻辑关系与物理关系。

自动排列分为节点放置和连线路由。初选分层、力导向、紧凑网格，移动节点时局部避障，固定节点保留。路由按端口约束、留白、穿过节点、交叉、拐角和共享段计分。评估 ELK Layered、Libavoid 及目标平台上的轻量 Rust 实现，核实许可和发行包体。验证 100、500、2000 节点的耗时、避障、确定性、撤销和取消。 [ELK Layered](https://eclipse.dev/elk/reference/algorithms/org-eclipse-elk-layered.html) · [ELK Libavoid](https://eclipse.dev/elk/reference/algorithms/org-eclipse-elk-alg-libavoid.html)

文档基于版本化快照，支持 Markdown、HTML，再补 PDF 和图形导出。可配置字段字典、索引、约束、版本差异和图，剔除连接串及凭据，模板限制 I/O 和动态代码，HTML 转义。Markdown 可按用户选择保存到笔记本，绑定快照 ID 及生成时间。

## 脚本和迁移

迁移以评估向导呈现源和目标版本、权限、对象清单、依赖、类型和命名映射、排序规则、编码、时区、自增、默认值、无法移植对象和风险。操作顺序包含评估、试跑、建 schema、分块或原生 bulk、索引与约束、行数与内容校验、切换与恢复。记录幂等边界、失败行、执行状态，支持确认后续跑。优先 PostgreSQL 同构，再选 MySQL→PostgreSQL 作为首条异构路径，CDC、存储过程迁移、触发器及跨库依赖按专项拆分。 [SSMA 评估报告](https://learn.microsoft.com/en-us/sql/ssma/shared/assessment-report?view=sql-server-ver17) · [PostgreSQL COPY](https://www.postgresql.org/docs/current/sql-copy.html)

按引擎处理 psql 元命令和 COPY 数据块、MySQL DELIMITER、SQL Server GO、SQL*Plus 块边界。优先受约束的原生客户端或专用解析器，按块读文件、限额输出、摘要记录错误范围。脚本中的本地命令、外部文件引用、外部程序调用由明确权限和审批控制。超长单条语句按驱动支持处理，大文件以字节偏移和批次显示进度。断线后明确已提交、已回滚与待核实批次，按已验证的幂等边界恢复。 [psql](https://www.postgresql.org/docs/current/app-psql.html) · [mysql 客户端命令](https://dev.mysql.com/doc/refman/26.10/en/mysql-commands.html) · [sqlcmd](https://learn.microsoft.com/en-us/sql/tools/sqlcmd/sqlcmd-utility)

开发、独立 QA 与阶段验收见 [交付路线图](04-roadmap.md)。

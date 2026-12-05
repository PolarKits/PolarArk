# PolarArk 数据工作台与桌面技术选型

已接受的框架与语言边界见 [ADR 0001](../docs/adr/0001-flutter-and-rust.md)。
## Flutter 与 Rust 的职责

Windows、macOS、Linux 桌面及 Android、iOS/iPadOS 使用 Flutter 界面。Rust 负责协议、查询和结果批、金库、加密同步与审计。Flutter 负责视口、输入、交互、主题与无障碍。通过版本化 FFI 传递命令、取消句柄、批引用或有界二进制数据，查询热路径按批跨边界。移动端可复用国际化资源与主题 token，按设备选择交互和发布能力。 [Flutter 桌面](https://docs.flutter.dev/platform-integration/desktop) · [Flutter 支持平台](https://docs.flutter.dev/reference/supported-platforms)

先交付 Flutter 验证切片。包含对象树、SQL 编辑、冻结列、1000 万行与 200 列定位、CJK/IME、键盘和屏幕阅读器、终端高吞吐、RDP 纹理导入、ER 拖放及独立打包。在 Windows、macOS、Linux 上分别记录输入延迟、帧时间、内存、桥接拷贝和阻断问题。用二维 TableView 起步，实测不满足时优化其适配或更换局部网格实现。验证外部 TypedData 的实际拷贝路径和释放时机。 [Flutter TableView](https://pub.dev/documentation/two_dimensional_scrollables/latest/two_dimensional_scrollables/TableView-class.html) · [Flutter Rust Bridge 零拷贝](https://cjycode.com/flutter_rust_bridge/guides/types/translatable/zero-copy) · [Flutter 无障碍](https://docs.flutter.dev/ui/accessibility)

移动端、商店和 Serial 的能力与验收见 [发行渠道](06-distribution.md)。

## 引擎覆盖与推进

引擎能力声明按产品、版本、OS/架构、驱动和认证组合标注。连接、对象浏览、查询、结果流、编辑、DDL、ER 元数据、导入导出、脚本、迁移、空间和基线分别标成已验证、实验性、依赖可选驱动或待支持。界面开放相应能力，未知类型提供带厂商类型信息的有界只读预览。

优先级 P0 为首发，P1 为核心扩展，P2 在通用适配层稳定后按批投入，P3 随需求、许可和真实测试环境排期。接入深度采用 **连接**（认证、握手、连通性）；**浏览**（目录、原生查询、适配的分页或结果流、导出）；**管理**（再按对象开放可验证的编辑、DDL、ER、导入或专属操作）。表中深度为规划目标，每个引擎以实际验收通过的能力为准。

| 优先级 / 类别 | 引擎与建议驱动或协议 | 目标深度与延期边界 |
| --- | --- | --- |
| P0 首发关系 | PostgreSQL、SQLite。优先评估 Rust SQLx，SQLite 的文件打开、取消和备份可评估 rusqlite。 | 先浏览，再按引擎开放管理。PostgreSQL 验证 TLS、游标、取消、COPY、JSONB、数组和系统目录。SQLite 验证 WAL、读写锁、只读模式和无 rowid 表。 [SQLx](https://docs.rs/crate/sqlx/latest) |
| P1 主流关系 | MySQL、MariaDB 共用部分 SQLx 协议代码，按主版本验收。 | 先浏览，再逐项开放管理。认证、TLS、类型、方言、权限、独立目录、取消与客户端脚本语法分别验证。移动端按实际驱动能力开放。 [SQLx](https://docs.rs/crate/sqlx/latest) |
| P1 商用关系 | Microsoft SQL Server 以 Microsoft ODBC 为对照，评估 mssql-rs 和 Tiberius。Oracle 评估 OCI/ODPI-C 或厂商 JDBC/ODBC。 | 先浏览，后逐项支持编辑、DDL、ER、脚本。SQL Server 验证 Entra、证书、集成身份、批量与取消。Oracle 验证 TCPS、钱包、NUMBER、LOB、字符集与再分发。 [Microsoft ODBC](https://learn.microsoft.com/en-us/sql/connect/odbc/dsn-connection-string-attribute) · [mssql-rs](https://github.com/microsoft/mssql-rs) · [Tiberius](https://github.com/tiberius-rs/tiberius) · [Oracle ODPI-C](https://github.com/oracle/odpi) |
| P2/P3 其他关系 | IBM Db2（LUW 先于 z/OS、IBM i）、Firebird、SAP HANA、Informix、SAP ASE、InterSystems IRIS、H2/HSQLDB、Microsoft Access/ACE。使用厂商 ODBC/JDBC 或合法的文件适配器。 | Db2 LUW、Firebird、SAP HANA P2 先连接和只读浏览。其余 P3 仅在可取得合法驱动及样本时覆盖，Access 工具按平台标识。 [IBM Db2 CLI/ODBC](https://www.ibm.com/docs/en/db2/12.1.x?topic=apis-cli-odbc) · [Firebird ODBC](https://firebirdsql.org/en/odbc-driver/) · [SAP HANA ODBC](https://help.sap.com/docs/hana-cloud/sap-hana-cloud-getting-started-guide/connect-to-sap-hana-database-in-sap-hana-cloud-via-odbc) |
| P1/P2 国产关系 | 瀚高、人大金仓、达梦为 P1；openGauss、OceanBase、GaussDB、GBase 8a/8s、神通 Oscar 为 P2。优先厂商 ODBC/JDBC/客户端，按产品和兼容模式评估复用原生 Rust 驱动。 | 首次浏览、元数据与 TLS／国密验收按 SKU 独立，之后补 ER、编辑和迁移。OceanBase MySQL／Oracle 模式、GBase 8a／8s 单独测试。 [瀚高](https://www.highgo.com/document/v9/zh-cn/productAbility/index.html) · [金仓](https://help.kingbase.com.cn/v9/safety/safety-guide/network-data-security.html) · [达梦](https://eco.dameng.com/document/dm/zh-cn/pm/communication-encryption.html) · [OceanBase 驱动](https://docs.oceanbase.com/oceanbase-database/database-driver-overview) · [GaussDB](https://support.huaweicloud.com/centralized-devg-v10-gaussdb/gaussdb-42-0076.html) |
| P1/P2 云关系衍生 | AWS RDS、Aurora PostgreSQL/MySQL、Cloud SQL、AlloyDB、Azure SQL Database/Managed Instance、Azure Database for PostgreSQL/MySQL；P2 国产云阿里云 RDS/PolarDB（各引擎与 PolarDB-X 独立）、腾讯云 TDSQL（按产品线）、华为云 RDS/GaussDB。 | 复用协议，单独测试 IAM token、Entra、代理与 CA、只读端点和故障切换。初期操作引擎内数据，云实例创建、网络管理、扩缩容和账单后续做。 [AWS RDS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/) · [AWS Aurora](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/) · [Google AlloyDB](https://cloud.google.com/alloydb/docs/overview) · [Azure SQL](https://learn.microsoft.com/en-us/azure/azure-sql/azure-sql-iaas-vs-paas-what-is-overview) · [PolarDB](https://www.alibabacloud.com/help/en/polardb/) · [TDSQL](https://cloud.tencent.com/product/tddbms) |
| P2 分布式 SQL | CockroachDB、YugabyteDB YSQL 评估 PostgreSQL 协议；TiDB、Vitess/PlanetScale MySQL 线路评估 MySQL 协议；Google Spanner 原生 API 或通过受支持的 PostgreSQL 接口。 | 初期查询、目录、计划和方言标注。分片、跨节点事务重试、云服务认证、跨区域管理需单独验收。 [TiDB 兼容](https://docs.pingcap.com/tidb/stable/mysql-compatibility/) · [YugabyteDB](https://docs.yugabyte.com/stable/integrations/) · [Spanner PostgreSQL](https://cloud.google.com/spanner/docs/postgresql-interface) |
| P1/P2 文档 | MongoDB、Atlas（官方 Rust）；Amazon DocumentDB、Cosmos DB for MongoDB 系列，经对应兼容测试；Couchbase、CouchDB、Firestore 使用各自 SDK 或 API。 | MongoDB P1 浏览和 BSON 查询、聚合与索引。P2 衍生产品各自发布兼容清单。采样结构和推断关联可以展示，跨引擎迁移按模型另立项。 [MongoDB Rust](https://www.mongodb.com/docs/drivers/rust/current/get-started/) · [Amazon DocumentDB](https://docs.aws.amazon.com/documentdb/latest/devguide/compatibility.html) · [Azure Cosmos DB](https://learn.microsoft.com/en-us/azure/cosmos-db/) |
| P1/P2 KV 与宽列 | Redis、Valkey 原生 RESP，及 ElastiCache、MemoryDB、Azure Managed Redis 等托管衍生；DynamoDB AWS SDK、Cassandra/ScyllaDB CQL，另评估 HBase、Bigtable、FoundationDB、Memcached。 | Redis/Valkey P1 游标、TTL、数据类型、集群路由和授权的定点编辑。P2 DynamoDB/CQL 等浏览原生键空间、分区或项目。大范围删除和全量扫描支持受控执行；后续产品先连接。 [Valkey SCAN](https://valkey.io/commands/scan/) · [ElastiCache 命令](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/SupportedCommands.html) · [AWS DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html) |
| P1/P2 搜索 | Elasticsearch、OpenSearch 用独立的 REST 适配器，云端 Elastic Cloud 和 Amazon OpenSearch Service 验证身份方式。P2 Solr、Meilisearch、Typesense。 | 浏览索引、映射、别名、查询 DSL 和聚合；验证 PIT/search_after 或引擎原生游标。重建索引、滚动升级和集群运维后续。 [Elasticsearch PIT](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-open-point-in-time) · [OpenSearch PIT](https://docs.opensearch.org/latest/search-plugins/searching-data/point-in-time/) |
| P1/P2 时序监控 | PostgreSQL + TimescaleDB 扩展；InfluxDB 按 1.x／2.x／3.x 分接口；Prometheus、VictoriaMetrics 用 HTTP 查询；TDengine、Apache IoTDB、QuestDB、OpenTSDB 按部署的厂商协议。 | P1 先 TimescaleDB、InfluxDB 3、Prometheus/VictoriaMetrics 的浏览、指标和时间窗口。其他版本和引擎 P2。写入、保留期和压缩按引擎单独开放。 [InfluxDB 3 查询](https://docs.influxdata.com/influxdb3/core/query-data/execute-queries/) · [Prometheus API](https://prometheus.io/docs/prometheus/latest/querying/api/) · [QuestDB](https://questdb.com/docs/connect/overview/) |
| P1/P2 分析与云数仓 | ClickHouse 原生 Rust/HTTP、DuckDB 本地，随后 MotherDuck、Trino/Presto、Doris、StarRocks、Druid、Pinot、BigQuery、Snowflake、Redshift、Databricks SQL、Microsoft Fabric Warehouse/Synapse、Teradata、Vertica 按实际需求接入。优先原生批接口、HTTP SQL、Arrow、ADBC 或厂商 JDBC/ODBC。 | ClickHouse/DuckDB P1 浏览与批导出。P2 选前两项有用户需求的数仓接入，按服务验证 OAuth、任务与取消、传输限额、查询费用和目录。实时摄入、平台级管理与跨云迁移延后。 [Arrow ADBC](https://arrow.apache.org/adbc/current/) · [Doris MySQL 协议](https://doris.apache.org/docs/3.x/db-connect/database-connect/) · [BigQuery Storage Read](https://docs.cloud.google.com/bigquery/docs/reference/storage) · [Databricks SQL 驱动](https://docs.databricks.com/gcp/en/dev-tools/sql-drivers-tools) |
| P2 图 | Neo4j、Memgraph 可评估 Bolt 及各自 Cypher 方言；Apache AGE、NebulaGraph、TigerGraph、Amazon Neptune、JanusGraph 走已支持接口和查询语言。 | Neo4j 先连通和浏览，图结果验证节点／边上限、属性与有界展开。其余依真实环境推进。图写入和跨引擎迁移另验收。 [Neo4j 文档](https://neo4j.com/docs/) · [Memgraph](https://memgraph.com/docs) · [Neptune](https://docs.aws.amazon.com/neptune/latest/userguide/intro.html) |
| P2 向量 | 优先 pgvector 扩展与 Qdrant Rust/REST，随后 Milvus/Zilliz、Weaviate、Pinecone、LanceDB。Elasticsearch、OpenSearch、Redis 与数据库内向量功能扩展已有适配器。 | 浏览集合与向量索引、距离度量、维度、原始过滤和有界相似检索。写入索引、重建及向量迁移以后开工。 [pgvector](https://github.com/pgvector/pgvector) · [Qdrant Rust](https://github.com/qdrant/rust-client) · [Milvus REST](https://milvus.io/api-reference/restful/v2.6.x/About.md) |
| P1/P2 GIS | PostGIS 和 GeoPackage P1；P2 SpatiaLite、SQL Server Spatial、Oracle Spatial、ArcGIS Enterprise Geodatabase（ArcSDE／Esri 企业地理数据库）、FileGDB、超图 UDB/UDBX。GDAL/OGR、厂商 SQL 接口、Esri 服务和经许可的 SuperMap SDK。 | P1 双端先空间元数据、查询和地图预览。P2 按版本验证 FileGDB 读写和 GDAL 覆盖。ArcSDE 版本化、拓扑和关系类保留厂商语义，编辑走受支持服务／SDK。UDB/UDBX 先只读或转换。 [GDAL OpenFileGDB](https://gdal.org/en/stable/drivers/vector/openfilegdb.html) · [Esri 企业地理库](https://pro.arcgis.com/en/pro-app/latest/tool-reference/data-management/enable-enterprise-geodatabase.htm) · [SuperMap](https://help.supermap.com/iDesktop/en/guides/ProductIntro/ProductLine/) |
| P0/P1/P2 本地文件与表格式 | SQLite P0、DuckDB P1；CSV、JSON Lines、Parquet、Arrow IPC 走本地读取和导入导出。GeoParquet、Shapefile、GeoJSON、FlatGeobuf、Excel/DBF、Access 文件，及 Iceberg、Delta Lake、Hudi 以 P2/P3 专项接入。 | SQLite 与 DuckDB 单独验证锁和读写。以文件和表为单位浏览并运行有界本地查询。湖仓格式优先通过 DuckDB/Trino 等现有查询引擎，目录更新和事务写入另立项。 [GDAL 向量驱动](https://gdal.org/en/stable/drivers/vector/index.html) · [DuckDB 文档](https://duckdb.org/docs/stable/) |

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
| 环境 | 16 GB 参考机，1080p 60 Hz，发行构建。记录操作系统、硬件、冷热缓存、直连和模拟 50 ms RTT。冻结 Rust 适配层与 Flutter 构建参数作为回归基线。 |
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

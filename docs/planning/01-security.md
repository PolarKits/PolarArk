# PolarArk 安全架构与基线规划

各客户端发行渠道共用密文格式和策略执行，详见 [全渠道安全契约与迁移](08-channel-security.md)。
## 发布顺序与威胁模型

1. 写威胁模型、密钥规格和恢复对照表。覆盖未解锁设备、已解锁设备、同步后端、管理员、执行节点、云模型、恶意内容、发布链失陷。用合成凭据做原型和破坏恢复演练。
2. 完成本地 vault 和断电恢复后，再允许用真实凭据。
3. 多设备同步先选一种有可靠条件写的后端，验证离线并发、恢复、回滚与撤销。
4. Server 分阶段上线团队控制面、服务端执行和 MSP。跨租户与会话授权通过后开放执行。
5. AI 依次上线建议与笔记草稿、受限只读、结构化写入。安全基线的只读采集可与同步并行。

| 边界 | 可见信息与权限 |
|---|---|
| 桌面客户端 | 解锁后访问已授权对象。每个连接拿短期、单目标凭据句柄。 |
| 通用同步存储 | 密文、大小、时间、存储路径和流量元数据。 |
| PolarArk-Server 控制面 | 组织、设备、公钥、策略与执行元数据。按产品决定是否显式同步最少目录信息。 |
| Server 执行节点 | 被授权任务的凭据与会话可能在节点内呈现明文。隔离租户和执行域，连接票据短期且限定目标和动作。 |
| 模型提供方 | 被选中并脱敏的上下文，返回建议或动作提案。 |
| 基线采集 | 已授权资产的脱敏配置证据，读取范围、时间和权限受限。 |

禁止密钥或令牌进入命令行、环境变量、日志、崩溃上报。敏感剪贴板默认超时清除，自动锁定撤销借用的凭据句柄并清理缓存。企业策略可设锁定立即断开交互会话。已解锁终端上有同权限恶意进程时，内存清理只能减少暴露面。查询缓存、录屏、会话历史和模型记录默认不持久化，启用后按敏感数据等级设置加密与保留期限。

## 本地 vault、硬件与恢复

- **默认双秘密。** 第一次由系统 CSPRNG 自动生成 256 位 Account Secret，用户只设主密码。主密码使用独立随机盐和版本化 Argon2id，其输出与 Account Secret 经有域分离的 HKDF 构造得包装密钥。设备各自保护 Account Secret，密文同步后端不接收此秘密。RFC 9106 受限默认参数 64 MiB、3 次、4 lanes 作首轮实测基线，发行参数以低配设备实测与评审为准，解析时限制参数范围以避免资源耗尽。[1Password 双秘密设计](https://agilebits.github.io/security-design/apsk.html) · [RFC 9106](https://www.rfc-editor.org/rfc/rfc9106.html) · [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html)
- **密钥层次。** 随机 256 位 vault key 独立于用户密码，按工作区分隔并包装对象密钥。认证加密候选为 XChaCha20-Poly1305 或 AES-256-GCM，后者需明确每密钥下 nonce 唯一性与使用上限。对格式版本、类型、租户、对象 ID、逻辑版本、密钥代次以及分段序号和结尾作认证。签名和加密密钥各有独立用途，跨设备传递可评估 Ed25519 和 RFC 9180 HPKE。规格和格式测试向量经独立评审后固定。主密码正常变更可重包封，泄露和撤销按风险轮换密钥代次、重加密并在源端换密。 [RFC 9180](https://www.rfc-editor.org/rfc/rfc9180.html)
- **平台保护器。** 先验证 Windows 用户范围 DPAPI、macOS Keychain、Linux Secret Service。对实际可用的 TPM 密封和 Secure Enclave 能力分别探测并展示。可选 FIDO2 的 CTAP2 hmac-secret 或 WebAuthn PRF 派生本地保护材料，普通签名凭据可用于账号登录或审批的再验证。同步 passkey 与实测设备绑定因子按组织策略区别处理。保护器失败时使用受控恢复或更换保护器，继续要求主密码和第二秘密。 [微软 DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) · [Windows TPM](https://learn.microsoft.com/en-us/windows/security/hardware-security/tpm/how-windows-uses-the-tpm) · [Apple Secure Enclave](https://developer.apple.com/documentation/security/protecting-keys-with-the-secure-enclave) · [Secret Service](https://specifications.freedesktop.org/secret-service-spec/latest/) · [WebAuthn PRF](https://github.com/w3c/webauthn/blob/main/explainers/prf-extension.md) · [libfido2](https://developers.yubico.com/libfido2/index.html)
- **新设备。** 已授权、已解锁设备扫描包含临时公钥和挑战的二维码，确认短码。握手绑定账号、设备、密钥代次与到期时间。配对后新设备在自己的保护器中保存账户秘密，日常用主密码解锁。远程配对需独立渠道验证目标。
- **恢复与撤销。** 引导保存离线恢复文件或可打印二维码，演练用备份密文、主密码和恢复因子解锁。企业恢复需预先配置独立恢复权及审计。设备撤销阻止后续授权和获得未来密钥，疑似泄露时对保留设备重新发放 Account Secret，并轮换被影响的 vault key 与源端凭据。个人若同时失去所有已授权设备和恢复材料，则无法解密。
- **密码单因子。** 仅用户显式选择时建立新的配置与密钥代次，说明离线猜测风险与恢复区别。组织可禁止。升级回双秘密需轮换，并说明历史密文受原包封保护。加密算法可移植性与合规模式分别验证，例如 FIPS 140-3 涉及经 CMVP 验证的模块、环境及获批模式。 [NIST FIPS 140-3](https://csrc.nist.gov/pubs/fips/140-3/final)

## 密文同步、执行、团队与 MSP

- 资源与清单采用密文、随机对象名和版本化格式。设备签名追加操作带父版本、单调序号、密钥代次、认证摘要与去重 ID。定义可见提交点与幂等重试。连接或凭据并发冲突交给用户决策，Markdown 先按共同祖先做合并和冲突副本。删除墓碑和旧对象按设备确认与保留策略回收。
- AWS S3 验证条件写、ETag 与冲突返回，S3 兼容实现需重测；WebDAV 验证条件写和原子性。SFTP、FTP(S) 等按能力使用每设备不可变事件和可重建索引，独立测试中断后恢复。明文 FTP 默认关闭同步，兼容场景只传加密负载，传输认证和网络元数据仍有暴露风险。 [AWS 条件写](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html) · [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)
- 本地保留已知检查点，新设备通过可信配对方或恢复策略接收检查点。签名和哈希链只能验证观察到的历史。恶意后端可以隐藏数据或隔离设备；跨设备交换已知头或外部见证可加强检测。备份回滚走独立有审计的恢复流程。
- 客户端发起时走客户端隧道域。Server 发起时走 Server 隧道域，优先使用目标端即时签发凭据。确需持久化则授权给专门执行密钥并限制租户、目标、用途与时效。连接确定性地解析连接、资产、最近分组祖先，并与组织强制策略求交，显示有效路线和 DNS 解析位置。认证校验绑定实际目标，路线失败时依策略停止或发起单独审批。
- 团队权限按租户、工作区、分组、资产、连接、动作和执行域计算，控制面和执行器均须核验。团队空间密钥按权限分发并分代，撤销后轮换、必要时重加密。组织管理员、操作员、审计员和恢复员权限可分离；MSP 跨租户应急需显式委派、限时和独立审计。上线顺序为独立租户执行域、外部审计，再扩展 SSO、SCIM、KMS/HSM 和跨区域灾备验证。

## 国密与证书

建立瀚高、金仓、达梦等厂商的协议与驱动矩阵，列明许可、版本、操作系统、连接方式、证书链、客户端认证、域名验证、吊销、直连与隧道。分别验证 GB/T 38636-2020 TLCP 和 RFC 8998 TLS 1.3 ShangMi 场景。TLCP 专项核对厂商的签名与加密证书配置。普通 TLS、特定国密连接配置、vault 的密码提供器，以及密码应用合规评估具有独立验收。 [GB/T 38636 官方检索](https://openstd.samr.gov.cn/bzgk/std/std_list?p.p1=0&p.p2=38636&p.p90=circulation_date&p.p91=desc) · [RFC 8998](https://www.rfc-editor.org/rfc/rfc8998.html) · [GB/T 39786](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=53282C88712CE157043B7A2C590278FC)

## AI 动作门禁与运维笔记

| 用户授权范围 | 执行约束 |
|---|---|
| 建议与草稿 | 显示目标与操作意图，模型返回不能产生副作用。 |
| 资产只读 | 以资产显式启用。数据库用只读角色及事务约束并控制可调用函数，远程诊断用预定义命令和受限账户，文件限定路径。条件含运行预算、脱敏字段、条数、超时及传出上限。 |
| 低风险可逆写 | 结构化能力绑定资产、权限和短时授权，显示差异，并记录事务状态与回滚依据。 |
| 高危写或无法分类 | 默认拒绝自动执行。审批票据一次性，使用稳定编码绑定租户、环境、目标、动作、参数、预期影响、前置状态、批准人和有效期。执行前重验；生产可要求硬件再验证或双审批。涉及 DDL、批量删除、权限网络变化、不可逆操作等。 |
| 自动整理笔记 | 用户对资产或笔记本显式同意，展示来源、模型位置、字段范围、频率和保留期。先出草稿，自动写入单独授权。差异可回退，来源可追溯，撤销后停止新任务。 |

远程输出、表注释、文件和 Markdown 一律作为不可信内容。Ollama 等本地模型也走同样工具策略。向第三方传出数据前展示提供方和数据类别，默认禁止传送终端全文、查询单元格、令牌及私钥。记录模型、动作、目标、批准、策略决策与结果摘要。权限由可信执行器核验，保留有内容变更、过期、跨租户、重放和恶意输入夹具的回归测试。 [OWASP LLM Prompt Injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)

## 全球资产安全基线

| 地区或行业 | 来源 | 首批用途 |
|---|---|---|
| 跨地区 | [CIS Benchmarks](https://learn.cisecurity.org/benchmarks?category=benchmarks.servers.database.postgresql)；[ISO/IEC 27001](https://www.iso.org/standard/27001)；[NIST CSF](https://www.nist.gov/cyberframework) | CIS 按引擎及版本映射技术配置，ISO 与 CSF 映射管理和组织控制。 |
| 美国 | [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)；[DISA STIG](https://public.cyber.mil/stigs/downloads/) | 视联邦、国防和具体数据库版本映射。 |
| 中国大陆 | [GB/T 22239-2019 等保基本要求](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=BAFB47E8874764186BDB7865E8344DAF)；[GB/T 39786-2021 密码应用基本要求](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=53282C88712CE157043B7A2C590278FC)；国产数据库厂商指南 | 根据组织定级、适用场景和测评口径选择适用规则。 |
| 欧盟、德国 | [ENISA NIS2 技术实施指南](https://www.enisa.europa.eu/publications/nis2-technical-implementation-guidance)；[BSI APP.4.3 关系数据库](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Grundschutz/IT-GS-Kompendium_Einzel_PDFs_2023/06_APP_Anwendungen/APP_4_3_Relationale_Datenbanksysteme_Edition_2023.pdf?__blob=publicationFile&v=3) | NIS2 根据适用部门与本国法律映射。BSI 可细化数据库控制。 |
| 英国、加拿大 | [NCSC Cyber Essentials](https://www.ncsc.gov.uk/cyberessentials/overview)；[加拿大中小组织基线](https://www.cyber.gc.ca/en/guidance/baseline-cyber-security-controls-small-and-medium-organizations) | 映射补丁、账号、网络证据，保留人工评估。 |
| 日本、新加坡 | [日本 ISMAP](https://www.ismap.go.jp/csm?id=kb_article_view&sysparm_article=KB0010005)；[新加坡 CSA Cyber Essentials](https://www.csa.gov.sg/our-programmes/support-for-enterprises/sg-cyber-safe-programme/cybersecurity-certification-for-organisations/cyber-essentials/certification-for-the-cyber-essentials-mark/) | 日本政府云采购和新加坡组织适用性需分别确认。 |
| 澳大利亚 | [ASD Essentials 过渡指南](https://www.cyber.gov.au/publication/transitioning-from-the-essential-eight) | 保留 Essential Eight 与相应新框架版本，分开追踪。 |
| 支付卡 | [PCI DSS 文档库](https://www.pcisecuritystandards.org/document_library/) | 按支付卡数据环境、版本与责任方映射。 |

规则包签名和版本化，规则记录 ID、证据采集器、资产版本条件、所需权限、原始条款号、证据去敏方式、例外理由和复核日期。输出明确通过、失败、未知、未评估与不适用；采集权限不足单列未知。先落地 PostgreSQL、MySQL、SSH 的连接加密、账户权限、身份校验、补丁、会话超时、审计、网络暴露及备份证据。使用只读采集，修复走现有动作门禁。商业分发前核查引用文本、规则和第三方内容许可。报告显示资产范围、版本和检查覆盖度，认证由正式测评流程判定。

开发、独立 QA 与阶段验收见 [交付路线图](04-roadmap.md)。

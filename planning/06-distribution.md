# PolarArk 平台、发布渠道与 Serial 交付

渠道矩阵为交付规划。各渠道提审前复核商店审核、SDK、账户、区域和支付要求，并归档签名、实机安装和审核证据。

## 1. 渠道取舍

桌面先交付同一 Rust 核心的 Windows、macOS、Linux 官网安装包，再并行验证 Microsoft Store 与 Mac App Store。移动端独立设计为触屏运维客户端，先交付 iOS/iPadOS、Android 的共同任务。鸿蒙独立做原生架构与实机验证。Server 单独签名和发布，可在桌面及移动版本上提供账户同步、授权、路由和代执行。Serial 在有实机验收的非商店发行包中按平台开放，首期目标是三个桌面直发渠道。商店包在编译和依赖层排除 Serial，移动端是否提供非商店 Serial 另立 Issue 实测。

| 渠道 | 计划交付 | Serial | 签名与更新所有者 |
| --- | --- | --- | --- |
| Windows 直发 | Authenticode 签名的 x64 安装包，ARM64 按原生驱动与设备矩阵确认。 | 开，使用已安装的系统设备驱动及访问权限。 | 官网/GitHub Release 验签，应用自身签名更新或优先外部受管安装。 [Windows 签名](https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options) |
| Microsoft Store | 首选 MSIX。用真实连接、文件访问、更新和包容器验证完整功能。若现有原生集成确需不打 MSIX，则提交独立的无 Serial MSI/EXE。 | 关 | Store 管理 MSIX。MSI/EXE 通过符合条款的 HTTPS 安装器分发，需在真实渠道验证更新责任。 [Win32 Store 分发](https://learn.microsoft.com/en-us/windows/apps/distribute-through-store/how-to-distribute-your-win32-app-through-microsoft-store) · [MSI/EXE 包要求](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msi/app-package-requirements) |
| macOS 直发 | Developer ID 签名的 `.app` 加 DMG，按依赖情况首发 arm64 或 Universal 2，Intel 系列在可测试的支持范围内发布。 | 开，使用系统设备接口，验证适配器拔插及重连。 | Hardened Runtime、签名内嵌组件、公证、staple；应用或管理员负责可信更新。 [Apple 公证](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) |
| Mac App Store | Xcode 打包、自包含、App Sandbox；选取网络与用户授权文件所需 entitlement。商店构建采用独立 provisioning、应用身份与沙盒容器。 | 关 | 更新由 Mac App Store 发放。 [App Review 2.4.5](https://developer.apple.com/app-store/review/guidelines/#hardware-compatibility) · [配置 App Sandbox](https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox) |
| Linux 直发 | 先发布发行版兼容基线明确的 x86_64 包和一个可移植包，按覆盖再上 DEB/RPM 和 aarch64；验证 Wayland 与 X11。 | 开，使用系统管理的设备节点权限。 | 包仓库签名或制品签名按渠道验真。 [Sigstore 制品签名](https://docs.sigstore.dev/cosign/signing/signing_with_blobs/) |
| Linux 应用商店 · 可选 | Flathub/Flatpak 优先做文件门户、keyring、网络与编码探针；Snap 由用户需求推动。 | 关 | Flatpak/Snap 渠道更新，保留直发包切换路径。 [Flathub 要求](https://docs.flathub.org/docs/for-app-authors/requirements) · [Flatpak 权限](https://docs.flatpak.org/en/latest/sandbox-permissions.html) · [Snap confinement](https://documentation.ubuntu.com/security/security-features/privilege-restriction/snap-confinement/) |
| Apple App Store | iPhone/iPad，TestFlight 后提审。优先资产、受控 SSH、文件、笔记与 Server，RDP/VNC 由审核反馈及实机验证决定出货。 | 关 | App Store 更新，采用系统安全存储与受授权文件选择器。 [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) · [SDK 提交要求](https://developer.apple.com/support/upcoming-requirements/requirement-20260428a/) |
| iOS 其他分发 · 区域可选 | 只在目标地区、账户和用途满足 Apple 当前资格时评估；TestFlight 用作测试轨。 | 首期无，硬件与渠道可行性单独验证 | 依 Apple 地区性分发资格、审核/公证及更新条款。 [Apple EU 替代分发](https://developer.apple.com/documentation/marketplacekit/participating-in-alternative-distribution-for-specific-regions) |
| Google Play | Android App Bundle，ARM64 优先，按实测加入其他 ABI；测试轨后渐进 rollout。 | 关 | Play App Signing 管分发密钥，CI 使用独立上传密钥。 [Android 签名](https://developer.android.com/studio/publish/app-signing) · [AAB](https://developer.android.com/guide/app-bundle) |
| Android 官网 APK · 可选 | 经用户选择后分发独立签名 APK，明确安装权限和升级、地区限制。支持是否与 Store 共存需在首发前锁定 application ID 和签名策略。 | 后续候选，实测 USB Host 和设备授权后开放 | Google 的开发者验证规则覆盖部分地区的认证设备及商店外安装，按当前名单确认。 [Android 开发者验证](https://developer.android.com/developer-verification) · [USB Host](https://developer.android.com/develop/connectivity/usb/host) |
| HarmonyOS NEXT · 未来 | ArkUI/ArkTS 本地应用壳，复用可移植 Rust 核心，经 C ABI/N-API 桥接；以 DevEco 与实机签名包验证，AppGallery Connect 管理分发。 | AppGallery 关，首期无站外硬件承诺 | 以对应 HarmonyOS SDK、证书、调试/发布签名、HAP/APP 与审核域为准。 [HarmonyOS NEXT](https://developer.huawei.com/consumer/en/harmonyos/develop/) · [签名与打包](https://developer.huawei.com/consumer/en/doc/harmonyos-guides/ide-publish-app/) · [Rust OpenHarmony targets](https://doc.rust-lang.org/rustc/platform-support/openharmony.html) |
| PolarArk Server | 优先 Linux x86_64/aarch64 OCI 镜像，固定摘要，提供迁移 CLI、部署示例和可验证的备份还原。 | 开独立的硬件代理需另立项；当前 Server 不暴露 Serial 能力 | 签名镜像、可验 provenance、数据库 schema 兼容策略；维护受支持的客户端协议窗口。 [Sigstore OCI 签名](https://docs.sigstore.dev/cosign/signing/other_types/) |

## 2. 商店实际要求与产品合约

### Apple

- Mac App Store 实际要求使用 App Sandbox、Xcode 支持的打包、自包含安装、商店更新，并限制提权与运行时安装额外代码。Mac 商店构建不挂载第三方驱动、shell 可执行插件、动态数据库客户端或自更新器；数据库驱动依赖的可打包性、授权、公共 API 和沙盒实测逐个定级。文件依靠系统选择器和需要时的 security-scoped bookmark。多文件格式如 FileGDB 走目录授权，实际覆盖读写、WAL/临时文件和重启。 [App Review 2.4.5 与 2.5](https://developer.apple.com/app-store/review/guidelines/#hardware-compatibility) · [App Sandbox](https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox)
- Apple 4.2.7 明确以“镜像特定软件或服务”为适用条件，该条件成立时规则包含用户自有主机和 LAN 等约束。PolarArk 的目标是通用主机查看与管理，普通 SSH、RDP/VNC 泛主机镜像和 Server 中继按各自真实行为提交。以无客户数据的演示端点、Server 和录屏说明连接、服务器选择、认证、传输、剪贴板与资产工作台。若某个模式审核结论未明确，在相应商店渠道推迟该模式。 [App Review 4.2.7](https://developer.apple.com/app-store/review/guidelines/#minimum-functionality) · [审核信息](https://developer.apple.com/help/app-review/before-submitting-for-review/complete-review)
- 受管 SSH 跳转、单个连接或协议的数据路由以普通应用套接字实现。若以后扩展为设备级 VPN，再单列平台能力和审核，Apple 5.4 要求使用规定 API、开发者以组织加入和地区适用许可。Apple 同时要求实测 IPv6-only 网络。访问内网时按 Apple 的本地网络隐私规范申明用途并验证拒绝后的恢复路径。 [App Review 5.4](https://developer.apple.com/app-store/review/guidelines/#vpn-apps) · [本地网络隐私](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy)
- iOS/iPadOS 的会话默认依靠前台运行，应用切后台、设备锁定或网络切换时计划暂停或重连。可系统托管的 HTTP 文件任务单独评估 background URLSession；长期 SSH/SQL/非 HTTP 文件任务迁到受权 Server 持久任务，通过订阅或重连取进度。覆盖触屏键盘、外接键盘、剪贴板、文件选择、休眠和 IPv6-only 的实机路径。 [iOS 后台下载](https://developer.apple.com/documentation/foundation/downloading-files-in-the-background) · [iOS 长时任务 API](https://developer.apple.com/documentation/backgroundtasks/performing-long-running-tasks-on-ios-and-ipados)

### Microsoft

Microsoft Store 同时支持 MSIX 与 Win32 MSI/EXE。以 Medium IL 运行的打包桌面应用须按实际 manifest 声明 `runFullTrust`，它属于 restricted capability。用 Partner Center 验证声明、权限和提交结果。传统 MSI/EXE 路径有签名、静默安装、下载地址和商店政策要求。先交付仍使用默认系统 Agent/原生驱动的最小 MSIX 探针，再以 sqlite 选取文件、SSH 隧道、不可信证书处理、升级存储迁移、keyring/FIDO 交互作为商店就绪门槛。微软公开 SDK 有 `serialcommunication` device capability，Windows Store 排除 Serial 来自 PolarArk 发布合约。 [Microsoft capabilities](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/app-capability-declarations) · [MSI/EXE 包要求](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msi/app-package-requirements)

### Android 与 HarmonyOS NEXT

- Google Play 以提交当日 target API 要求为准。含 Rust 或其他 native `.so` 的 AAB 验证 64 位和 16 KB page-size 兼容；覆盖 ELF、APK 对齐和 16 KB 真机或模拟器。选择受权 Storage Access Framework，文件传输按 Android 背景策略决定能否延续。若未来采用 `VpnService`，按 Google 允许用途、信息披露、授权、加密和声明表单逐项验收；当前应用内路由无需全设备 VPN。 [Target API](https://support.google.com/googleplay/android-developer/answer/11926878) · [16 KB page size](https://developer.android.com/guide/practices/page-sizes) · [Google Play VpnService](https://support.google.com/googleplay/android-developer/answer/12564964) · [Android 前台服务类型](https://developer.android.com/about/versions/14/changes/fgs-types-required)
- HarmonyOS NEXT 采用官方 HarmonyOS SDK 的 NDK 与 ArkTS 互操作路径。Rust 提供 OpenHarmony 编译目标，是否能运行 PolarArk 的 TLS、存储、SSH、SQLite 和密码学依赖，需要 DevEco、真机与渠道 SDK 的三方验证。首个探针包含签名安装、Rust/ArkTS 跨边界取消调用、CJK IME、KeyStore 能力、用户文件授权、TLS 连接与后台恢复。AppGallery Connect 展示账号资质、备案、隐私字段、SDK 说明和可刊登地区实际状态。 [华为 Native 开发](https://developer.huawei.com/consumer/en/doc/harmonyos-guides-V5/ndk-development-overview-V5/) · [Node-API 跨语言调用](https://developer.huawei.com/consumer/en/doc/harmonyos-guides/use-napi-process/) · [AppGallery 分发](https://developer.huawei.com/consumer/cn/appgallery/devstart/)

### Serial 合约

Serial 泛指本机串口与 USB 转串口，统一端点提供枚举、波特率、数据/停止位、校验、流控、文本/十六进制模式、设备拔插及日志控制。串口以本机硬件句柄工作，与 TCP 隧道、SFTP 和 Server 发起分别建模。Apple 旧版沙盒 entitlement 参考列出 Serial，当前公开页仍有 USB，Android 有 USB Host，Windows 有 Serial device capability；这些能力的存在不能代替具体外设、驱动、平台 entitlement 和审核验证。iOS 外设能力按类型、机型及官方授权核对，External Accessory 的已知路径涉及 MFi 配件，DriverKit 平台、硬件与 entitlement 需另验。 [Apple 旧版 Sandbox entitlement](https://developer.apple.com/library/archive/documentation/Miscellaneous/Reference/EntitlementKeyReference/Chapters/EnablingAppSandbox.html) · [当前 USB entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.device.usb) · [Apple External Accessory](https://developer.apple.com/documentation/externalaccessory) · [DriverKit](https://developer.apple.com/documentation/driverkit)

- Serial 适配器单独 crate/移动插件，渠道构建只启用已批准功能。店包 CI 检查依赖图、符号或模块、包清单、entitlement、路由注册和文档，确认无 Serial 实现、入口、设备权限、动态开启机制，Server 也不会把 Serial 转发给店包。任一商店测试轨安装实际制品并验证能力表。
- 资产同步允许出现 Serial 类型记录，商店包可作为其余资产、笔记和连接使用的客户端。导入后以清晰的不可用状态显示关联，序列化保持未知连接和扩展字段可往返，跨设备同步、修改普通连接、退出重开均不会删除不支持类型的配置。关于外部渠道的文案和跳转受各商店现行元数据及商务规则约束。
- 桌面直发验收使用至少两类常见 USB 转串口适配器及指定设备或回环夹具，运行中文、二进制收发，覆盖 macOS 权限、Linux 用户组/udev 和行规、Windows 驱动安装状态、设备拔插、断电恢复及双客户端争抢。默认自行安装系统认可的驱动，第三方驱动的签名和分发许可另审。

## 3. 桌面、移动和 Server 的代码边界

Flutter 桌面与移动壳共用 Rust 的 Vault、资产、协议、策略、同步、文件流和测试夹具。边界采用按批状态和带所有权的缓冲区，避免逐单元格桥接。桌面验证 MSIX、Xcode 沙盒、Linux 安装与宿主权限。移动验证触屏交互、CJK、密钥硬件、文件权限、后台规则与远程帧延迟。鸿蒙按原生壳和 Rust ABI 实机验证。 [Flutter 支持的平台](https://docs.flutter.dev/reference/supported-platforms)

移动首期的主要任务是查看与收藏资产、打开 SSH/文件连接、按策略查库、浏览与编辑笔记、从 Server 发起或恢复任务。移动端应复用能力矩阵限制操作，对超大结果只请求适合触屏的范围，批量迁移、完整 ER 编辑和大型多面板桌面操作后置。两个渠道间的资产保管库优先用用户授权的安全同步或加密导出导入迁移，保持同一 vault schema 和跨版本回滚测试。

商店和直装包位置、身份及保护器可能各异。所有渠道须通过 [全渠道安全契约](08-channel-security.md) 对应的迁移和保管库验收。

## 4. 证据、区域和发布流程

1. **账号与身份。** GitHub 的一个开发账号继续作为项目控制者，Apple Developer、Partner Center、Google Play Console、AppGallery Connect 依渠道法规和平台资格配置。组织账号、实名、税务、D-U-N-S、平台条款、签名身份与区域选择记录为独立决策。个人开发者的单人运作与组织账号资格可以同时成立。Apple VPN 组织要求只随对应产品范围触发。 [Apple 加入计划](https://developer.apple.com/help/account/membership/program-enrollment) · [D-U-N-S](https://developer.apple.com/help/account/membership/D-U-N-S/)
2. **每一渠道的提交资料。** 准备无真实客户数据的可用端点、审核账号、功能卡与清晰的连接示意，声明网络、硬件权限和数据采集。逐个列出 telemetry、崩溃报告、Server、AI 模型和文件协作端点处理的数据与保留方式。Apple 评估加密出口回答及文件、隐私标签/SDK manifest；Android 填写 Data safety 与必要权限表单。商业订阅、团队购买和商店外链接按实际地区与商务方案复核。 [Apple App Privacy Details](https://developer.apple.com/app-store/app-privacy-details/) · [加密出口合规](https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance/) · [Google Play Data safety](https://support.google.com/googleplay/android-developer/answer/10787469)
3. **区域上市表。** 记录每个区域对 app、网络服务、加密、支付、模型/跨境数据和备案的适用性，额外合规影响用渠道分离与功能能力表管理。中国大陆移动互联网应用分发以适用主体、备案和分类实际结果为准，核对工信部要求与各商店表单。iOS 欧盟、日本替代渠道分别建任务。 [工信部 APP 备案通知](https://www.miit.gov.cn/zwgk/zcwj/wjfb/tz/art/2023/art_920db564162e4312916a01bed6540ad8.html) · [App Store 应用信息](https://developer.apple.com/help/app-store-connect/reference/app-information/app-information/) · [Apple 欧盟 Web Distribution](https://developer.apple.com/support/web-distribution-eu/) · [Apple 日本分发](https://developer.apple.com/support/app-distribution-in-japan)
4. **构建、签名和准入。** 同一受保护 Git 提交构建平台×架构×渠道矩阵，以锁定依赖和发布清单保留 OSS 许可证、工件 SHA-256、SBOM、签名、公证记录、提交 SHA 和 provenance。拉取请求负责编译和签名模拟，正式发布由受保护分支/tag 和生产环境触发。签名服务使用独立最小权限身份，GitHub OIDC 支持的供应商优先走短期授权。Apple/Google/Partner Center/AppGallery 的正式提交凭据与本地开发凭据隔离。开通平台授权后可自动提交测试轨，正式上架和分阶段推广由已配置发布政策控制。 [GitHub 制品证明](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) · [Microsoft Store Developer CLI](https://learn.microsoft.com/en-us/windows/apps/publish/msstore-dev-cli/overview) · [华为发布 API](https://developer.huawei.com/consumer/en/doc/appgallery-connect-Guides/agcapi-publish_api_overview-0000001111685332/)
5. **安装和升级测试。** 自动化跟踪官网、商店测试轨和 OCI canary 状态，区分已构建、已验签、已提交、审核通过、已上架和真实安装。安装到清洁机器，验证首次开机、前版升级、凭据不泄漏、索引迁移、签名撤销演练、卸载、回滚恢复与商店/直发互迁。商店回滚以向前发布修复和可逆数据迁移为基本方案，Server 回滚采用兼容矩阵、镜像摘要与预升级备份。至少保留每个渠道的实机测试和安装包哈希。

## 5. 小里程碑与并行验收

每个里程碑至少分一张交付 Issue 和一张独立验收 Issue。发布素材、CI、测试数据与实现可并行。

| 里程碑 | 硬依赖 | 实现 Issue | 验收 Issue 与通过条件 |
| --- | --- | --- | --- |
| D01 三平台最小制品 | M01、M02 | **构建三平台桌面最小制品** Rust 核心与 Flutter 桌面构建；定义 capability manifest、版本与平台架构。 | **实测三平台桌面制品安装与运行** 清洁 Windows/Linux/macOS 设备实测安装、启动、CJK、vault 和 SSH，记录签名链、依赖许可证、Wayland/X11 与 macOS 架构范围。 |
| D02 官网签名发布 | D01 | **构建官网下载的签名制品** Windows 签名、Apple Developer ID/公证、Linux 签名、自动生成 SBOM 与 provenance。 | **校验官网制品签名、升级和回退** 校验证书与哈希，验证升级、拒绝损坏制品、卸载和回退数据；留存三平台可下载并验证的预览版。 |
| D03 桌面 Serial | D01、M03 | **实现桌面直装版 Serial** 独立适配器、权限、设备状态与波特率 UI。 | **实测桌面串口与跨渠道资产往返** 三平台用回环和实物夹具运行，验证拔插、权限、二进制正确性，与无 Serial 包的同步往返。 |
| D04 Microsoft Store 探针/内测 | D01 | **制作 Microsoft Store 内测构建** MSIX 能力清单和更新；如需 MSI/EXE，准备静默安装和独立无 Serial 构建。 | **验收 Microsoft Store 安装、升级与能力** Partner Center 测试提交、实际安装、升级、权限和商店渠道无 Serial，发布记录显示审核结论。 |
| D05 Mac App Store 探针/内测 | D01 | **制作 Mac App Store 内测构建** 沙盒、文件 bookmark、签名、移除直发更新器和动态代码路径。 | **验收 Mac App Store 沙盒与更新** 安装真实内测构建，完成网络、文件、固定驱动、权限和 Store 更新路径；无 Serial，提供泛远程镜像说明并记录审核。 |
| D06 移动核心与 iOS | M10 | **构建 iOS 移动工作台** 封装 Rust ABI、触屏工作台、系统安全存储、生命周期和可选 Server 代办。 | **在 TestFlight 验证 iOS 工作台** TestFlight 安装，IPv6-only、内网权限拒绝、iPad 键鼠、切后台、签名和无 Serial；App Review 的接入结论单独记录。 |
| D07 Google Play | M10 | **制作 Google Play 测试轨构建** 生成 AAB，签名、目标 API、Data safety、测试轨与渐进发布。 | **验收 Google Play 安装与升级** ARM64/16 KB 设备验证、前台/后台策略、Play 安装与升级，无 Serial；按账户当前要求完成测试轨资格。 |
| D08 非商店 Android 与设备验证 | D07 | **设计非商店 Android 签名与 USB Serial 适配** 签名分发策略，评估 USB Host Serial 与区域开发者验证。 | **验证非商店 Android 的安装和外设兼容** 两类适配器实测，验证用户授权、拔插、升级不串包、实际目标地区可安装；不能通过时保持计划状态。 |
| D09 HarmonyOS NEXT 可行性 | M10 | **验证 HarmonyOS NEXT 的 Rust 桥接与签名构建** ArkTS/NDK N-API 调用 Rust，走 DevEco 签名构建与 AppGallery 测试。 | **在真机验证 HarmonyOS NEXT 的关键能力** 一台真机跑密钥、SSH/TLS、文件、CJK 与后台恢复，确认 ABI、许可证、备案和可分发地区；再决定完整功能移植。 |
| D10 Server 发行 | M14 | **构建 Server 签名镜像与部署流程** 签名 OCI、部署文档、兼容矩阵、备份与迁移、受限测试环境。 | **验证 Server 双架构部署、兼容与恢复** 两个 CPU 架构部署，升级失败恢复，客户端/Server 交叉版本联调，出口策略与 Serial 禁止拓扑可证明。 |

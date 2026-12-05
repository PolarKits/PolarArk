# ADR 0001 · Flutter/Dart 与 Rust 的应用边界

状态：已接受。关联 [项目骨架 Issue](https://github.com/PolarKits/PolarArk/issues/7)。

## 决策

Windows、macOS、Linux、iOS 和 Android 使用 Flutter/Dart 界面。Rust 维护资产、Vault、权限、连接、协议、查询、同步、Server 和 runner。Dart 负责渲染、交互、界面状态和系统权限的用户入口。HarmonyOS 继续验证独立宿主与同一 Rust 核心的兼容性。

## 备选方案

GPUI 提供原生 Rust UI，可减少部分桥接工作。当前项目同时面向桌面、移动和商店，维护者在完成自己的对照测试后选择 Flutter，以统一多端 UI 开发。按桌面与移动分别维护两套框架会增加布局、输入和打包的验证范围。

## 影响与验收

结果批次通过带所有权与取消语义的原生桥接交付，界面只请求视口所需的范围。各平台继续验证中文输入、无障碍、终端/RDP 帧、内存、帧延迟和签名发行。密钥与权限决策在 Rust 核心执行，渠道能力只影响该渠道暴露的操作。具体性能与驱动验收见 [数据工作台](../../planning/02-data-desktop.md)。

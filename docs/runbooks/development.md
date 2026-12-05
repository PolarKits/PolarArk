# 本地开发

使用根目录 `rust-toolchain.toml` 固定的 Rust 和 `.fvmrc` 固定的 Flutter。Flutter 的平台 SDK 和构建依赖按目标系统安装。目录职责、crate 和文件命名见 [仓库骨架](../planning/10-repository-layout.md)。

## 构建与测试

从仓库根目录运行 Rust 检查。Dart 包在各自目录解析锁定的依赖。

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
(cd apps/shared && flutter pub get --enforce-lockfile && flutter test)
(cd apps/desktop && flutter pub get --enforce-lockfile && flutter run -d linux)
```

桌面入口在 `apps/desktop`，移动入口在 `apps/mobile`，共享 Flutter 界面在 `apps/shared`。当前 CI 覆盖 Linux debug build 与共享 widget smoke test；原生桌面和移动启动未纳入 CI。改变宿主或发布渠道时按 [发行规划](../planning/06-distribution.md) 验证对应的安装、签名和能力边界。

## 提交

工作从 GitHub Issue 和独立 worktree 开始。建 PR 时写明候选 SHA 和实际验证结果。产品概况与已证实的阶段进度更新到 [项目 README](../../README.md)，执行证据保存在 Issue、PR 或 Actions。

[Issue 与 Milestone 规范](../planning/09-github-issues.md) · [治理引导](../../tools/governance/README.md) · [安全政策](../../.github/SECURITY.md)

## 按 Issue 启动与接力

1. 读取仓库根目录 `AGENTS.md`、目标 Issue、前置依赖、契约版本、批准记录、允许范围和已有候选 SHA。验收歧义、范围冲突、缺少批准或权限时停止并记录。
2. 人工确认没有其他执行者正在写同一 Issue，并在 Issue 中记录认领事件。当前是人工审计流程，没有机器级租约；维护者指定的单一写者是唯一并发边界。
3. 从已核对基线创建独立 worktree。任务分支使用扁平名称 `issue/<n>-e<epoch>-<machine-id>`，例如 `issue/123-e1-buildbox-a`。人工阶段的 `epoch` 和 `machine-id` 只用于审计，不表示已有 fencing。
4. 实施或复核后记录基线 SHA、候选 HEAD、环境、命令、预期、实际、证据链接和未验证项。`--dispatch-ready` 只是 CLI 纯结构预检，不授权、不设置标签、不触发派发；`dispatch:ready` 是未来协调器完成批准身份/引用/范围、依赖、租约与 epoch 校验后才可设置的状态标签，标签本身不授权。当前任务派发尚未启用，人工添加该标签会被 triage 移除。
5. 接力时，旧执行者先停止写入并归档 HEAD、测试结果和待办；新执行者 fetch 后重新核对基线、HEAD、批准摘要和依赖，再以新 `epoch` 创建分支。不得强推或删除他人任务分支。

任务分支规则只防止删除和 non-fast-forward 覆盖。原子认领、心跳、过期和旧 epoch 写入拒绝仍由 M00 #4 实现。

## 人工控制、审计与自动合并

| 动作 | 最小操作 |
| --- | --- |
| 暂停 `pause` | 停止新认领，让在途写入到达记录点或立即停止，并保持自动合并关闭 |
| 恢复 `resume` | 核对范围、批准、依赖、候选 SHA、规则和检查；旧 epoch 不得复活，必要时以新 epoch 重新认领 |
| 撤销 `revoke` | 停止新写入，等待在途操作完成或取消，使旧 epoch 失效；需要立即收回 GitHub 写能力时回收凭据并核对远端审计 |
| 接力 `handoff` | 旧执行者释放写权并归档 HEAD；新执行者 fetch、复验并记录批准摘要后，以新 epoch 接手 |
| 紧急绕过 `break-glass` | 先暂停并撤销；创建记录原因、范围、候选 SHA、风险、临时变更和恢复条件的 Issue；维护者做最小临时变更；随后恢复规则和设置、回读、重跑检查并归档证据 |

每次控制动作在 Issue 或 PR 中记录：时间、仓库、Issue、动作、操作者、租约/epoch、分支、基线 SHA、候选 HEAD、契约摘要、批准摘要、原因、前后状态、结果、证据链接和剩余风险。不得记录秘密或真实用户数据。

当前撤销依赖人工停止、凭据回收和审计核对，不能只靠分支命名；机器级 fencing 由 M00 #4 验收。自动合并保持关闭，直到独立 verifier、隔离 worker、门禁负例、机器级租约/fencing 和 M00 #6 独立 QA 全部通过。高风险工作始终人工合并；暂停、撤销、break-glass、协调器或 verifier 不可用、批准/依赖/检查不确定时，不得开启自动合并。完整门禁见 [治理与独立复核](../planning/05-governance.md)。

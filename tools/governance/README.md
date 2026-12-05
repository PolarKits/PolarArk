# GitHub 治理引导

- `python3 tools/governance/roadmap.py` 校验并预览产品和发布路线图，`--milestone M00` 用于预览单个阶段。
- `python3 tools/governance/roadmap.py --apply PolarKits/PolarArk --milestone M00` 显式写目标仓库。首次切换只导入 M00，验收后可移除筛选项分批导入。既有 Issue 和子任务由稳定 ID 识别，重跑补齐缺项。导入时设置原生类型、Milestone、Sub-issues 和 Blocked by，并为新 Issue 生成统一契约正文。单阶段导入须先生成它引用的前置 Issue。脚本从同一操作端单进程执行。成功创建的 Issue 编号写入本地状态日志，以应对 GitHub 列表的短时延迟。
- `python3 tools/governance/check_issue.py --type Task path/to/issue.md` 校验单份 Issue 正文；省略路径时从标准输入读取。类型支持 `Feature`、`Bug`、`Task` 和 `Milestone`。自动派发前加 `--ai-ready`，同时检查批准记录、`派发状态：就绪` 和未决占位。
- `python3 -m unittest discover -s tools/governance -p 'test_*.py'` 校验 Issue 契约、四类表单对应的章节结构，以及路线图生成正文。
- `main-ruleset.json` 为基础保护样板。在目标仓库的规划 workflow 确认输出名称与 GitHub Actions 来源后应用。先部署模板中的 Actions 检查，独立 App 完成验收后再在 required checks 加入其检查名与 ID。部署后通过分支规则 API 回读并执行负例。
- 通过 `gh api -X POST repos/OWNER/REPO/rulesets --input tools/governance/main-ruleset.json` 首次创建基础规则。已有同名规则时，通过管理界面或 API 更新原规则。保持目标仓库 squash-only、默认只读 Actions token，并要求完整 SHA 固定第三方 Actions。参见 [治理审计与验收](../../docs/planning/05-governance.md)。

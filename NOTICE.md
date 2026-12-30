# 来源与授权

SuperSpecFlow 使用 MIT License，见 `LICENSE`。

当前实现与审查方法适配自 [mattpocock/skills](https://github.com/mattpocock/skills)，固定修订 `c55ee46073ed923f86ce59a5eb3b6d895095d1b7`：

- `skills/engineering/tdd/SKILL.md` → `skills/ssf-build/references/tdd.md`
- `skills/engineering/diagnosing-bugs/SKILL.md` → `skills/ssf-build/references/diagnosing-bugs.md`
- `skills/engineering/code-review/SKILL.md` → `skills/ssf-review/references/code-review.md`

Copyright (c) 2026 Matt Pocock。完整上游 MIT 授权随两个参考目录的 `mattpocock-LICENSE.txt` 分发。本地版为中文精简适配，保留方法，取消逐项测试审批、强制双 agent、issue tracker 和自动提交；不是完整上游安装或自动更新。

底层编码行为与工程纪律适配自 [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)：

- Think Before Coding（编码前思考）
- Simplicity First（简单优先）
- Surgical Changes（外科手术式修改）
- Goal-Driven Execution（目标驱动执行）

对应参考见 `skills/ssf-build/references/karpathy.md`，来源固定为修订 `2c606141936f1eeef17fa3043a72095b4765b9c2` 的 README。本地为原则的中文概括，允许必要的测试边界与可读性提取，不是逐字复制，不要求独立命令。

上游该仓库未随附 LICENSE 文件，仅在 README 的 License 一节声明 MIT；本包据该声明进行适配与再分发，并在本文件保留来源、固定修订与改动说明。若上游后续补充或变更许可，请以更严格的条款为准并更新本文件。

## 工程方法补充参考（2026-10-10）

以下是本次独立编写方法指导时阅读的固定版本。新增指导基于本项目的领域与授权约定重新组织，未复制上游脚本、正文或整包工作流；原有 Matt Pocock 适配参考和随附授权继续保留。各参考文件末尾提供所用具体技能的固定链接，便于核对来源与本地取舍。

| 上游与固定修订 | 阅读的具体技能 | 本地采用位置与方法 |
|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers/tree/bb92a77741419a4ab5f06e711a283343f1ada0c3) | brainstorming、writing-plans、systematic-debugging、verification-before-completion、receiving-code-review | think 的场景澄清；plan 的任务完整性自检；build 的边界取证与假设检验；QA/ship 的证据对应；review 的反馈核实 |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/1be8e34187e34647bb83adc3a1323b26ae6f6abe) | incremental-implementation、api-and-interface-design、shipping-and-launch、code-simplification | plan/build 的可验证小步与契约追踪；git 的行为完整提交；ship 的兼容、恢复与观测；删除前查兼容动机与副作用顺序 |
| [garrytan/gstack](https://github.com/garrytan/gstack/tree/20eb6202fa8ea83a882e7c0463b722cd8a31af1e) | office-hours、plan-eng-review、review/checklist、qa、qa/sections/system-functional | think 的前提审视与方案比较；review 的高影响风险及误报反证；build/QA 的回归价值、原始旅程、持久终态与无副作用核验 |
| [affaan-m/ECC](https://github.com/affaan-m/ECC/tree/4eb71d92a39cab44ad40ac9d8a6a5ccb4029d6c2) | search-first、verification-loop、iterative-retrieval | build 的先复用再自建、按实际证据缺口收敛检索；QA 的分层检查与证据边界 |
| [mattpocock/skills](https://github.com/mattpocock/skills/tree/49dd158d1076134a641b33efb035946536778336) | skills/engineering/tdd、skills/engineering/code-review、skills/engineering/codebase-design | 公开行为测试、逐项红绿与需求/规范两个审查视角；删除抽象前判断复杂性是否转嫁调用方 |

未采用上游的固定阶段审批、逐项测试确认、强制多 agent、默认自动提交、强制全量构建、遥测或跨会话自动学习。方法参考不会扩大用户授权，也不覆盖宿主构建和运行限制。

2026-10-12 补充：独立编写的 `ssf-build/references/performance.md` 参考上述 Addy 固定修订的 `skills/performance-optimization/SKILL.md`，采用按症状测量、同条件比较和收益/代价取舍；think 的方案判断与 build 的契约检查参考上述 Matt 固定修订的 `skills/engineering/domain-modeling/SKILL.md`，采用业务术语辨析、边界场景与代码对照。未复制脚本或整套正文，不引入通用性能预算、默认术语文档/ADR 或额外入口。

2026-10-12 评估设施补充：参考 [agent-skills 的检查项完整性校验](https://github.com/addyosmani/agent-skills/blob/1be8e34187e34647bb83adc3a1323b26ae6f6abe/scripts/run-evals.js) 和 [gstack 的原始命令证据绑定](https://github.com/garrytan/gstack/blob/e23f7b807ff4788f6d7c90af2ab82960bd8c5851/lib/qa-evidence.ts)，在 `tests/behavior/` 独立实现严格结果汇总、固定输入保护、命令输出记录与陈旧证据检测。没有复制上游实现、英语分词评分、遥测或模型调用框架；中文触发通过独立自然请求及实际操作核验。评估工具仅按需运行，不进入七技能默认上下文。

3.1.0 的可选审查工具参考 [gstack 的历史发现核对](https://github.com/garrytan/gstack/blob/e6dd567349e85506127c2f4cf69a0392923c032c/review/SKILL.md#L696-L735)，对照评估参考 [Anthropic skill-creator 的基线比较](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/skill-creator/SKILL.md#L169-L231)。脚本与离线场景均为本地实现。

## 2026-12-14 工程方法与对照评估

以下方法用本项目的中文规则和离线工具独立实现。保留前述来源及授权，不安装外部工作流。

- Think 的专家四问参考 [Felix Rieseberg 的方法文章](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/)。Build 将前述 Karpathy 四条原则前置，详细取舍仍留在参考中。
- [Addy Osmani 性能优化](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/performance-optimization/SKILL.md) 用于慢代码片段与缓存成本判断。[Matt Pocock TDD](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/tdd/SKILL.md#L32) 用于核对测试替身与真实契约。
- [Matt Pocock 审查](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/code-review/SKILL.md#L21) 和 [gstack 回归检查](https://github.com/garrytan/gstack/blob/357429f3fdc3eb8d833a857ab3892df049e32a58/review/checklist.md#L41-L47) 用于工作区范围、特殊值、条件和副作用顺序。[ECC 验证循环](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/verification-loop/SKILL.md) 用于管道失败与目标环境验收。
- [Anthropic 盲评](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/agents/comparator.md) 和 [gstack 同组波动检查](https://github.com/garrytan/gstack/blob/357429f3fdc3eb8d833a857ab3892df049e32a58/eval-plan/SKILL.md#L186) 用于离线打乱终稿、排除重复会话和报告分差。评分由人按预设判据填写，不自动调用模型。

## 2026-12-26 审查结束条件

参考 [gstack 审查策略](https://github.com/garrytan/gstack/blob/357429f3fdc3eb8d833a857ab3892df049e32a58/docs/review-policy.md#L9-L86) 和[审查清单](https://github.com/garrytan/gstack/blob/357429f3fdc3eb8d833a857ab3892df049e32a58/review/checklist.md#L201-L224)，区分缺陷、建议和验证缺口，允许零发现，保留未解决的问题。结合前述 Matt Pocock、Superpowers、Karpathy 与 Addy Osmani 的方法，按实际契约核实建议、比较修复代价和行为变化。本地规则与样本独立编写，不引入上游发布轮次上限或自动修复流程。

## 2026-12-30 性能、排查、审查与规则对照

参考 [Cursor pstack](https://github.com/cursor/plugins/tree/aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb/pstack) 的 benchmark-checklist、attack-the-premise、blast-radius、Eval 和 no-prose。按需参考补充计时终点、共同前提和跨边界反例，离线评估增加删段对照与换位评阅。中文说明、样本与检查器独立编写。沿用本项目的七个入口、授权与证据规则，不引入上游运行时。

# SuperSpecFlow

[最新 Release](https://github.com/HobaoKing/SuperSpecFlow/releases/latest) · [3.3.2 更新说明](https://github.com/HobaoKing/SuperSpecFlow/releases/tag/v3.3.2) · [完整变更记录](CHANGELOG.md)

一个薄入口，加按需工程 skills。明确的小修复直接做；普通功能在会话里对齐目标后实现、验证；跨模块或跨会话工作只维护一份计划。

不依赖 OpenSpec 或 Superpowers，不要求 Spec ID、阶段签字、issue tracker、多 agent 或自动提交。

## 使用方式

| 场景 | 做法 |
|---|---|
| 问答、只读检查 | 直接处理，不创建流程文件 |
| 明确修复 | 定位 → 最小修改 → 针对性验证 |
| 审查与复核 | 首轮覆盖指定范围，修复后复验原问题和受影响路径。再审时复用仍充分的证据，追查遗漏和回归。允许零发现，未解决的问题和关键验证缺口仍会列出 |
| 普通功能 | 说明目标和验收点 → 实现 → 验证与 diff 检查 |
| 跨模块、跨会话 | 一份计划记录任务、验收、进度和必要风险 |
| 支付、权限、迁移、发布 | 根据实际影响补充负向验证、恢复和观测措施 |

会话授权持续有效，普通技术和测试选择由 agent 自主处理。提交、远端写入、发布、删除、权限、凭据和费用仍遵守实际授权范围。

## 可选审查与评估工具

默认审查在完成约定检查后结束。已证实的问题即使触发少见或修复复杂，也应报告。纯偏好或缺少依据的加固建议不会触发新一轮审查。

需要保留逐遍意见时，可在目标项目目录手动运行两遍审查工具。它使用 Python 3 和已配置的 Codex CLI，在同一会话中只读检查两次，将两份回答的原文保存在本地报告中。第二遍可以没有新增，第一遍仍成立的问题继续保留。

```bash
review="$HOME/.superspecflow/scripts/review-passes.py"
python3 "$review" --output ../review-001 < 任务.txt
python3 "$review" --resume ../review-001 --check-previous 上版审查.md
```

上例使用快捷安装的默认检出路径。从本地源码安装或自定义安装目录时，将 `review` 指向对应检出中的 [scripts/review-passes.py](scripts/review-passes.py)。

`--output` 使用新目录。新审查也可以带多个 `--check-previous`，支持 Markdown、纯文本和 JSON 字符串数组。工具先校验历史文件，保存两遍独立交付后，再用一次调用逐项复核并归档原件。`--resume` 须在首次审查的项目目录使用，只接收历史报告。已有旧报告缺少项目目录记录时，可以把原文传给新审查。

维护者可用同一任务、模型和权限[比较原生 Codex、发布版与候选版](tests/behavior/README.md#比较原生-codex发布版和当前工作区)，核对首轮遗漏、纠正次数和耗时。[离线盲评](tests/behavior/README.md#终稿盲评和同版本波动)可汇总终稿质量和同版本波动。3.3.2 支持交换两份答案的展示顺序，检查评分是否随位置变化。

## 怎么知道 skill 有没有用

采用技能后，首次进度会简述技能名、具体方法和目标，例如：

> 使用 ssf-build：先复现下载失败后额度未返还的问题，再修复首次下载和重试入口，验证成功只扣一次。

结束看实际结果与证据：原问题是否复现、改动解决了什么、哪些验证通过、哪些仍未验证。审查看触发条件、定位和影响；计划看可执行任务与验收；发布看实际版本与状态读回。方法说明并入正常对话，同一任务不重复播报；要求“只给结果”时省略过程说明。普通问答不强行触发 skill。

安装、执行、效果是三件事：

| 要确认的事 | 看什么 |
|---|---|
| 已安装且与当前源码一致 | `bash scripts/doctor.sh --codex-only`（也支持 `--claude-only` / `--antigravity-only` / `--all`） |
| 本次确实使用 | 会话实际读取的 `SKILL.md`、采用的方法与对应工具操作；一句“已启用”本身不算执行证明 |
| 是否改善结果 | 用相同任务比较原生宿主、已发布整包与候选整包，核对首轮漏项、误报、用户纠正次数和交付耗时，见 [行为验证](tests/behavior/README.md#比较原生-codex发布版和当前工作区) |

诊断只读，不自动安装或修复，不发送遥测。源码改进不会自动同步到已安装副本；只有同步安装并被会话实际读取后才能采用新规则。没有真实对照数据，不宣称技能提高了多少质量或节省了多少 token。

## 接入

### 远端一句话安装（推荐）

```bash
# 默认开启（同时支持 Claude Code、Codex 与 Antigravity）
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash

# 或指定单个客户端
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash -s -- --claude-only
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash -s -- --codex-only
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash -s -- --antigravity-only
```

重复执行同一条命令即更新到 master 最新发布：脚本会更新 `~/.superspecflow` 检出并重装，归本包所有但被你改过的文件会跳过并提示。试用开发分支用 `SUPERSPECFLOW_BRANCH=develop`，见 [安装说明](docs/installation.md)。

### 本地源码安装

在包目录执行：

```bash
bash scripts/install-global.sh --all
# 或 --claude-only / --codex-only / --antigravity-only；--both 表示只装 Claude Code 与 Codex
# 带 --append 可向已有全局指令文件补齐缺失的入口行
```

从 3.2.0 起，安装器为 Codex 保留规则路径，并把七项用途直接写进 `~/.codex/AGENTS.md`。旧版只有路径时，从本地源码运行 `bash scripts/install-global.sh --codex-only --append` 补齐。已有文件默认不改，`--yes` 不代表同意追加。Claude 和 Antigravity 仍用单行引用。

见 [安装说明](docs/installation.md) 和 [运行环境](docs/compatibility.md)。卸载使用 `scripts/uninstall-global.sh`。

## 按需入口

默认直接说目标。Codex CLI 可用 `$ssf-review` 显式选择，Claude Code 可用 `/ssf-review`。下表列出技能名。

| 入口 | 职责 |
|---|---|
| `ssf-think` | 找到实际问题，核对能推翻方案的前提，比较可行选择并推荐 |
| `ssf-plan` | 将目标拆成可验证的完整小步，安排依赖与高风险验证 |
| `ssf-build` | 只排查时定位根因，获授权后实现、修复或优化并自测 |
| `ssf-review` | 检查需求与正确性，按影响核查数据/权限/状态风险并排除误报 |
| `ssf-qa` | 专项验收按风险验证旅程、边界、恢复和最终状态，遵守只读限制 |
| `ssf-git` | 组织行为完整的提交，保护混合暂存区，核验合并和远端结果 |
| `ssf-ship` | 核对候选证据、新旧兼容、恢复条件；按授权发布并读回 |

已接入项目可直接使用自然语言，按意图选最直接的 skill；明确修复无需先走讨论、计划、独立审查流程。复合任务按已有授权续接。只读适用参考，复用未变化的规则和有效证据，不自动刷新安装、重复评审或无依据重跑检查；简短报告不省略必要交付。

用户已经要求“计划后直接实现”或已授权后续操作时，继续完成同一范围内的任务；“只讨论”“只计划”“只评估”则停在相应交付。计划按用户指定路径或已有文件维护，普通修复不因有多个步骤就生成计划。

### 自然语言示例

直接描述目标和限制即可，不必记住命令或先走完全部入口：

| 你可以这样说 | 对应处理 |
|---|---|
| “先查清保存失败后额度去哪了，别改文件。” | 只读排查，说明证据及未证实的原因 |
| “之前的 PR 审查说这两个入口都漏了校验，帮我复核。” | 逐项核实，给出适用版本和反证，不操作 PR |
| “这个版本能上吗？” | 先给出结论和必要条件，不执行部署 |
| “保存失败后额度没返还，修好并验证重试。” | 定位首次与重试入口，修复并完成基础自测 |
| “列表越来越慢，找出原因并优化，权限逻辑保持。” | 测量查询与等待成本，定位瓶颈，同条件复测 |
| “取消订单和退款在这份需求里是什么关系？” | 已有约定明确时直接解释；存在业务取舍时再讨论 |
| “只验收下载流程，不修改任何项目文件。” | 只读核验并报告问题，新增测试也不写入项目 |
| “根据现有计划继续，保留我的其他改动。” | 核对当前状态，沿用唯一计划和既有授权续接 |
| “提交当前改动并发布版本，写清更新说明。” | 按宿主流程提交、发布并读回版本与 Release 状态 |

## 方法来源

采用 [mattpocock/skills](https://github.com/mattpocock/skills)（TDD、缺陷定位、代码审查）与 [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)（编码前思考、简单优先、外科手术式修改、目标驱动执行）作为底层工程实践，随包提供精简适配版。取消逐项测试确认、强制双 agent、issue tracker 和自动提交。授权见 [NOTICE](NOTICE.md)。

工程方法进一步参考 Superpowers 的系统调试与计划自检、agent-skills 的渐进实现/接口设计/发布准备、gstack 的前提审视/风险审查/回归价值、ECC 的先查已有方案与分层验证，以及 Matt Pocock 的公开行为测试和需求/规范两个审查视角。每份方法参考携带固定修订来源，采用范围见 [NOTICE](NOTICE.md) 和 [设计记录](docs/plans/skill-effectiveness.md)。

这些方法融入现有七个入口：简单任务直接处理，复杂任务只加载相应参考；不增加新的角色链、必填流程文件、自动安装或上游整包依赖。使用反馈用于说明真实方法和证据，效果仍以任务结果检验。

## 维护

`routing/default.routing.md` 是规则源，公开的 AGENTS / CLAUDE / GEMINI routing 文件与它一致。`skills/` 负责工程方法，`commands/` 提供命令入口，`templates/` 提供可选模板。

本仓库 skill 的 `description` 使用单行无引号文本；包校验拒绝 YAML 块、多行续写及引用表示，再按字段值检查 1024 字节预算。该约定不依赖额外的 YAML 解析库。

计划生成脚本与计划、QA、发布模板随所属 skill 安装，资源路径相对于该 skill 的 `SKILL.md`；单独调用不依赖宿主项目存在 `templates/` 或已接入全局规则。计划、QA 公共模板与 skill 的 assets 副本由包校验保持一致。`skills/ssf-ship/assets/release-checklist.md` 是遵循宿主机制的通用模板；`templates/release-checklist.md` 保留本项目固定发布步骤，与 `docs/release-policy.md` 共同约束本项目发布。

行为评估的场景准备、专项核验与命令证据工具位于 `tests/behavior/`；fixture 生成成功不等于模型执行通过，合成场景也不代表生产或真机验收。

脚本与结构测试之外，按需使用 [Skills 行为验证](tests/behavior/README.md) 检查真实任务中的选择、续接、授权和证据边界；其结果与确定性测试分开记录。

## 参与开发与发布

功能提交在 `develop` 上累积，`master` 只通过发布合并提交前进（远端一句话安装拉取 master）。commit / PR 标题使用 `<英文类型>(<英文范围>): <中文摘要>`。版本档位判定树、发布顺序（Unreleased 归档 → VERSION bump → 发布提交 → 合入 master → tag → 推送 → 回合并 develop）、回滚方式见 [版本与发布策略](docs/release-policy.md)；分支与提交约定见 [分支与提交](docs/branching-strategy.md)。`major` 只在破坏既有契约时使用，`minor` 用于新增一类能力面（新宿主、新 skill、改变默认行为的 flag），`patch` 用于修复、文档和内部调整；发布提交只改 `CHANGELOG.md` 与 `VERSION`，`--no-ff` 合入 `master` 后按 `v<x.y.z>` 打 tag。随后基于该 tag 创建正式 [GitHub Release](https://github.com/HobaoKing/SuperSpecFlow/releases)，说明新增、优化、修复、升级方式与已知限制。Tag 固定源码提交，Release 提供版本说明和源码下载入口；两者共同构成可追溯的发布。各版本变更记录见 [CHANGELOG](CHANGELOG.md)。

提交忽略由具体仓库的 `.gitignore` 和仓库级校验负责，不放进可复用 skill、路由或 hook。

```bash
bash scripts/validate-pack.sh
bash scripts/test.sh
```

需要生成计划骨架时，可执行 `bash <pack>/scripts/new-plan.sh <topic> [project-dir]`，默认当前项目，生成 `docs/plans/<topic>.md`，不覆盖已有文件。

## 可运行示例

[会员续费提醒](examples/add-membership-renewal-reminder/README.md) 用一份计划、一个纯函数和一个单测文件展示完整的小改动；说明中附有提交消息示例。无需阶段表单或角色切换。

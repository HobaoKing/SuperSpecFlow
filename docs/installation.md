# 安装

安装同步本包能力，不安装 OpenSpec、Superpowers 或完整 mattpocock/skills。宿主已有规则优先。

## 全局能力

### 远端一句话安装（推荐）

```bash
# 默认开启（同时支持 Claude Code、Codex 与 Antigravity）
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash

# 若已有全局指令文件，可直接追加 --append 补齐入口行（免手动编辑）
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash -s -- --append

# 或指定单个客户端
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash -s -- --claude-only
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash -s -- --codex-only
curl -fsSL https://raw.githubusercontent.com/HobaoKing/SuperSpecFlow/master/scripts/bootstrap.sh | bash -s -- --antigravity-only
```

`scripts/bootstrap.sh` 是远端快捷安装入口，指向 master 分支；它会将仓库 clone/update 至 `~/.superspecflow`（可通过环境变量 `SUPERSPECFLOW_HOME` 自定义路径），并自动调用 `install-global.sh` 完成全局安装与默认配置。该路径只影响 bootstrap 的检出位置，本地源码安装（`bash scripts/install-global.sh`）不写入这个变量；`SUPERSPECFLOW_HOME` 仅在 bootstrap 安装路径中使用。另有两个仅 bootstrap 读取的变量：`SUPERSPECFLOW_REPO`（源仓库地址）与 `SUPERSPECFLOW_BRANCH`（源分支，默认 `master`）。试用开发分支时可显式指定 `SUPERSPECFLOW_BRANCH=develop`。

### 本地包安装

源码获取可使用 `git clone https://github.com/HobaoKing/SuperSpecFlow.git <pack>`。在目标版本的源码目录执行安装命令。

```bash
bash scripts/install-global.sh --all
# 或 --claude-only / --codex-only / --antigravity-only（单客户端）
# --both 表示只装 Claude Code 与 Codex、不含 Antigravity
# 添加 --append 可自动向已有全局指令文件顶部追加缺失的入口行
```

脚本向选定宿主同步 skills，Claude 另同步 commands。未归本包所有、用户修改过的文件及包含软链或特殊文件的技能目录会保留并提示。已有全局指令默认不改，只有 `--append` 或交互确认才会补到顶部。`--yes` 只关闭交互。安装不改写 settings.json，旧版手工添加的 SessionStart hook 按 CHANGELOG 迁移。

### Codex 新装与升级

从 3.2.0 起，安装器沿用 `~/.codex/skills/ssf-*`，在 `~/.codex/AGENTS.md` 中放置两行。第一项是原有的绝对路径引用，第二项是七个技能的用途摘要。两项顺序不影响检测。完整规则保存在 `~/.codex/superspecflow/AGENTS.global.md`。

旧版只有路径时，可在当前源码目录执行下列命令。仅补缺项，保留个人规则。若摘要已被编辑或存在多份，安装会保留原文并提示人工核对。非空的 `AGENTS.override.md` 可能覆盖默认全局指令，安装器不会自动写入该文件。

```bash
bash scripts/install-global.sh --codex-only --append
bash scripts/doctor.sh --codex-only
```

从 3.2.1 起，补入路径时恢复原有的 `appended SuperSpecFlow include to` 提示。若 Codex 已有路径、只缺用途摘要，安装器会提示 `appended SuperSpecFlow routing summary to`。自动化流程可用 `doctor.sh` 核对安装结果。

在支持的客户端用 [codex debug prompt-input](https://learn.chatgpt.com/docs/developer-commands) 本地核对项目约定、七个技能路径和入口摘要。输出可能包含私人指令，避免公开原文。只看到路径不能证明已读正文。实际使用须结合该次会话的读取和操作确认。

降回 3.1.0 或更早版本前，先从当前新版源码运行 `bash scripts/uninstall-global.sh --codex-only`，再从目标版本安装并核对个人规则。旧版安装器不识别用途摘要，直接覆盖安装可能留下该行。用户改写过的摘要需手动核对。

### Antigravity 写入位置

| 目标 | 路径 |
|---|---|
| 全局 rules | `~/.gemini/GEMINI.md`（写入 `@~/.gemini/superspecflow/GEMINI.global.md` include 行） |
| IDE 全局 skills | `~/.gemini/config/skills/ssf-*/` |
| CLI/IDE 全局 skills | `~/.gemini/antigravity-cli/skills/ssf-*/`、`~/.gemini/config/skills/ssf-*/` |
| wrapper 与安装记录 | `~/.gemini/superspecflow/` |

- Antigravity 没有用户自定义全局 slash 命令目录，因此只同步 skills：CLI 会自动把 skill 暴露为 `/ssf-*`，IDE 里可在输入框用 `/<skill-name>` 手动调用。
- `~/.gemini/GEMINI.md` 同时是 Gemini CLI 的全局指令文件；写入 include 行后 Gemini CLI 也会加载同一份路由，属预期行为，不需要时可改用 `--claude-only` / `--codex-only` 单独安装。
- 若 IDE 的 Customizations 面板之后重写了 `~/.gemini/GEMINI.md` 导致 include 行丢失，重新执行安装并使用 `--append`（或交互确认）补回 include。已接入时不会重复追加；未修改的 skills 会同步到当前包版本。

## 项目启用

全局安装后所有项目开箱即用，无需逐项目执行 init。

Claude 安装后重启会话即可加载全局指令并使 `/ssf-*` 进入命令补全。Codex 在新会话核对实际输入。Antigravity 重启 IDE / CLI 会话后 skills 与全局 rules 生效。

仅移除规则入口时，删除该宿主的路径行，Codex 还需移除用途摘要。独立技能此时仍可能被发现。要一起移除技能，请用下方卸载脚本。卸载只匹配标准整行，改写过的摘要需自行核对。

## 验证与卸载

每次安装完成自动读回本次写入的 skills/commands、安装清单、包来源、全局 wrapper 和已接入的路径及摘要；内容、归属或清单不符时返回非零，并停止退役清理。能力先在同目录暂存并比对源内容，复制损坏不替换旧版，替换失败尝试恢复旧版。

检查安装输出中的 skipped 提示，确认目标 skill 可用和包引用正确。重复安装会保护用户修改。重复执行上面的任一安装命令即更新到 master 最新发布：bootstrap 会更新 `~/.superspecflow` 检出并重装，归本包所有但被你改过的文件会跳过并提示。

需要排查“是否安装、生效”时，在所需源码版本的包目录运行 `bash scripts/doctor.sh --codex-only`（或 `--claude-only` / `--antigravity-only`，默认 `--all`）。它只读比较标准入口、渲染规则、来源、skill/命令内容和最近安装记录；支持路径中的空格，不执行宿主配置，不修改文件。

`MISSING` 表示缺失，`DISCONNECTED` 表示缺少标准路径或摘要，`OVERRIDE` 提示有优先级更高的全局文件，`STALE` 表示与当前源码不同，`MODIFIED` 表示摘要不一致或能力与最近安装记录不同，`UNOWNED` / `SOURCE` 表示归属或来源需核对，`UNVERIFIABLE` 表示无法按安装契约核验。退出码 0 仅代表所选宿主的安装内容一致；1 表示有待处理项；2 表示参数错误。其他来源或用户修改应先核对，不直接覆盖。标准 include 缺失时，独立 skill 或自定义加载方式仍可能可用。

安装状态不能证明会话实际读取，也不能证明效果更好。当前会话需核对真实读取与操作；新版在源码完成但未同步安装时，诊断会提示差异。只为诊断不需要重装或重启会话。

bootstrap 在切换版本前检查已跟踪文件修改，以及本地未跟踪、被忽略文件与目标版本的同名或父子路径冲突；冲突时保留工作区并中止，不冲突的本地文件不影响更新。本地 `update.sh` 只按 `pack-root` 记录重装已安装宿主，不拉取源码；包含 Antigravity 的双宿主组合也保持原范围。

安装读回通过后，才清理所选宿主安装记录中未被修改的退役 commands 与 skills，例如 3.0 移除的 `/ssf-init`。用户修改过的退役能力会保留并提示；同名但无本包安装记录的内容不会被清理；不扫描删除其他宿主、旧源码包或任意缓存。删除后确认目标已不存在再移除清单记录，汇总显示清理与保留数量。

用户修改、未知归属、软链或特殊文件导致的跳过，以及用户未同意接入 include，保留原有零退出码兼容行为，但明确报告部分安装或待处理项，不能视为全部已更新。本次可安全回收的暂存文件在退出时清理；若故障后暂存目录仍有旧版本，则保留并输出恢复位置，不当作垃圾删除。

`bash scripts/uninstall-global.sh --all`（或 `--claude-only` / `--codex-only` / `--antigravity-only` / `--both`）按安装记录卸载并保护用户修改，不操作项目数据。

`--purge` 还会删除源码包，必须在包目录之外执行；未卸载的宿主仍引用该包时，脚本会在任何卸载操作之前拒绝 purge。需要保留其他宿主时不要加 `--purge`。

卸载按各宿主的 `install-manifest.tsv` 记录删除本包装入的文件。若该清单丢失，已安装的 skills 会成为孤儿目录，需手动删除对应宿主的 skills 目录（如 `~/.gemini/config/skills/ssf-*`）并移除指令文件中的路径行和 Codex 摘要；重复安装不会覆盖用户在清单丢失前改过的文件。

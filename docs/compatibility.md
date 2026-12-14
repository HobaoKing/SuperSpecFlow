# 运行环境

脚本支持 macOS Bash 3.2+ 和 Linux，依赖 `git` 及常见 POSIX 工具。远端 bootstrap 需要 `curl`；开发测试需要 `bats`，静态检查需要 `shellcheck`。可运行示例及其 CI 测试需要 `python3` 命令（Python 3.8+），不依赖第三方 Python 包。文本检索优先 `rg`，包校验不依赖它。

脚本的系统工具调用需同时兼容 GNU（Linux）与 BSD（macOS）变体，CI 在 ubuntu 与 macos 两个 runner 上各跑一轮全量测试。权限位读取统一走 `file_mode()`（先 GNU `stat -c '%a'`，失败才退回 BSD `stat -f '%Lp'`）——不要把两种形式用 `||` 串联：GNU `stat -f` 是“文件系统”模式，它会先把文件系统信息打印到 stdout 再非零退出，串联兜底会把多行脏输出当成权限位。

Claude 使用 commands 和 skills；Codex 使用 skills 和项目指令，不假定支持 Claude 的 slash 注册；Antigravity 使用 skills 与全局 `GEMINI.md` rules，没有用户自定义全局 slash 命令目录，skill 由 CLI 暴露为 `/ssf-*`、IDE 中按 `<skill-name>` 手动调用。方法参考文件随 skill 目录安装，运行时无需访问上游或 issue tracker。

安装脚本将规则和实际包路径渲染到各宿主的全局 wrapper。Claude 和 Antigravity 继续使用原有单行引用。Antigravity 的 `~/.gemini/GEMINI.md` 也由 Gemini CLI 读取。

Codex 按 [AGENTS.md 发现顺序](https://learn.chatgpt.com/docs/agent-configuration/agents-md) 读取指令。`@路径` 在部分版本的初始输入中只是路径。为此安装器从 `routing/default.routing.md` 提取唯一的 `SuperSpecFlow 入口｜` 行，直接放进全局指令。它只说明技能选择和关键边界，完整规则仍在 wrapper 中，不能假设已自动展开。

[官方技能指南](https://learn.chatgpt.com/docs/build-skills) 列出用户路径 `~/.agents/skills`。本包沿用已验证的 `~/.codex/skills` 安装位置，避免在两处安装同名技能。用实际客户端核对可见入口，单凭磁盘文件不能确认模型选择。自定义 `CODEX_HOME` 时需自行对齐宿主读取位置，安装器仍写入 `$HOME/.codex`。

不支持 include 的宿主可手动将 `templates/integration/` 对应 snippet 追加到已有项目指令中，将 `<pack>` 替换为实际安装目录的绝对路径；不要覆盖宿主文件。snippet 先读取存在的项目覆盖文件，否则回退到包内 routing，不自动复制或同步整份规则。

宿主业务、构建和运行约束优先。SuperSpecFlow 不依赖或自动调用 Superpowers；两者共存时按宿主实际指令层级及用户指定的方法执行，本包不声明对其他插件的全局覆盖权。

技能负责方法，不管理宿主的 `.gitignore` 或特定文件的提交策略。

skills 中的 Markdown 资源链接相对于该 `SKILL.md` 所在目录。`ssf-plan` 自带默认路径计划生成器与模板，`ssf-qa`、`ssf-ship` 自带报告模板；复制整个 skill 目录即可保留这些依赖。包级 `scripts/new-plan.sh` 保留原 CLI，转调 skill 内同一个生成器。用户指定其他计划路径时直接编辑指定文件，不使用默认路径生成器。

安装见 [安装说明](installation.md)。

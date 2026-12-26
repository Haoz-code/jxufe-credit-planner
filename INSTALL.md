# 把江财学分助手装到自己的电脑

**把下面这条消息发给你平时用的电脑端 AI 助手。** 只发网址时，助手可能会先介绍项目。加上「请安装」就能说明你希望它做什么。

```text
请把 https://github.com/Haoz-code/jxufe-credit-planner 安装到我这台电脑上的当前 AI 助手，按仓库 INSTALL.md 操作。
优先装到我的个人技能目录，保留已有修改。装好后用虚构数据自检，再告诉我怎么开始自查。
如果你只能指导安装，请给我当前客户端的下载链接和点击步骤。不要登录教务系统或读取我的个人资料。
```

只想自己点几下？[选择 WorkBuddy、TraeWork、Qoder 等助手并下载](https://github.com/Haoz-code/jxufe-credit-planner#国内助手)。手机或只能聊天的网页可直接[复制免安装提问](https://github.com/Haoz-code/jxufe-credit-planner#免安装)。

**想先看图了解怎么用？** 将下载的 ZIP 完整解压，找到和 `SKILL.md` 同一层的 `学生登录与截图指南.html`，双击用浏览器打开。保留旁边的 `assets` 文件夹就能离线看图。从「准备材料」开始，或直接点「读懂结果」看学分算例。查看指南无需登录。

## 给接到安装请求的 Agent

先确认用户说的是安装、更新、试用还是了解项目。**只有用户明确要求安装或更新时才写入技能目录。** 下面的说明仅适用于当前用户授权的设备和客户端。下载页与技能市场的访问权限互不相同。

### 1. 确定能装到哪里

- 能确定当前客户端、能在该用户的电脑上操作时，按客户端支持的方式安装。个人安装便于跨项目使用。用户要求仅当前项目时，改用[项目目录](https://github.com/Haoz-code/jxufe-credit-planner#项目安装)。不改系统目录，不要求管理员权限。
- 若只知道链接，无法确定对方用什么，问一次「你用的是 WorkBuddy、TraeWork、Qoder，还是其他助手？电脑是 Windows 还是 Mac？」已知的信息无需再问。
- 只能访问远程沙箱或网页聊天时，说明无法写入对方的电脑。按下面的客户端给出一个合适的包和具体导入步骤。用户可以直接在对话中试用，不要声称已在本机安装。
- 发现同名技能先检查现有版本和来源。已可用时直接自检。遇到自定义修改或旧版本，保留原目录，说明差异，再按用户意愿更新。不要把不同版本的文件混在一起。

### 2. 只走符合当前客户端的一条路径

**用图形界面导入**　打开[项目最新发布页](https://github.com/Haoz-code/jxufe-credit-planner/releases/latest)，或读取 [GitHub 最新版本信息](https://api.github.com/repos/Haoz-code/jxufe-credit-planner/releases/latest)。从该版本的附件中选择下表对应的 ZIP。把实际下载地址发给用户，无法联网时直接指向[按平台下载](https://github.com/Haoz-code/jxufe-credit-planner#国内助手)。下载到本地后仍须在客户端完成导入和启用。

| 当前客户端 | 选哪份文件 | 导入和打开 |
| --- | --- | --- |
| [WorkBuddy](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) | 标准包 | 专家·技能·连接器 → 技能 → 添加技能 → 上传技能。在「已安装」确认启用，回到「新建任务」选择技能 |
| [TraeWork](https://docs.trae.cn/work_skills?_lang=zh) | 文件名含 `-root-` 的包 | 插件市场 → 技能 → 上传技能 → 确认。从「已安装」运行或输入 `/` 选择 |
| [Qoder](https://docs.qoder.com/zh/qoder/skills) | 标准包 | 扩展 → 技能 → 添加技能 → 上传 Skill。新建任务时输入 `/` 选择 |
| [Claude 网页版](https://support.claude.com/en/articles/12512180-use-skills-in-claude) | 标准包 | Plugins → Add → Upload plugin，确认已启用。此方式作用于账号中的技能 |

标准包名称形如 `jxufe-credit-planner-vX.Y.Z.zip`，里面有一层同名技能文件夹。根目录包名称形如 `jxufe-credit-planner-root-vX.Y.Z.zip`，第一层直接包含 `SKILL.md`。不要选 GitHub 自动生成的 Source code。不要把个人成绩或截图放进技能包。

**能使用本机文件夹**　优先使用当前助手的原生安装工具并指明来源 `https://github.com/Haoz-code/jxufe-credit-planner`，技能在仓库根目录。没有安装工具时，先在新建的临时目录解压标准包，检查来源和文件。可读取 GitHub 发布附件的 `digest` 时核对 ZIP 的 SHA-256。把解压后包含 `SKILL.md` 的整个 `jxufe-credit-planner` 文件夹放入当前客户端认可的目录。只复制这个技能，不复制用户工作区。以下路径中的 `~` 代表当前用户的主目录，客户端自定义设置优先。

| 客户端 | 常见个人目录 | 如何调用 |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `/jxufe-credit-planner` |
| [TRAE IDE 国内版](https://docs.trae.cn/ide_skills) | `~/.trae-cn/skills/` | 输入 `/` 选择 |
| [Qwen Code](https://qwenlm.github.io/qwen-code-docs/zh/users/features/skills/) | `~/.qwen/skills/` | `/jxufe-credit-planner` |
| [Kimi Code CLI](https://www.kimi.com/code/docs/kimi-code-cli/customization/skills.html) | `~/.agents/skills/` | `/skill:jxufe-credit-planner` |
| [Codex CLI 或 IDE 扩展](https://developers.openai.com/codex/skills/) | `~/.agents/skills/` | `/skills` 查看，或 `$jxufe-credit-planner` 调用 |
| [Cursor](https://cursor.com/docs/context/skills) | `~/.cursor/skills/` | 输入 `/` 选择 |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `~/.copilot/skills/` | 在 Chat 输入 `/` 选择 |

同一用户的 `~/.agents/skills/` 可能被多个助手发现。需要限制在一个客户端时，优先选它的专用目录或使用项目安装。示例路径 `~/.claude/skills/jxufe-credit-planner/SKILL.md` 中只有一层技能名。保留 `scripts`、`references` 和 `assets`。

**可选的终端安装**　面向已经有 Git、Node.js 22.20.0 及以上版本和 npx 的用户。这里使用第三方 [Vercel Skills CLI](https://github.com/vercel-labs/skills)，固定为本项目验证过的版本。只在已经确认目标和同名文件的情况下运行安装命令。普通学生直接导入 ZIP 即可。

先查看仓库中有哪些技能，不写入技能目录。

```sh
npx skills@1.12.2 add https://github.com/Haoz-code/jxufe-credit-planner --list
```

例如，给个人的 Claude Code 安装。请先把 `claude-code` 换成你正在使用的[客户端标识](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)，如 `trae-cn`、`codex`、`cursor` 或 `qwen-code`。不要把 WorkBuddy 当成 CodeBuddy。Windows 如果拦截 `npx.ps1`，可将命令开头替换为 `npx.cmd`。

```sh
npx skills@1.12.2 add https://github.com/Haoz-code/jxufe-credit-planner --skill jxufe-credit-planner --global --agent claude-code --copy
```

仅在当前项目使用时，在目标项目中执行并去掉 `--global`。安装工具可能使用共享技能目录。若本机没有这些工具，直接下载标准包即可，无须为本项目另装 Node.js。

### 3. 确认安装结果

1. 在目标位置核对 `SKILL.md` 的名称为 `jxufe-credit-planner`，并确认 `assets/example.json`、`references/course-library.json` 和 `scripts/check_install.py` 同时存在。界面导入则看「已安装」和开关。只在下载目录或临时目录看到文件时，说明还差哪一步。
2. 在**装好的技能目录**运行下面的命令。使用已有的 Python 3.10+，有指定 Conda 环境就用该环境。只有界面访问权时，在新对话选择技能，发送「检查安装，只用包内虚构数据」。无法执行脚本要如实说明。
3. 核算通过后，提示学生新建对话并选中技能，发送「开始自查」。首次需要学生本人登录并提供脱敏材料。不要在安装阶段打开教务系统、搜索个人文件、收集登录信息或要求学生提供成绩。

```sh
python -B scripts/check_install.py
```

虚构示例的「专业选修」要求 4 分，已学 3 分，下期新增 1 分。当前还差 1 分，未来通过并认定后预计差 0 分。核算过程无需访问网络。要验证内置 Excel 导出，可追加 `--excel`。它会在临时目录实际生成并检查两张工作表，结束后清理示例文件。

- 退出码 `0` 表示所选检查通过。未加 `--excel` 时没有验证 Excel。
- 退出码 `1` 表示核算检查失败，先核对文件是否完整、Python 版本是否合适。
- 退出码 `2` 表示核算已通过，但内置 Excel 导出不可用。可以用助手已有的表格功能，也可以改用对话表格或离线网页。若助手已自带 `@oai/artifact-tool`，可让它使用自己的 Node.js 运行自检。必要时将当前进程的 `JXUFE_NODE_MODULES` 指向可信运行环境的 `node_modules` 绝对路径再试。无需把依赖复制进技能目录。

**最后只回复与当前用户有关的信息**，包括实际安装位置或待完成的导入动作、已验证的能力和下一步。客户端尚未发现技能时，提示刷新或新开会话。读取示例结果不能替代客户端已加载的证据。

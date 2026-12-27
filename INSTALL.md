# 把「江财学分通」装到自己的电脑

**通识课查询与毕业学分统计助手**

只想查一门课？直接打开[在线查询页](https://haoz-code.github.io/jxufe-credit-planner/)，或让同学转发离线 HTML，用浏览器打开即可。想看毕业还差几分，就安装免费的 AI 技能。它能去重并分开统计已获、在学和下期已选，按毕业要求生成「学分总览」和「课程明细」两张 Excel 工作表。

「适用年级」合并显示，例如「2021–2026 级」。每年北京时间 9 月 1 日加入当年新生，此前显示到上一年级。标有「各年级」的网课通用。新生年级暂未收录时，查询页沿用最新校内表，点课名可核对依据。离线页也会自动更新年级，课程库有变动时再下载新版。

先选入学年级，输入课名或代码。按「校内课」「校级慕课」「尔雅」「智慧树」筛选，点课名看原表出处。可以[跟着《创造学》的图解试一次](./assets/readme/beginner-guide.webp)。所属板块按学校通识课程库标注，实际学分以教务处公布为准。查上课安排请看当期课表。

已下载的离线页不会自动更新。想用新版，打开在线查询页点「保存离线版」。收藏跟着浏览器和打开地址走，换设备或文件前建议先记下课程代码。

**① 把下面两行发给电脑上的 AI 助手，比如豆包、WorkBuddy。**

```text
帮我下载安装「江财学分通」
https://github.com/Haoz-code/jxufe-credit-planner
```

如果不能直接安装，按[手动安装教程](https://github.com/Haoz-code/jxufe-credit-planner#第一次怎么用)导入。装好后，在「已安装」里找到「江财学分通」并确认已启用。有些助手会显示安装标识 `jxufe-credit-planner`。已经装过旧版的同学，更新原技能即可。

**② 打开技能，发「帮我查学分」。** 默认一次列齐需要的资料。想按[新手引导图](./assets/readme/credit-guide.webp)逐步操作就说「新手引导」。

**③ 一次发齐，或者分批发。** 自己登录教务系统，照着[红框截图](https://github.com/Haoz-code/jxufe-credit-planner#教务操作)找表，遮住姓名和学号。截图、复制或上传都行。只查总分只需有效成绩。分批发完说「发完了」，助手会生成 Excel。

想直接核对毕业要求，也可以告诉它入学年份、专业和当前学期，发完要求、成绩和有关的选课记录后直接问。

```text
发完了，帮我看看每类学分拿了多少，还差几分？
这学期的课都过了，哪些还不够？
下学期已选的单独列，帮我做成 Excel。
```

还不想发个人资料？可以先[看一份示例](https://github.com/Haoz-code/jxufe-credit-planner#先看一份结果)，也可以请助手用自带示例生成 Excel。打开看有没有「学分总览」和「课程明细」。

**想先看图了解怎么用？** 将下载的 ZIP 完整解压，找到和 `SKILL.md` 同一层的 `学生登录与截图指南.html`，双击用浏览器打开。保留旁边的 `assets` 文件夹就能离线看图。从「准备材料」开始，或直接点「读懂结果」看学分算例。查看指南无需登录。

**只有文字聊天？** 可以先[查看课程库试算结果](https://github.com/Haoz-code/jxufe-credit-planner#先看一份结果)，再按[自查步骤](https://github.com/Haoz-code/jxufe-credit-planner#第一次自查)粘贴材料。没有安装技能时，请同时提供适用的课程库或教学计划。能否收到附件取决于助手的文件功能。

安装完整包后，通识课程库、网课指南摘要和对应清单已经在里面。可以先说「帮我查一下这门尔雅课归哪个模块」，再粘贴选课结果中的一行。[了解如何查网课](references/online.md)

## 给接到安装请求的 Agent

先确认用户说的是安装、更新、试用还是了解项目。**只有用户明确要求安装或更新时才写入技能目录。** 下面的说明仅适用于当前用户授权的设备和客户端。下载页与技能市场的访问权限互不相同。

### 1. 确定能装到哪里

- 能确定当前客户端、能在该用户的电脑上操作时，按客户端支持的方式安装。个人安装便于跨项目使用。用户要求仅当前项目时，改用[项目目录](#项目安装)。不改系统目录，不要求管理员权限。
- 若只知道链接，无法确定对方用什么，问一次「你用的是 WorkBuddy、TraeWork、Qoder，还是其他助手？电脑是 Windows 还是 Mac？」已知的信息无需再问。
- 只能访问远程沙箱或网页聊天时，说明无法写入对方的电脑。按下面的客户端给出一个合适的包和具体导入步骤。用户可以直接在对话中试用，不要声称已在本机安装。
- 发现同名技能先检查现有版本和来源。已可用时直接自检。遇到自定义修改或旧版本，保留原目录，说明差异，再按用户意愿更新。不要把不同版本的文件混在一起。

### 2. 只走符合当前客户端的一条路径

**用图形界面导入**　打开[项目最新发布页](https://github.com/Haoz-code/jxufe-credit-planner/releases/latest)，或读取 [GitHub 最新版本信息](https://api.github.com/repos/Haoz-code/jxufe-credit-planner/releases/latest)。从该版本的附件中选择下表对应的 ZIP。把实际下载地址发给用户，无法联网时直接指向[按平台下载](https://github.com/Haoz-code/jxufe-credit-planner#第一次怎么用)。下载到本地后仍须在客户端完成导入和启用。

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
2. 学生想拿到试用文件时，在已安装目录运行下方命令。使用已有 Python 3.10+，有指定 Conda 环境就用该环境。把输出换成技能外的全新私有目录。不要让学生在终端输命令。仅能操作界面时，在新对话选择技能，发送「生成试用 Excel」。不要打开教务系统或要求学生提供真实资料。
3. 打开生成的文件，确认有「学分总览」「课程明细」，课程库试算已获 1.5 分、已学 3 分，去重后 2 门。把实际文件作为附件交给学生。本机客户端也可给可打开的文件路径。只在远程环境写出了文件时，须明确能否下载。遇到不支持导出时给[首页示例](https://github.com/Haoz-code/jxufe-credit-planner#先看一份结果)，说明是预制示例。
4. 试用过样例再查个人学分时，另开对话选中技能。已验证安装且学生希望继续时，按 [SKILL.md](SKILL.md) 一次列齐还缺的资料。仅在明确想逐步操作时发四项菜单。只想找通识课时直接给查询页。

```sh
python -B scripts/check_install.py --demo-out ../jxufe-trial
```

只检查安装时，运行 `python -B scripts/check_install.py`。加 `--excel` 会生成再清理临时测试文件，`--demo-out` 才会保留 `jxufe-example.xlsx`。已存在同名文件时换一个新目录。退出码 0 表示所选检查通过，1 表示核算或安装检查未通过，2 表示未能导出或保存。

双页 Excel 支持仅用 Python 标准库生成。能加载 `@oai/artifact-tool` 的 Node.js 环境会优先使用原有导出器。没有运行权限时请说明哪些步骤无法验证。不要用预制示例冒充新生成的个人报告。

**最后只回复与当前用户有关的信息**，包括实际安装位置或待完成的导入动作、已验证的能力和下一步。客户端尚未发现技能时，提示刷新或新开会话。读取示例结果不能替代客户端已加载的证据。

## 其他安装方式

**经常跨项目使用**　优先按上文选择当前助手的个人技能目录。已装好 Git 和 Node.js 的同学也可以在上文找到从 GitHub 安装的命令。

**只用一次，助手能读本地文件**　用「打开文件夹」选解压后的 `jxufe-credit-planner`，在该窗口新建对话。发送「请先读当前文件夹的 SKILL.md，按说明生成试用 Excel，保存在技能文件夹外并把文件发给我。不要访问教务系统」。只有文字聊天时，走[免安装提问](https://github.com/Haoz-code/jxufe-credit-planner#第一次自查)。

**网页或桌面应用有 Skills 入口**

- [Claude 网页版](https://support.claude.com/en/articles/12512180-use-skills-in-claude)　左侧 [Plugins](https://claude.ai/plugins) → **Add → Upload plugin** → 选刚下载的 ZIP。在 **Your plugins** 确认启用。若侧栏显示 **Customize**，走 **Customize → Skills → + → Create skill → Upload a skill**。找不到入口时，检查文件创建权限或使用上方的文字聊天方式。
- [ChatGPT 桌面版](https://developers.openai.com/codex/skills/)　如果左侧有 **Skills**，先查找 `jxufe-credit-planner`。已装好时，在新对话输入 `@` 选择它。列表里没有且应用能打开本地文件夹时，按上面的「只用一次」操作。网页或手机端也可直接用[通用提问](https://github.com/Haoz-code/jxufe-credit-planner#第一次自查)。
- **其他支持 Agent Skills 的助手**　打开技能管理页，按客户端提示选择导入 ZIP 或文件夹。若要求提供仓库地址，填 `https://github.com/Haoz-code/jxufe-credit-planner`，技能路径选仓库根目录。没有此功能时，直接用通用提问。

## 项目安装

在本机新建一个私有文件夹，比如「我的学分」，用 Agent 打开它。在里面按下表新建对应目录，再把整个 `jxufe-credit-planner` 文件夹复制进去。**只选自己用的那一行**。重新打开该文件夹并新建对话。

| 使用的 Agent 和官方说明 | 在「我的学分」下放到哪里 | 怎么调用 |
| --- | --- | --- |
| [TRAE IDE](https://docs.trae.cn/ide_skills) | `.trae/skills/jxufe-credit-planner/` | 在项目对话输入 `/`，选技能后描述任务 |
| [Qwen Code](https://qwenlm.github.io/qwen-code-docs/zh/users/features/skills/) | `.qwen/skills/jxufe-credit-planner/` | 输入 `/skills` 查看，或 `/jxufe-credit-planner` 后接问题 |
| [Kimi Code CLI](https://www.kimi.com/code/docs/kimi-code-cli/customization/skills.html) | `.agents/skills/jxufe-credit-planner/` | 在项目根目录启动会话，输入 `/skill:jxufe-credit-planner` 后接问题 |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/jxufe-credit-planner/` | 终端里启动 Claude Code，输入 `/jxufe-credit-planner` 后接问题 |
| [VS Code + GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `.github/skills/jxufe-credit-planner/` | 打开 [Chat](https://code.visualstudio.com/docs/copilot/customization/agent-skills)，输入 `/`，选技能名 |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills/jxufe-credit-planner/` | 打开 Agent 对话，输入 `/` 查找或在问题里写出技能名 |
| [OpenCode](https://opencode.ai/docs/skills/) | `.opencode/skills/jxufe-credit-planner/` | 在该目录的项目会话中说「请加载 jxufe-credit-planner 做学分自查」 |
| [Codex CLI 或 IDE 扩展](https://developers.openai.com/codex/skills/) | `.agents/skills/jxufe-credit-planner/` | 输入 `/skills` 查看，或输入 `$jxufe-credit-planner` 后接问题 |

<details>
<summary>不知道怎么建带点的目录，或者装完后找不到技能？</summary>

- 以 VS Code 为例，点「文件 → 打开文件夹」，选「我的学分」。在左侧资源管理器新建 `.github`，里面再建 `skills`。把解压后的技能文件夹拖进去，最后应能打开 `我的学分/.github/skills/jxufe-credit-planner/SKILL.md`。在 VS Code 命令面板运行 `Chat: Open Customizations`，点 **Skills** 查看。
- 保留 references、assets、docs、scripts 等完整目录。离线入口为 [docs/index.html](docs/index.html)，可以单独复制给同学。
- Windows 文件资源管理器可在「查看 → 显示」勾选「隐藏的项目」。macOS 在访达按 `⌘ + Shift + .` 显示隐藏目录。
- 更新前备份自己修改过的文件，再用新版替换原技能目录。个人成绩和报告单独保存在私有目录，不要放入公开仓库。
- 若已在个人技能目录安装过，只需确认当前会话能发现它。无需在项目内重复安装。

</details>

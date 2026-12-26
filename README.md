<p align="center">
  <a href="https://news.jxufe.edu.cn/news-show-77942.html">
    <img src="./assets/readme/jxufe-logo.jpg" width="340" alt="江西财经大学校徽与中英文校名">
  </a>
</p>

<h1 align="center">江财学分规划与选课助手</h1>

<p align="center">
  <strong>JXUFE Credit Planner</strong> · 面向江西财经大学本科生的非官方 Agent Skill
</p>
<p align="center">
  <a href="#发给你的助手"><strong>让助手帮你装</strong></a>　·
  <a href="https://github.com/Haoz-code/jxufe-credit-planner/releases/latest">手动下载</a>　·
  <a href="#国内助手">WorkBuddy 等国内助手</a>　·
  <a href="#免安装">免安装使用</a>　·
  <a href="#下载安装">安装到助手</a>　·
  <a href="#教务操作">教务系统操作</a>　·
  <a href="./CHANGELOG.md">更新记录</a>
</p>

**我还差几分？哪几门课算进去了？下学期选的课能补上吗？**

按你的年级、专业和培养方案核对学分，默认输出「学分总览」和「课程明细」。也可以只问选课时间、课程归属或班次冲突。

## 发给你的助手

**复制下面整段，发给电脑上常用的 AI 助手。** 不用先学命令，也不用发成绩或账号。转给同学时，分享[这个入口](https://github.com/Haoz-code/jxufe-credit-planner#发给你的助手)即可。

```text
请把 https://github.com/Haoz-code/jxufe-credit-planner 安装到我这台电脑上的当前 AI 助手，按仓库 INSTALL.md 操作。
优先装到我的个人技能目录，保留已有修改。装好后用虚构数据自检，再告诉我怎么开始自查。
如果你只能指导安装，请给我当前客户端的下载链接和点击步骤。不要登录教务系统或读取我的个人资料。
```

1. **收到下载链接**　若助手只能指导你操作，按它给的入口导入 ZIP。WorkBuddy 可直接看[上传技能的步骤](#国内助手)。
2. **确认能用**　在新对话选择 `jxufe-credit-planner`，发送「检查安装」。助手会说明能否读到课程库、运行示例。需要 Excel 时可以加一句「也测一下 Excel 导出」。
3. **第一次核算**　发送「开始自查」，跟着提示截取毕业学分要求、复制有效成绩。要看在学进度再贴本学期正选。个人资料只放在私有对话，先遮住姓名和学号。

给接收链接的 Agent 和想自己操作的同学：[查看安装指南](./INSTALL.md)。本项目使用 [Agent Skills 规范](https://agentskills.io/specification)。只有在助手能访问本机且支持安装时，才能由它直接完成安装。

## 其他入口

| 你现在用什么 | 从这里开始 |
| --- | --- |
| 腾讯 WorkBuddy、TraeWork、Qoder 或 Kimi Agent | [按国内助手选下载包和导入方法](#国内助手) |
| 用豆包、DeepSeek、千问等聊天，或找不到技能入口 | [复制通用提问](#免安装)，把需要的表格发到同一个对话 |
| TRAE IDE、Qwen Code、Kimi Code CLI 等开发工具 | [查看项目目录和调用命令](#项目安装) |
| 能上传技能包、能打开本地文件夹的 AI 助手 | [下载并安装](#下载安装)，也可以只在当前对话读取文件夹 |
| 已经装好，准备登录教务系统 | [按页面准备材料](#教务操作)，然后[选一段提问](#提问示例) |
| 想先看看报告长什么样 | [查看虚构同学的 Excel 示例](#先看一份结果) |

## 免安装

打开常用 AI 助手，点「新建对话」。复制下面整段，填好空格发出去。接着按[教务操作](#教务操作)分条发材料，最后说「发完了」。**纯文字聊天也能照这个格式核对**，只能使用对话里实际提供的资料。

```text
我想核对江西财经大学本科毕业学分。我是 ____ 级，____ 专业，方向 ____，本学期是 ____。
如果你能读取 jxufe-credit-planner，请先按 SKILL.md 操作。读不到就只用我发的资料。
我会分几条发，请等我说“发完了”再汇总。用我的毕业要求、有效成绩和正选记录核对。
第一张表按模块列出要求、实得计入、在学、还差多少、是否达标。
第二张表列课程代码、课名、所属模块、计入学分、占模块要求的比例和依据。
同码课只算一次，选中或在学不能当作已获学分，下学期正选单独做预计。
归属不明的放“未标记”，认定额度不明的放“待认定”。必修只统计。
能导出就给我 Excel，否则直接在对话中列两张表。资料不足的地方请指出来。
```

只想问「这次什么时候选课」？直接发当期通知和问题，跳过下载、安装和成绩收集。

## 下载安装

按自己的助手选择一种方式即可。可直接[按平台下载](#国内助手)，也可以[从 GitHub 手动下载](#从-github-手动下载)，再按[其他安装方式](#其他安装方式)或[项目安装](#项目安装)操作。

## 国内助手

**只下载一份**。两种 ZIP 的课程索引、脚本和示例完全相同，区别在于打开压缩包时能否直接看到 `SKILL.md`。下表按官方文档整理，菜单可能随客户端版本和账号权限变化。

| 用哪个助手 | 点这里开始 | 从哪个界面进入 |
| --- | --- | --- |
| [腾讯 WorkBuddy](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) | [下载标准包](https://github.com/Haoz-code/jxufe-credit-planner/releases/download/v1.8.0/jxufe-credit-planner-v1.8.0.zip) | 左侧「专家·技能·连接器」→ 技能 → 添加技能 → 上传技能 |
| [TraeWork](https://docs.trae.cn/work_skills?_lang=zh) | [下载根目录包](https://github.com/Haoz-code/jxufe-credit-planner/releases/download/v1.8.0/jxufe-credit-planner-root-v1.8.0.zip) | 插件市场 → 技能 → 右上角「上传技能」→ 选择 ZIP → 确认 |
| [Qoder](https://docs.qoder.com/zh/qoder/skills) | [下载标准包](https://github.com/Haoz-code/jxufe-credit-planner/releases/download/v1.8.0/jxufe-credit-planner-v1.8.0.zip) | 扩展 → 技能 → 添加技能 → 上传 Skill → 选择一个 ZIP |
| [Kimi Agent](https://www.kimi.com/help/plugins-and-skills/use-skills-in-agent) | [复制提问，直接使用](#免安装) | 进入 Agent 模式。已有此技能时，输入 `/` 或点「+」选择它 |

### 用 WorkBuddy 做第一次自查

1. **导入技能**　在 [WorkBuddy 桌面端](https://www.workbuddy.cn/) 按上表打开「上传技能」，选择刚下载的标准包，保留 ZIP 格式。这里上传的是通用技能。个人成绩在后面的任务对话里单独发。
2. **确认启用**　回到「技能 → 已安装」，搜索 `jxufe-credit-planner`，查看开关是否打开。此项目由 GitHub 分发，无需在技能市场搜索。
3. **新建任务**　回到主界面点「[新建任务](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Task-Bar)」，在输入区选择刚安装的技能。想生成文件时使用 Agent 模式，先用这句话检查能否读取示例。

```text
请用 jxufe-credit-planner，按 assets/example.json 和它引用的虚构表格做对比演示。
告诉我“专业选修”要求几分、已学几分、下期新增几分，列出对应课程代码。不能运行脚本时请说明。
不用登录教务系统，也不用读取我的个人文件。
```

4. **核对结果**　当前示例的专业选修要求 **4 分**，已学 **3 分**，下期新增 **1 分**。下期课程通过并获认定后才可补足。若只看到说明，找不到示例，请确认上传了完整 ZIP。
5. **开始自己的自查**　再开一个新任务，选同一技能，粘贴[自查提问](#免安装)。按[教务操作](#教务操作)发脱敏的毕业要求截图和有效成绩。要看在学进度，再贴本学期正选。所有个人材料放在这个新任务里，最后发「发完了」。

<details>
<summary>TraeWork、Qoder 和 Kimi Agent 怎么继续？导入报错怎么办？</summary>

- **TraeWork**　上传名含 `-root-` 的包，打开 ZIP 第一层就能看到 `SKILL.md`。到「已安装」点技能卡片 →「运行技能」，或在输入框键入 `/` 选择。桌面本地任务和云端任务各有适用范围，确认你打开了相应的环境。
- **Qoder**　在「已安装」核对名称，回到任务输入框键入 `/` 选择技能。直接上传 ZIP，保留课程库、模板和脚本。
- **Kimi Agent**　未找到本技能时，用免安装提问并补充适用课程库的对应行。「Office 文档转技能」会根据文档创建新技能，无法据此确认已加载本项目的计算脚本。
- **提示找不到 SKILL.md**　若客户端要求该文件放在压缩包第一层，改用根目录包。若客户端让你选择文件夹，解压标准包后选择直接含 `SKILL.md` 的那一层。只需启用一份。
- **只返回文字**　请助手先在对话给出两张表。仅安装技能无法保证当前环境能导出 Excel。请勿为排查安装问题发送真实成绩、登录凭据或完整桌面截图。

</details>

### 从 GitHub 手动下载

1. 打开 [最新发布页](https://github.com/Haoz-code/jxufe-credit-planner/releases/latest)。从项目首页进入时，点 **Releases → Latest**。
2. 展开 **Assets**。标准包名为 `jxufe-credit-planner-vX.Y.Z.zip`，根目录包名为 `jxufe-credit-planner-root-vX.Y.Z.zip`。其中 `X.Y.Z` 是版本号。`Source code` 两项是 GitHub 自动打包的源码。
3. 上传技能包时保留 ZIP。若要手动放进项目文件夹，使用标准包，Windows 右键 ZIP →「全部解压缩」，macOS 双击 ZIP。找到下面这一层。

```text
jxufe-credit-planner/
├── SKILL.md                 ← 助手从这里开始读
├── 学生登录与截图指南.html   ← 双击可看离线操作说明
├── references/              ← 课程索引和核对规则
├── scripts/                 ← 学分计算和报告工具
└── assets/                  ← 示例和模板
```

### 其他安装方式

**经常跨项目使用**　优先按[个人安装指南](./INSTALL.md)选择当前助手的个人技能目录。已装好 Git 和 Node.js 的同学也可以在指南里找到从 GitHub 安装的命令。

**只用一次，助手能读本地文件**　用「打开文件夹」选解压后的 `jxufe-credit-planner`，在该窗口新建对话。发送「请先读当前文件夹的 SKILL.md，按需读取 references。只用虚构示例演示，不访问教务系统」。这次对话即可使用。只能传单个文件时，先传 `SKILL.md` 和与问题有关的已脱敏表格，缺的规则再补。

**网页或桌面应用有 Skills 入口**

- [Claude 网页版](https://support.claude.com/en/articles/12512180-use-skills-in-claude)　左侧 [Plugins](https://claude.ai/plugins) → **Add → Upload plugin** → 选刚下载的 ZIP。在 **Your plugins** 确认启用。若侧栏显示 **Customize**，走 **Customize → Skills → + → Create skill → Upload a skill**。找不到入口时，检查文件创建权限或使用上方免安装方式。
- [ChatGPT 桌面版](https://developers.openai.com/codex/skills/)　如果左侧有 **Skills**，先查找 `jxufe-credit-planner`。已装好时，在新对话输入 `@` 选择它。列表里没有且应用能打开本地文件夹时，按上面的「只用一次」操作。网页或手机端也可直接用[通用提问](#免安装)。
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
- 路径中同名文件夹只出现一次。保留 `references`、`assets` 和 `scripts`。如果复制的是下载时带版本号的外层目录，请改用它里面那一层。
- Windows 文件资源管理器可在「查看 → 显示」勾选「隐藏的项目」。macOS 在访达按 `⌘ + Shift + .` 显示隐藏目录。
- 更新前备份自己修改过的文件，再用新版替换原技能目录。个人成绩和报告单独保存在私有目录，不要放入公开仓库。
- 若已在个人技能目录安装过，只需确认当前会话能发现它。无需在项目内重复安装。

</details>

### 安装后用虚构数据试一次

```text
请检查 jxufe-credit-planner 的安装，只用包内示例，也测一下 Excel 导出。
告诉我实际验证过什么。如果不能运行脚本，请直接说明。不要打开教务系统。
```

手动核对时，打开含 `SKILL.md` 的文件夹，在终端运行 `python -B scripts/check_install.py`。再加 `--excel` 可以实际生成和检查临时工作簿。测试只用虚构材料。对话中能选到技能，才说明当前客户端已经发现它。

能看到示例计算结果后，再用个人材料。**能读说明、能执行脚本、能生成 Excel 是三种不同能力。** 本项目的核算脚本不需要显卡或 CUDA。只有文字功能时可以直接看对话表格。只有 Python 环境时可以生成离线网页。内置 Excel 导出工具另需 Node.js 和 `@oai/artifact-tool`。

## 教务操作

本人打开 [江西财经大学教务处](https://jwc.jxufe.edu.cn/) → **本科教务系统**，也可[直达登录入口](https://jwxt.jxufe.edu.cn/jxcjcaslogin)。在学校页面完成身份验证，进入 **主控**。不用把账号交给助手。

> **发之前先脱敏**　不要发登录页、密码、验证码、二维码、Cookie 或地址栏。遮住姓名、学号、联系方式和身份水印。请保留课程代码，助手靠它去重。个人材料不要贴到 GitHub 的 Issues、PR 或公开仓库。

| 我想知道 | 准备哪些材料 |
| --- | --- |
| 已经拿到几分，离要求还有多远 | ① 毕业学分要求 + ② 有效成绩 |
| 把正在修的课算进去，看看进度 | ① + ② + ③ 本学期正选。首次核对历年选课时补入学以来正选 |
| 下学期已选的课通过后，还缺什么 | 上一行的资料 + ③ 下学期正选，单独注明学期 |
| 某门网课或专业课到底算哪类 | 这门课的代码、名称、修读学期 + ④ 对应计划行或适用课程库 |
| 看选课时间或查撞课 | 时间只需当期通知。查撞课再给同一学期课表、正选和目标班号 |

### ① 截图　毕业学分要求

**主控 → 培养方案 → 毕业学分要求**

在「理论课程」「实践环节」旁点 **毕业学分要求**。从标题和「序号、项目、学分」表头开始截，一直截到最下方的 **合计**。多屏分几张，上下留一行重叠。项目名前的年份可能是方案版本，请另外写清自己的入学年级。

### ② 复制　有效成绩

**主控 → 学业成绩 → 学业成绩**

1. 时间选 **入学以来**，成绩类型选 **有效成绩**，修读范围选 **主修**。取消「限未通过」，点 **检索**。
2. 确认结果标题中有「有效」。从表头拖选到最后一门课，保留学期、课程代码、课程或环节、学分、类别和右侧的 **获得学分**。空白也要保留。
3. 按学期分段复制，有分页就逐页复制。向右滚动检查「获得学分」有没有漏掉。只抄课面学分或绩点，无法判断实际拿到几分。

### ③ 复制　选课结果

**主控 → 选课结果 → 选课结果**

如果进来先看到「调整教材」，切到 **选课结果** 标签。第一次核对全部历史，点 **查看入学以来正选结果**。再看学期选择框，确认历史里是否已包含本学期和下学期。

- **本学期**　选正在读的学期，复制学年学期、表头和全部正选行。保留课程代码、课名、学分、完整课程类别、选课状态。已结课待出分或还没开课的请注明。
- **下学期**　切到下学期再复制一次，分开发送。选课期间默认打开的可能是下学期。已在历史表里的记录无需重复发。
- **查撞课**　保留教学班号、校区、周次、星期和节次，同一门课的多段上课时间都要留着。

### ④ 按需截一行　课程归属

**主控 → 培养方案 → 理论课程 / 实践环节 / 查看教学计划表**

用课程代码找到那门课，截**模块标题、列名和课程所在行**，包含代码、课名、学分、完整类别。实习、论文等优先看「实践环节」。找不到依据就先列「未标记」。只提供选修要求时，必修只统计学分，差额留空。

### 怎么把这些发给助手

| 操作 | Windows | Mac 或手机 |
| --- | --- | --- |
| 复制表格 | 鼠标拖选表头至最后一行，按 `Ctrl+C`，回到聊天框按 `Ctrl+V` | Mac 用 `⌘C` 和 `⌘V`。手机长按选中文字，拖到末行，点复制再粘贴 |
| 截取区域 | 按 `Win+Shift+S` 框选表格，回到聊天框按 `Ctrl+V` | Mac 用 `Control+Shift+⌘+4` 框选后粘贴。手机截图并裁剪，点聊天框旁的「+」或回形针，选照片 |
| 现成的表格或 PDF | 点「+」或回形针 → 上传文件 → 选脱敏文件 | 手机在「文件」里选，截图可选相册 |

每条先写明内容，例如「【有效成绩】第 1/2 页」「【本学期正选】261」「【下学期正选】262」。这里的学期编号仅作示例。粘贴后看一眼首末两行和右侧列。表格错位可改用分段截图。菜单对不上时，只发脱敏后的主控菜单局部图。[查看详细操作指南](./references/manual.md)

## 提问示例

**自查或补一次归属**

```text
我发完了。请先列出各模块已达标、未达标和待核的情况，告诉我最需要核实哪门课。
我只想看现在的进度，先不推荐下学期课程。
```

```text
课程代码 ____，归入 ____ 模块，能计 ____ 分，依据是 ____。请只对我的记录更新后重算。
```

**对比上次和现在，顺便看下学期**

```text
这是上次的双页 Excel、本次完整有效成绩和正选记录。本学期 ____，下学期 ____。
请区分新学的课和以前在学、现在出分的课。重复课程只算一次。
再看看下学期的正选能补哪些模块，通过后预计还差几分。
```

没有旧报告也能用带学期的历史成绩对比。保留本项目生成的双页 Excel 原件（v1.6 起），下次可以接着核对同一位同学、同一主修范围的进度。

**只问选课时间或班次冲突**

```text
这是 ____ 学期的选课通知和课表。我在 ____ 校区，哪天可以选通识课？
请查一下 ____ 这门课有哪些班，和我的正选在哪几周、哪几节冲突。
请标明采用的通知版本和原文位置。
```

预排课表与修订版可以一起发，请注明版本。[查看更多选课问答](./references/semester.md)

## 先看一份结果

![虚构示例的学分总览，通识选修还差 1 分，专业选修有 3 分待出分](./assets/readme/overview.png)

这位虚构同学的**通识选修还差 1 分**。专业选修要求 5 分，已经拿到 2 分，另有 3 分正在修读。等《运营管理》通过并获认定，这个模块就够了。

<details>
<summary><strong>展开「课程明细」查看每门课的学分、占比和归属依据</strong></summary>

![虚构示例的课程明细，市场调研已计 2 分，占专业选修要求的 40%](./assets/readme/details.png)

《市场调研》已计入 2 分，占专业选修要求的 40%。《运营管理》还没出分，实得和占比暂时显示横线。示例中的课程、成绩和要求均为虚构。

</details>

### 读懂学分总览

| 表里的说法 | 怎么理解 |
| --- | --- |
| 已获 / 实得计入 | 已获看成绩单，实得计入还要有对应模块的归属依据。 |
| 已学 | 包括学完和本学期修读的课程。原来在学的课出分后，只增加实得。 |
| 下期新增 | 下学期正选中尚未计入已学的课程。同一代码只列一行，重选不重复加分。 |
| 未标记 | 暂无足够依据确定模块。学分保留在原始总数中，课程排在明细开头。 |
| 待认定 | 已知所属模块，可计额度或认定条件待核。外校网课可能共用额度。 |

如果只提供了选修要求截图，明确标注的必修课会单独统计，必修差额留空。对某门课有了新依据，回复课程代码、确认的模块和依据即可重算。需要更多细节时，可以要求生成完整复核版或离线交互网页。

## 数据范围与使用边界

- 公开版包含 2026 年 12 月 23 日修订的通识课程索引、262 学期课表时段及对应课代码。其他学期请提供当期材料。不同年级可能采用不同分类。[查看资料版本和适用范围](./references/knowledge.md)
- 默认由学生粘贴或上传资料。只有本人明确授权、已经登录且环境支持时，助手才尝试只读查看指定业务页。它不会替你登录、选课或退课。
- 脚本在运行它的环境中处理文件。使用云端助手时，发送的材料会交给相应服务处理。毕业审核快照只作历史参考。最终学分认定、班级余量和选课资格以学校记录为准。

<details>
<summary><strong>开发者使用说明与本地自检</strong></summary>

在解压后包含 `SKILL.md` 的目录运行。使用 Python 3.10 及以上版本，可在 Conda 环境中运行。内置 Excel 导出还需 Node.js 和可用的 `@oai/artifact-tool`。读取旧版 XLS 需 `xlrd`，读取文字型 PDF 需 `pypdf`。扫描件和截图需先核对并整理为表格。

先用虚构数据生成离线网页，输出在技能目录外。

```shell
python -B scripts/plan.py assets/example.json --out ../jxufe-demo --html
```

下面是回归测试和可选的 Excel 导出命令。只有 Python 时，可跳过两条以 `node` 开头的命令。

```shell
python -B scripts/test.py
python -B scripts/test_cases.py
python -B scripts/test_study.py
python -B scripts/test_modes.py
python -B scripts/test_review.py
python -B scripts/test_term.py
node scripts/test-visible.mjs
node scripts/book.mjs ../jxufe-demo/audit.json ../jxufe-demo/report.xlsx
```

在 `plan.py` 后使用 `--mode check` 自查或 `--mode compare` 对比。传入 `--baseline-report ../work/previous.xlsx` 可以读取上次的双页原件。在 `book.mjs` 命令末尾加 `--full` 生成完整复核版。[输入格式和参数说明](./references/input.md)

</details>

---

校徽与校名图片取自[江西财经大学党委宣传部《校徽释义》](https://news.jxufe.edu.cn/news-show-77942.html)，仅用于注明适用学校。本项目为非官方学习工具。

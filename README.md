<p align="center">
  <a href="https://news.jxufe.edu.cn/news-show-77942.html">
    <img src="./assets/readme/jxufe-logo.jpg" width="340" alt="江西财经大学校徽与中英文校名">
  </a>
</p>

<h1 align="center">江财学分规划与选课助手</h1>

<p align="center">
  <strong>JXUFE Credit Planner</strong> · 面向江西财经大学本科生的非官方 Codex Skill
</p>
<p align="center">
  <a href="https://github.com/Haoz-code/jxufe-credit-planner/releases/latest"><strong>下载最新版</strong></a>　·　
  <a href="https://jwxt.jxufe.edu.cn/jxcjcaslogin">本科教务系统</a>　·　
  <a href="./references/manual.md">截图与复制指南</a>　·　
  <a href="./CHANGELOG.md">更新记录</a>
</p>

**我还差几分？哪几门课算进去了？下学期选的课能补上吗？**

把教务系统的表格粘贴到 Codex，或上传脱敏截图和文件。助手会按你的入学年级、专业方向和培养方案，逐门核对学分，默认导出一份含两张工作表的 Excel。只想查选课时间或课程冲突时，直接提问就行。

## 先看一份结果

![虚构示例的学分总览，通识选修还差 1 分，专业选修有 3 分待出分](./assets/readme/overview.png)

这位虚构同学的**通识选修还差 1 分**。专业选修要求 5 分，已经拿到 2 分，另有 3 分正在修读。等《运营管理》通过并获认定，这个模块就够了。

<details>
<summary><strong>展开「课程明细」查看每门课的学分、占比和归属依据</strong></summary>

![虚构示例的课程明细，市场调研已计 2 分，占专业选修要求的 40%](./assets/readme/details.png)

《市场调研》已计入 2 分，占专业选修要求的 40%。《运营管理》还没出分，实得和占比暂时显示横线。示例中的课程、成绩和要求均为虚构。

</details>

## 安装到 Codex

把下面这段话发给 Codex，请它安装这个 Skill。

```text
请用 $skill-installer 从 https://github.com/Haoz-code/jxufe-credit-planner 安装这个 Skill。
SKILL.md 在仓库根目录，安装名称为 jxufe-credit-planner。
```

<details>
<summary>也可以下载 ZIP 手动安装</summary>

1. 打开 [最新发布页](https://github.com/Haoz-code/jxufe-credit-planner/releases/latest)，在 **Assets** 中下载 `jxufe-credit-planner-vX.Y.Z.zip` 并解压。
2. 将含有 `SKILL.md` 的整个 `jxufe-credit-planner` 文件夹放进 Codex 的技能目录。更新前请备份自己改过的文件。
3. 检查安装路径，确保中间只有一层同名文件夹。

| 系统 | 默认文件位置 |
| --- | --- |
| Windows | `%USERPROFILE%\.codex\skills\jxufe-credit-planner\SKILL.md` |
| macOS / Linux | `~/.codex/skills/jxufe-credit-planner/SKILL.md` |

如果设置过 `CODEX_HOME`，使用其下的 `skills` 目录。

</details>

安装后在 Codex 中输入 `$jxufe-credit-planner`，接着说明你想查什么。第一次可以先试试下面的自查示例。

## 第一次使用

### 1. 准备材料

本人登录 [江财本科教务系统](https://jwxt.jxufe.edu.cn/jxcjcaslogin)，进入「主控」。如果入口变化，可从 [教务处首页](https://jwc.jxufe.edu.cn/) 进入。**自查实得先准备前两项**，其他材料按需补充。

| 想查什么 | 在「主控」里找哪里 | 需要保留什么 |
| --- | --- | --- |
| 各模块要求多少分 | 培养方案 → 毕业学分要求 | 全部项目、学分和合计 |
| 已经拿到多少分 | 学业成绩 → 学业成绩 | 选择「入学以来」「有效成绩」「主修」，保留学期、课程代码、课名、学分和获得学分 |
| 本学期在学、下学期已选 | 选课结果 → 选课结果 | 学期、代码、课名、学分和选中状态。查冲突还需班号、周次和节次 |
| 某门课算在哪个模块 | 培养方案 → 理论课程或实践环节 | 对应课程所在行，包含代码、名称、类别和学分 |

首次核对全部选课，可再点「查看入学以来正选结果」。复制表格时带上表头，分开标注本学期和下学期。手机截图分多张也可以。[查看详细操作指南](./references/manual.md)

> **保护个人信息**　请遮住姓名、学号和联系方式。不要发送密码、验证码、登录二维码、Cookie 或带登录参数的地址。请勿将个人材料或报告上传到公开仓库、Issues 或 PR。

### 2. 复制一段话开始使用

**只查现在还差多少**

```text
$jxufe-credit-planner
我是 ____ 级，____ 专业，方向是 ____。本学期是 ____。
请按我的毕业要求做学分自查，列出每个模块已计入的课程、学分和差额。
把在学、待认定和未标记的课程分清楚，必修只统计。给我一份 Excel。
```

**对比上次和现在，顺便看下学期**

```text
$jxufe-credit-planner
这是我上次的 Excel、本次完整有效成绩和正选记录。本学期 ____，下学期 ____。
请区分新学的课和以前在学、现在出分的课。重复课程只算一次。
再看看下学期的正选能补哪些模块，通过后预计还差几分。
```

没有旧报告也能用有学期的历史成绩做对比。只看本期变化时不用提供下期课表。以后保留双页 Excel 原件（v1.6 起），就可以接着核对同一位同学、同一主修范围的进度。

**只问选课时间或班次冲突**

```text
$jxufe-credit-planner
这是 ____ 学期的选课通知和课表。我在 ____ 校区，哪天可以选通识课？
请查一下 ____ 这门课有哪些班，和我的正选在哪几周、哪几节冲突。
请标明采用的通知版本和原文位置。
```

只问时间，发当期通知即可。查冲突时再附同学期的正选。预排课表和修订版可以一起发，请注明版本。[查看更多选课问答](./references/semester.md)

### 3. 读懂学分总览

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
- 脚本在本地处理文件，发到对话里的资料会交给所用的对话服务处理。毕业审核快照只作历史参考。最终学分认定、班级余量和选课资格以学校记录为准。

<details>
<summary><strong>开发者使用说明与本地自检</strong></summary>

使用 Python 3.10 及以上版本，可在 Conda 环境中运行。生成 Excel 还需 Node.js 和可用的 `@oai/artifact-tool`。读取旧版 XLS 需 `xlrd`，读取文字型 PDF 需 `pypdf`。扫描件和截图需先核对并整理为表格。

在仓库根目录运行以下命令。示例使用虚构数据，输出位置在仓库之外。

```shell
python -B scripts/test.py
python -B scripts/test_cases.py
python -B scripts/test_study.py
python -B scripts/test_modes.py
python -B scripts/test_review.py
python -B scripts/test_term.py
node scripts/test-visible.mjs
python -B scripts/plan.py assets/example.json --out ../jxufe-demo --html
node scripts/book.mjs ../jxufe-demo/audit.json ../jxufe-demo/report.xlsx
```

在 `plan.py` 后使用 `--mode check` 自查或 `--mode compare` 对比。传入 `--baseline-report ../work/previous.xlsx` 可以读取上次的双页原件。在 `book.mjs` 命令末尾加 `--full` 生成完整复核版。[输入格式和参数说明](./references/input.md)

</details>

---

校徽与校名图片取自[江西财经大学党委宣传部《校徽释义》](https://news.jxufe.edu.cn/news-show-77942.html)，仅用于注明适用学校。本项目为非官方学习工具。

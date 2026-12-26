# 江财学分规划与选课助手

**JXUFE Credit Planner** 是面向江西财经大学本科生的非官方 Codex Skill。把教务系统的正选结果粘贴到对话里，按自己的年级、专业和培养方案核对学分，查看下学期还要补哪些课。

默认交付 Excel，按需生成离线交互网页。程序不会代替你登录、选课或退课。成绩和课程认定以学校最终记录为准。

## 一眼看懂两栏

| 毕业模块 | 要求 | 已学 | 已选 | 现在还差 | 下期后差 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 示例专业选修 | 8 | 6 | 2 | 2 | 0 |
| 示例通识选修 | 4 | 3 | 0 | 1 | 1 |

以上为虚构示例。**已学**包括已经学完和本学期修读的课程，**已选**只显示下学期正选。前瞻假设课程通过并获认定，跨学期重复选同一代码不重复加分。已获学分另查有效成绩。

展开模块可以查到课程代码、学分贡献、占比和归属依据。查不到对应关系的课会单列为「未标记」。有明确归属但受共享额度限制的课程标为「认定待核」。必修只统计，选修和限选可参考课表筛查冲突。

## 安装

1. 在 [Releases](https://github.com/Haoz-code/jxufe-credit-planner/releases/latest) 下载发布附件 `jxufe-credit-planner-vX.Y.Z.zip`，解压。
2. 将含 `SKILL.md` 的 `jxufe-credit-planner` 文件夹放入 Codex 的技能目录，例如 `~/.codex/skills/`。已有同名技能时请先保留自己的修改。
3. 在新对话中输入 `$jxufe-credit-planner`。也可以将仓库交给 Codex 的 Skill Installer 安装。

## 使用

登录 [江财本科教务系统](https://jwxt.jxufe.edu.cn/jxcjcaslogin)，进入「主控 → 选课结果 → 选课结果」。复制完整表头、课程行和学期，当前学期与下学期分开标注。首次核对可补充「查看入学以来正选结果」。复制困难时可上传脱敏截图或文件。

```text
$jxufe-credit-planner
我是 ____ 级 ____ 专业，在 ____ 校区。本学期 ____，下学期 ____。
请按已学、下学期已选两栏核对学分。每个模块列出课程、学分和还差多少。
必修只统计，归属不明的单列，选修给出不冲突的备选，导出 Excel。
以下为正选记录……
```

- 看达标情况需要「培养方案 → 毕业学分要求」。核实已获学分用「学业成绩 → 入学以来 → 有效成绩 → 主修」的获得学分列。
- 只在本人明确授权且已自行登录后，才尝试只读查看指定的教务页面。默认通过对话粘贴材料。
- [学生操作指引](references/manual.md) · [知识库与适用年级](references/knowledge.md) · [输入格式和运行命令](references/input.md) · [更新记录](CHANGELOG.md)

## 数据与隐私

请先移除姓名、学号和联系方式，勿发送密码、验证码、Cookie 或带登录参数的链接。**不要把个人材料、生成报表或登录截图提交到公开仓库、Issues 或 PR。** 脚本在本地处理文件。粘贴在聊天中的内容会发送给所使用的对话服务。

公开版带有 2026 年 12 月 23 日版通识课程索引、262 学期课表时段及对应课程代码。原始办公文档、教师、教室、合班名单和个人课业记录未打包。使用其他学期时，请提供当期课表和适用的课程库。课程余量、选课资格及考试安排需在教务系统复核。

## 本地自检

使用 Python 3.10+，可在 Conda 环境中执行。默认读写和离线网页生成使用标准库，读取旧版 XLS 另需 xlrd。生成 Excel 还需要可用的 Node.js 和 `@oai/artifact-tool` 环境。普通 Python 环境也可单独生成 JSON 和离线网页。

```shell
python -B scripts/test.py
python -B scripts/test_cases.py
python -B scripts/test_study.py
node scripts/test-visible.mjs
python -B scripts/plan.py assets/example.json --out ../jxufe-demo --html
node scripts/book.mjs ../jxufe-demo/audit.json ../jxufe-demo/report.xlsx
```

示例使用虚构课程。学生的材料和运行目录请放在仓库之外。

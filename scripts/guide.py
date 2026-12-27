"""Choose the next student-facing prompt. No student data, storage or network access."""
from argparse import ArgumentParser
import json

MENU = """你好，我是江财学分通。想查通识课，可以直接发课名或代码。想算学分，先选一个问题。
1　我已经拿了多少学分？
2　毕业要求里，哪几类还没修够？
3　下学期选的课都过了，还差几分？
4　下次选课该先看哪一类？
回一个数字就行，也可以直接说。我会一次带你找一张表。"""
PORTAL = "https://jwxt.jxufe.edu.cn/jxcjcaslogin"
BACKUP = "https://jwc.jxufe.edu.cn/"
PICTURES = "https://github.com/Haoz-code/jxufe-credit-planner/blob/main/assets/readme/"
NAMES = dict(year="入学年份", major="专业", term="在读学期", requirements="毕业要求",
             grades="有效成绩", current="本期选课", next="下期选课")
PROFILE = ("year", "major", "term")
TABLES = ("requirements", "grades", "current", "next")
STEPS = {
    "1": ("grades",),
    "2": PROFILE + TABLES[:3],
    "3": PROFILE + TABLES,
    "4": PROFILE + TABLES[:3],
}
PROMPTS = {
    "requirements": "点「主控 → 培养方案 → 毕业学分要求」。从项目名称截到最下方的「合计」，把截图发到这里。也可以复制整张表。",
    "grades": "点「主控 → 学业成绩 → 学业成绩」，选「有效成绩、入学以来、主修」，取消「限未通过」，点「检索」。从表头复制到最后一门课，别漏右边的「获得学分」。可以分学期粘贴，最后说「成绩发完了」。",
    "current": "点「主控 → 选课结果 → 选课结果 → 查看入学以来正选结果」。只复制正在读的学期，保留学期、表头、课程代码、课名、类别、学分和状态。没开课的请注明。只看已出分可以说「跳过本期」。",
    "next": "在「主控 → 选课结果 → 选课结果 → 查看入学以来正选结果」找到下学期，复制学期标题、表头和已选课程。还没选就告诉我，找不到可以先查当前进度。",
}
PICTURE = dict(requirements="requirements", grades="grades", current="selection", next="selection")
REPAIR = {
    "earned": (("grades",), "右边的「获得学分」没看清。请只补课程代码和这一列；如果只有一门，直接说课名和实际拿到的学分就行。"),
    "total": (("requirements",), "请补最后几行和「合计」，与上一张重叠一行。如果表里没有合计，请告诉我最后一行的项目名。"),
    "code": (("grades","current","next"), "请只补看不清的课程名称和对应课程代码，通常在课名前的方括号里。"),
    "semester": (("current","next"), "请只发这张表上方的学期标题，再说这是正在读的学期还是下学期。"),
    "status": (("current","next"), "请只补课程代码和「选课状态」那一列，好把正选、候补和退选分清楚。"),
}


def route(goal=None, have=(), partial=(), skip=(), *, done=False, new=False, missing_field=None):
    """The host classifies messages. Complete, incomplete and declined evidence are distinct."""
    if not goal:
        return dict(step="menu", message=MENU, progress=[])
    goal = str(goal)
    if goal not in STEPS:
        raise ValueError("请选择 1 到 4")
    have, partial, skip = set(have), set(partial), set(skip)
    if ((have | partial | skip) - NAMES.keys() or (partial | skip) - set(TABLES)
            or (have & partial) or (skip & (have | partial))):
        raise ValueError("同一项只保留最新的核实状态")
    if new and goal == "4" and not (have | partial).intersection(("grades", "current")):
        steps = ("requirements",)
    else:
        steps = STEPS[goal]
    if missing_field and (missing_field not in REPAIR or
            not partial.intersection(steps).intersection(REPAIR[missing_field][0])):
        raise ValueError("请标出与所缺字段对应的未收齐表格")
    # Only waive optional records on an explicit finish. Never treat silence as proof of no classes.
    if done:
        skip.update(set(steps).intersection(("current", "next")) - have - partial)
    missing = [k for k in steps if k not in have | skip]
    # Finish the table the student just sent, even if it came before the profile.
    if partial:
        priority=partial.intersection(REPAIR[missing_field][0]) if missing_field else partial
        missing.sort(key=lambda k:k not in priority)
    progress = []
    if PROFILE[0] in steps:
        progress.append(["基本信息", "已收到" if set(PROFILE) <= have else "待补" if have.intersection(PROFILE) else "待提供"])
    for k in steps:
        if k in TABLES:
            state = "已收到" if k in have else "待补" if k in partial else "跳过" if k in skip else "待提供"
            progress.append([NAMES[k], state])
    def result(step, message, **extra):
        return dict(step=step, message=message, progress=progress, **extra)
    if missing:
        k = missing[0]
        if k in PROFILE:
            need = [i for i in PROFILE if i in missing]
            example = dict(year="2023 级", major="软件工程", term="2026–2027 学年第一学期")
            msg = "告诉我你的" + "、".join(NAMES[i] for i in need) + "，比如「" + "，".join(example[i] for i in need) + "」。"
            if "major" in need:
                msg += "有专业方向可以一起说，学院选填。"
            if "term" in need:
                msg += "不知道学期代码，说现在读哪一学年、第几学期就行。"
            if goal=="4" and not have:
                msg += "刚入学也可以直接回「还没有成绩」。"
            return result("profile", msg+"不用发姓名和学号。", need=need)
        pic = "portal-" + PICTURE[k] + ".webp"
        msg = PROMPTS[k] if k not in partial else "这份"+NAMES[k]+"已收到一部分，请接着发缺的部分，前面的不用重发。"
        if missing_field:
            msg = REPAIR[missing_field][1]+"前面的不用重发。"
        if k=="grades" and goal=="4" and k not in partial:
            msg += "刚入学可以回「还没有成绩」，先看各类要求。"
        return result(k, msg, image="assets/readme/"+pic, fallback=PICTURES+pic,
                      portal=PORTAL, backup=BACKUP, incomplete=k in partial)
    req = "requirements" in steps and "requirements" in have
    earned = "grades" in have
    current = "current" in steps and "current" in have
    future = "next" in steps and "next" in have
    if not (earned or current or future):
        if req:
            return result("explain", "先解释各类要求和选课方向，个人实得和差额待查。")
        return result("insufficient", "还没有能核算的课程记录。可以先发一份有效成绩，或先看示例。")
    return result("report", "按已有材料核对后交付 Excel。", mode="compare" if future else "check",
                  focus="direction" if goal=="4" else "audit", earned_only=goal=="1",
                  requirements=req, grades=earned, current=current, next=future)


SITE="https://haoz-code.github.io/jxufe-credit-planner/"
def quick(goal="quick",have=(),partial=(),skip=(),*,done=False,new=False,missing_field=None):
    """One checklist from the missing evidence. Reuse the guided report decisions."""
    if goal=="courses":
        return dict(step="courses",message="打开江财学分通，输入课名或代码，也可以选蛟桥园、麦庐园或枫林园找校内课。选校级慕课、尔雅或智慧树时不用选校区。点课名看板块、参考学分和年级差异。校区参考 262 学期课表，实际学分以教务处公布为准。",
                    site=SITE,offline="docs/index.html",need=[])
    goal="2" if goal=="quick" else str(goal)
    have,partial,skip=set(have),set(partial),set(skip)
    state=route(goal,have,partial,skip,done=done,new=new,missing_field=missing_field)
    if state["step"] in ("report","explain","insufficient"):return state
    steps=("requirements",) if new and goal=="4" and not have.intersection(("grades","current")) else STEPS[goal]
    missing=[k for k in steps if k not in have|skip and not (done and k in ("current","next") and k not in partial)]
    # A final submission without targets can still support a private statistics report.
    if done and not partial and goal!="1" and "requirements" in missing and "grades" in have:
        if not have.intersection(("current","next")) and not set(PROFILE)<=have:
            return route(1,have)
        if set(PROFILE)<=have:
            return route(goal,have,skip=skip|{"requirements"},done=True)
    if done and not partial and goal!="1" and set(PROFILE)<=have and "current" in have and "grades" in missing:
        return route(goal,have,skip=skip|{"grades"}|({"requirements"} if "requirements" in missing else set()),done=True)
    lines=["把缺少的材料一起发来就好，截图、复制表格或文件都行。"]
    profile=[NAMES[k] for k in missing if k in PROFILE]
    if profile:lines.append("、".join(profile)+"。有专业方向请一起写。")
    for k in missing:
        if k not in TABLES:continue
        if k in partial:
            lines.append(REPAIR[missing_field][1] if missing_field and k in REPAIR[missing_field][0] else "补齐"+NAMES[k]+"缺少的部分。")
        else:lines.append(PROMPTS[k])
    lines.append("遮住姓名和学号。可以分批发，最后说「发完了」。需要一步一步看图就说「新手引导」。")
    return dict(step="batch",need=missing,portal=PORTAL,message="\n".join(lines),progress=state['progress'])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("goal", nargs="?", choices=tuple(STEPS)+("quick","courses","guided"),default="quick")
    parser.add_argument("--batch",action="store_true",help="按指定目标一次列齐缺少的材料")
    parser.add_argument("--have", nargs="+", choices=tuple(NAMES), default=[])
    for arg in ("partial", "skip"):
        parser.add_argument("--"+arg, nargs="+", choices=TABLES, default=[])
    parser.add_argument("--done", action="store_true")
    parser.add_argument("--missing-field", choices=tuple(REPAIR))
    parser.add_argument("--new", action="store_true")
    try:
        opts=vars(parser.parse_args())
        batch=opts.pop("batch")
        if opts["goal"]=="guided":answer=route()
        elif batch or opts["goal"] in ("quick","courses"):answer=quick(**opts)
        else:answer=route(**opts)
    except ValueError as e:
        parser.error(str(e))
    print(json.dumps(answer, ensure_ascii=False))


if __name__ == "__main__":
    main()

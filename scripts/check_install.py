"""Check the skill with sample inputs. Do not open a browser or accept student files."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references"
ASSETS = ROOT / "assets"
SKILL = "jxufe-credit-planner"
PUBLIC_INDEX = {"course-library.json", "pairs.json", "262.json", "online-rules.json"}
FIXTURES = ("grades", "requirements", "selection", "schedule", "plan")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_files():
    files = [
        "SKILL.md", "references/manual.md", "references/manifest.json", "references/guide.md",
        "scripts/guide.py", "agents/openai.yaml", "学生登录与截图指南.html",
        "references/online.md", "references/online-rules.json", "scripts/online.py", "scripts/lookup.py",
        "docs/index.html", "references/audit.md", "scripts/quick_audit.py", "scripts/catalog_site.py",
        *["assets/readme/portal-" + k + ".webp" for k in ("home","grades","requirements","selection")],
        "assets/trial.tsv", "scripts/excel_export.py", "assets/example.json", "assets/report.html",
        *["assets/" + k + ".tsv" for k in FIXTURES],
        *["scripts/" + k for k in (
            "plan.py", "enrollment.py", "ingest.py", "modes.py", "offers.py",
            "review.py", "study.py", "timing.py", "term_qa.py", "book.mjs",
            "simple.mjs", "full.mjs", "runtime.mjs")],
    ]
    for name in files:
        require((ROOT / name).is_file(), "缺少 " + name)
    md = (ROOT / "SKILL.md").read_text(encoding="utf-8-sig")
    require("name: " + SKILL in md.splitlines()[:6], "SKILL.md 中的技能名称不匹配")
    manifest = json.loads((REF / "manifest.json").read_text(encoding="utf-8-sig"))
    if (REF / "documents").is_dir() and not (REF / "course-library.json").exists():
        require(any((REF / "documents").glob("*.xlsx")), "本机课程库不完整")
        require(all((REF / n).is_file() for n in ("pairs.json", "262.json")), "本机索引缺失")
    else:
        require({row[0] for row in manifest} == PUBLIC_INDEX, "公开索引清单不完整")
        for name, size, digest in manifest:
            ref = REF / name
            require(ref.is_file(), "缺少 references/" + name)
            raw = ref.read_bytes()
            # Windows text checkouts may normalize line endings.
            data = raw if len(raw) == size else raw.replace(b"\r\n", b"\n")
            require(len(data) == size and hashlib.sha256(data).hexdigest() == digest,
                    "索引校验失败 " + name)


def run_example():
    from plan import build
    source = json.loads((ASSETS / "example.json").read_text(encoding="utf-8-sig"))
    # Only accept the fixed bundled fixture names, never paths from a personal config.
    cfg = {key: source[key] for key in (
        "year", "major", "campus", "term", "study_term", "next_term", "study_empty",
        "active_terms", "pending", "grade_count", "grade_total")}
    for key in FIXTURES:
        name = key + ".tsv"
        expected = name if key == "schedule" else [name]
        require(source.get(key) == expected, "示例路径已改变 " + key)
        cfg[key] = expected
    cfg["mode"] = "compare"
    data = build(cfg, ASSETS)
    module = next((m for m in data["summary"] if m["module"] == "专业选修"), None)
    require(module is not None, "示例缺少专业选修模块")
    keys = ("target", "studied", "newNext", "gap", "projectedGap")
    require([module.get(k) for k in keys] == [4, 3, 1, 1, 0], "示例学分与预期不一致")
    require(data["total"] == 3 and data["unmarked"]["codes"] == 1, "示例去重或未标记结果异常")
    return data


def trial():
    """Use published catalog entries and a conditional study scenario, without a student file."""
    from plan import build
    tables=(ASSETS / "trial.tsv").read_text(encoding="utf-8-sig").strip().split("\n\n")
    require(len(tables)==3, "试用材料不完整")
    cfg=dict(year=2023, major="课程库试算", study_term="261", mode="check", requirement_total=4)
    with tempfile.TemporaryDirectory(prefix="jxufe-trial-") as tmp:
        for key,table in zip(("requirements","grades","selection"),tables):
            cfg[key]=key+".tsv"
            (Path(tmp)/cfg[key]).write_text(table+"\n",encoding="utf8")
        audit=build(cfg,Path(tmp))
    require(audit["total"]==1.5 and audit["study"]["totals"]["studied"]["credits"]==3,
            "试用学分校验失败")
    require(len(audit["rows"])==2 and {r["id"]:r["module"] for r in audit["rows"]}==
            {"1004809881":"美育","1004505561":"发展指导"}, "课程库匹配或去重异常")
    require(all(m["leftStudy"]==0.5 for m in audit["summary"]), "试算的预计差额异常")
    return audit


def main():
    parser = argparse.ArgumentParser(description="仅用包内样例和课程库检查江财学分统计助手。")
    parser.add_argument("--excel", action="store_true", help="再用临时文件测试内置双页 Excel 导出")
    parser.add_argument("--demo-out",type=Path,help="在新的私有目录保留课程库试算 Excel")
    args = parser.parse_args()
    try:
        require(sys.version_info >= (3, 10), "核算需要 Python 3.10 或更高版本")
        check_files()
        run_example()
        data = trial()
    except (ValueError, OSError, ImportError, TypeError, KeyError, IndexError,
            StopIteration, zipfile.BadZipFile) as exc:
        print("核算自检未通过。", str(exc) or type(exc).__name__)
        print("请从同一版本重新取得完整技能包，保留已有文件和个人改动。")
        return 1
    print("核算自检通过。课程库试算已获 1.5 分、已学 3 分，去重后共 2 门。")
    if args.excel or args.demo_out:
        try:
            from excel_export import export
            if args.demo_out:
                target=args.demo_out/"jxufe-example.xlsx"
                route=export(data,target)
                print("已保留课程库试算表，文件位置",target.resolve())
            else:
                with tempfile.TemporaryDirectory(prefix="jxufe-test-") as directory:
                    route=export(data,Path(directory)/"example.xlsx")
                print("本次仅自检，未保留文件。需要示例请说“生成试用 Excel”。")
        except (OSError, ValueError, KeyError, zipfile.BadZipFile,
                ElementTree.ParseError, subprocess.TimeoutExpired) as exc:
            print("内置 Excel 导出未通过。", str(exc) if isinstance(exc, ValueError) else type(exc).__name__)
            print("可以在聊天中查看两张表。请勿交付旧文件。")
            return 2
        print("内置 Excel 导出通过。已核对学分总览和课程明细两张工作表。导出方式",route)
    else:
        print("本次未测 Excel。需要保留试用文件时，添加 --demo-out 和一个新目录。")
    print("查通识课直接打开 docs/index.html。统计学分请发「帮我查学分」，需要逐步指引可发「新手引导」。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

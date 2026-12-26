"""Check the skill on synthetic data. Do not open a browser or accept student files."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references"
ASSETS = ROOT / "assets"
SKILL = "jxufe-credit-planner"
PUBLIC_INDEX = {"course-library.json", "pairs.json", "262.json"}
FIXTURES = ("grades", "requirements", "selection", "schedule", "plan")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_files():
    files = [
        "SKILL.md", "references/manual.md", "references/manifest.json",
        "assets/example.json", "assets/report.html",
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


def test_excel(data):
    node = shutil.which("node")
    require(node, "未检测到 Node.js")
    with tempfile.TemporaryDirectory(prefix="jxufe-example-") as directory:
        folder = Path(directory)
        source, target = folder / "example.json", folder / "example.xlsx"
        source.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf8")
        result = subprocess.run(
            [node, str(ROOT / "scripts/book.mjs"), str(source), str(target)],
            cwd=ROOT, capture_output=True, timeout=90, check=False)
        if result.returncode and b"ERR_MODULE_NOT_FOUND" in result.stderr and b"@oai/artifact-tool" in result.stderr:
            raise ValueError("当前 Node.js 环境无法加载 @oai/artifact-tool")
        require(result.returncode == 0 and target.is_file(), "内置 Excel 导出未完成")
        with zipfile.ZipFile(target) as workbook:
            xml = ElementTree.fromstring(workbook.read("xl/workbook.xml"))
            names = [s.attrib["name"] for s in xml.findall(".//{*}sheet")]
            require(names == ["学分总览", "课程明细"], "示例工作表名称或数量异常")


def main():
    parser = argparse.ArgumentParser(description="仅用包内虚构材料检查江财学分助手。")
    parser.add_argument("--excel", action="store_true", help="再用临时文件测试内置双页 Excel 导出")
    args = parser.parse_args()
    try:
        require(sys.version_info >= (3, 10), "核算需要 Python 3.10 或更高版本")
        check_files()
        data = run_example()
    except (ValueError, OSError, ImportError, TypeError, KeyError, IndexError,
            StopIteration, zipfile.BadZipFile) as exc:
        print("核算自检未通过。", str(exc) or type(exc).__name__)
        print("请从同一版本重新取得完整技能包，保留已有文件和个人改动。")
        return 1
    print("核算自检通过。虚构示例中，专业选修要求 4 分，已学 3 分，下期新增 1 分。")
    print("当前差 1 分。下期课程通过并获认定后预计差 0 分。")
    if args.excel:
        try:
            test_excel(data)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile,
                ElementTree.ParseError, subprocess.TimeoutExpired) as exc:
            print("内置 Excel 导出未通过。", str(exc) if isinstance(exc, ValueError) else type(exc).__name__)
            print("可继续核算，使用助手自带表格功能、对话表格或离线网页。")
            return 2
        print("内置 Excel 导出通过。已核对学分总览和课程明细两张工作表。")
    else:
        print("本次未测 Excel。如需验证，可在同一命令后添加 --excel。")
    print("请在新对话中选择 jxufe-credit-planner，发送「开始自查」确认客户端已加载。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

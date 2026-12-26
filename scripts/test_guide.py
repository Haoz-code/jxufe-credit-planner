"""Fictional dialogues, material coverage and verified two-tab reports."""
import tempfile
import unittest
from pathlib import Path
from guide import route, PROFILE
from plan import build
from excel_export import portable, verify
from ingest import sheets

ROOT = Path(__file__).resolve().parents[1]


class Routing(unittest.TestCase):
    def test_public_name_everywhere(self):
        import re
        metadata=(ROOT/'agents/openai.yaml').read_text('utf8')
        brand=re.search(r'display_name: "([^"]+)"',metadata).group(1)
        self.assertIn(brand,route()["message"])
        for path in ('SKILL.md','INSTALL.md','学生登录与截图指南.html','docs/index.html',
                     'assets/report.html','scripts/simple.mjs','scripts/excel_export.py'):
            self.assertIn(brand,(ROOT/path).read_text('utf8'),path)
        page=(ROOT/'docs/index.html').read_text('utf8')
        self.assertIn('<title>'+brand,page)
        self.assertIn("a.download='"+brand,page)
        self.assertIn('name: jxufe-credit-planner',(ROOT/'SKILL.md').read_text('utf8'))

    def test_first_launch(self):
        self.assertEqual(route()["step"], "menu")
        self.assertEqual(route(2)["need"], list(PROFILE))
        self.assertEqual(route(2, ["year", "term"])["need"], ["major"])

    def test_one_sheet(self):
        self.assertEqual(route(1)["step"], "grades")
        self.assertTrue(route(1, ["grades"])["earned_only"])
        self.assertEqual(route(1, skip=["grades"])["step"], "insufficient")

    def test_skip_received_and_unordered(self):
        self.assertEqual(route(2, PROFILE+("grades",))["step"], "requirements")
        self.assertEqual(route(2, PROFILE+("grades", "requirements"))["step"], "current")
        received = PROFILE+("grades","requirements","current","next")
        self.assertFalse(route(2, received)["next"])
        self.assertTrue(route(3, received)["next"])
        self.assertEqual(route(4, received)["focus"], "direction")

    def test_partial_not_lost(self):
        s = route(3, PROFILE+("requirements","next"), partial=["grades"], done=True)
        self.assertTrue(s["incomplete"])
        self.assertEqual(s["step"], "grades")
        self.assertEqual(dict(s["progress"])["有效成绩"], "待补")
        self.assertEqual(dict(s["progress"])["下期选课"], "已收到")

    def test_forward_requires_input(self):
        facts = PROFILE+("requirements","grades","current")
        self.assertEqual(route(3, facts)["step"], "next")
        self.assertEqual(route(3, facts, done=True)["mode"], "check")
        self.assertEqual(route(3, facts+("next",))["mode"], "compare")
        self.assertEqual(route(2, facts[:-1], done=True)["mode"], "check")

    def test_missing_evidence(self):
        s=route(2, PROFILE+("requirements","current"), skip=["grades"])
        self.assertFalse(s["grades"])
        self.assertTrue(s["current"])
        self.assertFalse(route(2, PROFILE+("grades",),skip=["requirements"],done=True)["requirements"])

    def test_new_student(self):
        self.assertEqual(route(4, new=True)["step"], "requirements")
        self.assertEqual(route(4, ["requirements"], new=True)["step"], "explain")
        self.assertEqual(route(4, PROFILE+("requirements",),skip=["grades"],done=True)["step"], "explain")

    def test_bad_states(self):
        with self.assertRaises(ValueError):
            route(2, ["grades"], partial=["grades"])
        with self.assertRaises(ValueError):
            route("261")

    def test_repair_current_table_before_asking_for_profile(self):
        for sheet, key in (("grades","earned"),("current","status"),("next","semester"),
                           ("grades","code"),("requirements","total")):
            s=route(3,partial=[sheet],missing_field=key)
            self.assertEqual(s["step"],sheet)
            self.assertTrue(s["incomplete"])
        with self.assertRaises(ValueError):
            route(3,partial=["current"],missing_field="total")

    def test_repair_does_not_loop(self):
        s=route(2,PROFILE+("requirements",),partial=["grades"],missing_field="earned")
        self.assertIn("获得学分",s["message"])
        self.assertEqual(route(2,PROFILE+("requirements","grades"))["step"],"current")

    def test_illustrations(self):
        stages = ["requirements","grades","current","next"]
        for i, key in enumerate(stages):
            s=route(3, PROFILE+tuple(stages[:i]))
            self.assertEqual(s["step"],key)
            p=ROOT/s["image"]
            self.assertEqual(p.read_bytes()[8:12], b"WEBP")
            self.assertTrue(s["fallback"].endswith(s["image"]))


class FromGrades(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        self.cfg=dict(earned_only=True, grades=["有效成绩.tsv"])
        self.file=self.folder/self.cfg["grades"][0]
        self.file.write_text("学期\t课程\t学分\t获得学分\n251\t[0007]甲\t2\t0\n252\t[0007]甲\t2\t2\n"
                             "252\t[0007]甲\t2\t2\n252\t[1004505561]创造学\t1.5\t1.5\n"
                             "261\t[0008]乙\t3\t待出分\n",encoding="utf8")

    def test_without_profile(self):
        d=build(self.cfg,self.folder)
        self.assertEqual((d["total"], d["valid"], len(d["rows"])),(3.5,2,3))
        self.assertEqual(d["mode"],"check")
        self.assertIsNone(d["year"])
        self.assertEqual({r["module"] for r in d["rows"]},{"仅统计"})
        self.assertTrue(all(m["gap"] is None for m in d["summary"]))
        out=self.folder/"学生.xlsx"
        portable(d,out)
        verify(d,out)
        wb=dict(sheets(out))
        self.assertEqual(list(wb),["学分总览","课程明细"])
        self.assertNotIn("None",str(wb))
        self.assertNotIn("在学资料不完整",str(wb))
        self.assertEqual({r[9] for r in wb["课程明细"][6:]},{"0007","0008","1004505561"})

    def test_missing_earnings_column(self):
        self.file.write_text("课程\t学分\n[007]测试\t2\n",encoding="utf8")
        with self.assertRaisesRegex(ValueError,"获得学分"):
            build(self.cfg,self.folder)

    def test_zeros_are_not_unknown(self):
        self.file.write_text("课程\t学分\t获得学分\n[007]测试\t2\t0\n",encoding="utf8")
        d=build(self.cfg,self.folder)
        self.assertTrue(d["gradeSeen"])
        self.assertEqual(d["total"],0)

    def test_no_mixed_scope(self):
        for opts in (dict(targets={"美育":2}),dict(study_empty=True),dict(mode="compare"),
                     dict(selection=["已选.tsv"]),dict(focus="direction")):
            with self.assertRaises(ValueError):
                build(dict(self.cfg,**opts),self.folder)


if __name__=="__main__":
    unittest.main()

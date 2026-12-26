"""Regression tests for first use without a preinstalled spreadsheet runtime."""
import os, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
import check_install as ck
import excel_export as ex
from ingest import sheets
from plan import build
from review import prior_workbook


class ExcelTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir=Path(tmp.name)
        self.path=self.dir/'新同学 试用.xlsx'
        env=patch.dict(os.environ,{'PATH':'','PYTHONPATH':''})
        env.start()
        self.addCleanup(env.stop)

    def test_walkthrough(self):
        audit=ck.trial()
        self.assertEqual(ex.export(audit,self.path),'Python')
        front,detail=dict(sheets(self.path)).values()
        overview={r[1]:r for r in front[6:8]}
        self.assertEqual(float(overview['美育'][5]),0.5)
        self.assertEqual(float(overview['发展指导'][5]),2)
        self.assertIn('0.5',overview['发展指导'][7])
        self.assertIn('创造学',overview['发展指导'][7])
        rows={r[9]:r for r in detail[6:]}
        self.assertEqual(len(detail),8)
        self.assertEqual(float(rows['1004809881'][8]),0.75)
        self.assertEqual(rows['1004505561'][7:9],['—','—'])
        self.assertIn('第202行',rows['1004809881'][-1])
        self.assertIn('第301行',rows['1004505561'][-1])

    def test_separate_earned_and_in_progress(self):
        d=ck.trial()
        ex.export(d,self.path)
        front=dict(sheets(self.path))['学分总览']
        self.assertEqual(front[5][3:6],['已获计入','在学或待分','当前还差'])
        amounts={r[1]:list(map(float,r[3:6])) for r in front[6:8]}
        self.assertEqual(amounts,{'美育':[1.5,0,0.5],'发展指导':[0,1.5,2]})
        self.assertEqual(d['overview']['pending'],1.5)

    def test_focus_does_not_change_credit(self):
        from modes import explain
        d=ck.trial()
        audit=explain(d,'audit')
        direction=explain(d,'direction')
        for field in ('totals','counts','groups','pending'):
            self.assertEqual(direction[field],audit[field])
        self.assertNotEqual(direction['message'],audit['message'])
        self.assertEqual(set(direction['groups']['仍有缺口']),{'美育','发展指导'})
        with self.assertRaises(ValueError):explain(d,'unknown')

    def personal(self,**kw):
        for k,body in {
            'p':'课程代码\t课程名称\t学分\t模块\nA\t甲\t2\t美育\nB\t乙\t2\t发展指导\nC\t丙\t2\t必修课',
            'g':'学期\t课程\t学分\t获得学分\n251\t[A]甲\t2\t2',
            's':'学期\t课程\t学分\t选课状态\n261\t[B]乙\t2\t正选在学\n262\t[A]甲\t2\t正选'
        }.items():(self.dir/(k+'.tsv')).write_text(body+'\n',encoding='utf8')
        cfg=dict(year=2023,major='虚构专业',targets={'美育':2,'发展指导':2,'必修课':2},
                 study_term='261',next_term='262',grades='g.tsv',selection='s.tsv',plan='p.tsv')
        return build(dict(cfg,**kw),self.dir)

    def test_pass_awaited_and_repeat(self):
        d=self.personal(focus='direction')
        o=d['overview']
        self.assertEqual(o['groups']['已达标'],['美育'])
        self.assertEqual(o['groups']['本期通过后够'],['发展指导'])
        self.assertEqual(sum(map(len,o['groups'].values())),2)
        self.assertEqual(d['study']['totals']['newNext']['credits'],0)
        self.assertEqual(o['pending'],2)
        ex.export(d,self.path)
        row=next(r for r in dict(sheets(self.path))['学分总览'] if len(r)>8 and r[1]=='发展指导')
        self.assertEqual(row[8],'在学或待分')
        self.assertEqual(list(map(float,row[3:8])),[0,2,2,0,0])

    def test_enrollment_alone_no_pass_count(self):
        d=self.personal(grades=[],mode='check')
        self.assertFalse(d['overview']['counts'])
        self.assertFalse(d['overview']['groups']['已达标'])
        self.assertIsNone(d['summary'][0]['forecast'])
        ex.export(d,self.path)
        row=next(r for r in dict(sheets(self.path))['学分总览'] if len(r)>6 and r[1]=='发展指导')
        self.assertEqual((row[3],float(row[4]),row[5],row[6]),('待查',2,'待查','待查成绩'))

    def test_missing_current_is_not_zero(self):
        d=self.personal(selection=[],mode='check')
        self.assertIsNone(d['overview']['pending'])
        ex.export(d,self.path)
        row=next(r for r in dict(sheets(self.path))['学分总览'] if len(r)>6 and r[1]=='美育')
        self.assertEqual(row[4],'—')

    def test_only_grades_no_module_conclusions(self):
        d=self.personal(selection=[],targets={},mode='check',focus='direction')
        self.assertTrue(d['statsOnly'])
        self.assertFalse(d['overview']['counts'])
        self.assertFalse(any(d['overview']['groups'].values()))

    def test_no_silent_overwrite(self):
        self.path.write_bytes(b'original')
        with self.assertRaises(ValueError):ex.export(ck.trial(),self.path)
        self.assertEqual(self.path.read_bytes(),b'original')

    def test_reuse(self):
        d=ck.trial()
        ex.export(d,self.path)
        prev,passed=prior_workbook(self.path,dict(year=d['year'],major=d['major'],study_term='261'),d['rows'])
        self.assertEqual((len(prev),len(passed)),(2,1))
        self.assertNotIn('1004505561',passed)

    def test_compare(self):
        audit=ck.run_example()
        ex.export(audit,self.path)
        summary=dict(sheets(self.path))['学分总览']
        row=next(r for r in summary if len(r)>1 and r[1]=='专业选修')
        self.assertEqual([float(v) for v in row[5:8]],[3,1,0])
        self.assertEqual(row[8],'下期已选够')

    def test_literal_text(self):
        d=ck.trial()
        d['rows'][0]['name']='=2+3 & <示例>'
        ex.export(d,self.path)
        with zipfile.ZipFile(self.path) as z:
            for name in z.namelist():
                self.assertNotIn('externalLinks',name)
                doc=ET.fromstring(z.read(name))
                for f in doc.findall('.//{*}f'):self.assertNotIn('2+3',f.text)
        self.assertIn('=2+3 & <示例>',[r[2] for r in dict(sheets(self.path))['课程明细'][6:]])

    def test_required_course_with_electives_only(self):
        cfg=dict(year=2025,major='虚构专业',mode='check',study_term='261',
                 targets={'专业选修':4},grades='成绩.tsv',plan='计划.tsv')
        (self.dir/'成绩.tsv').write_text('学期\t课程\t学分\t获得学分\t课程类别\n251\t[TRY001]管理学\t3\t3\t必修课\n',encoding='utf8')
        for credit,other,expected in [(3,'','必修课'),(2,'','未标记'),(3,'TRY001\t管理学\t3\t专业选修\n','未标记')]:
            with self.subTest(credit=credit,other=other):
                (self.dir/'计划.tsv').write_text(f'课程代码\t课程名称\t学分\t模块\nTRY001\t管理学\t{credit}\t必修课\n'+other,encoding='utf8')
                d=build(cfg.copy(),self.dir)
                self.assertEqual(d['rows'][0]['module'],expected)
                self.assertEqual(d['total'],3)
                if expected=='必修课':
                    self.assertIsNone(d['summary'][-1]['target'])
                    ex.export(d,self.path)
                    self.assertEqual(dict(sheets(self.path))['学分总览'][7][5],'—')

    def test_without_grades(self):
        (self.dir/'选课.tsv').write_text('学期\t课程\t学分\t选课状态\n261\t[TRY001]虚构选修课\t2\t正选在学\n261\t[TRY002]另一个班\t3\t非正选在学\n',encoding='utf8')
        (self.dir/'要求.tsv').write_text('项目\t学分\n专业选修\t2\n',encoding='utf8')
        d=build(dict(year=2025,major='虚构专业',mode='check',study_term='261',requirements='要求.tsv',selection='选课.tsv'),self.dir)
        ex.export(d,self.path)
        front,details=dict(sheets(self.path)).values()
        self.assertEqual(front[6][5],'待查')
        self.assertEqual([r[9] for r in details[6:]],['TRY001'])
        self.assertEqual(details[6][1],'未标记')


if __name__=='__main__':
    unittest.main()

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

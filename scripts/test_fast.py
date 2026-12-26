"""Quick intake, teaching-record priority, and provenance. All students are fictional."""
import unittest,io
from contextlib import redirect_stdout
from catalog_site import search,render
from online import catalog_match
from plan import ROOT,REF,norm
from guide import quick
from ingest import sheets
from lookup import lookup
from quick_audit import run
import test_online as example
from test_online import SONG,MOOC,ER,HIST

class Quick(unittest.TestCase):
    setUp=example.Online.setUp
    audit=example.Online.audit

    def test_amount_increase_and_decrease(self):
        for face,received in [(2,2),(2,1),(1,1),(2,0)]:
            d=self.audit(f'261\t[{MOOC}]{SONG}\t{face}\t{received}')
            r=d['rows'][0]
            self.assertEqual((r['module'],r['credit'],r['count'],d['total']),('美育',face,received,received))
            self.assertEqual(r['creditDifference']['reference'],{'课程库':[1.5]})
            self.assertEqual(d['summary'][1]['gap'],2-received)
            self.assertIn('学分差异',r['why'])
            self.assertEqual(d['creditDifferences'],[MOOC])
    def test_external_not_overaccepted(self):
        d=self.audit(f'261\t[{ER}]国学智慧\t3\t3')
        r=d['rows'][0]
        self.assertEqual((r['module'],r['count'],d['total'],d['study']['shared']['ceiling']),(HIST,0,3,2))
        self.assertTrue(r['hold'] and r['creditDifference'])
    def test_selection(self):
        d=self.audit(selection=f'261\t[{MOOC}]{SONG}\t2\t正选')
        self.assertEqual((d['rows'][0]['studied'],d['rows'][0]['got'],d['summary'][1]['leftStudy']),(2,None,0))
        d=self.audit('261\t[X]示例课\t1\t1',f'262\t[{MOOC}]{SONG}\t2\t正选',mode='compare',term='262',next_term='262')
        self.assertEqual(d['summary'][1]['netNext'],2)
        self.assertEqual(d['summary'][1]['now'],0)
    def test_grade_and_selection_conflict_stays_on_hold(self):
        d=self.audit(f'261\t[{MOOC}]{SONG}\t1\t1',f'261\t[{MOOC}]{SONG}\t2\t正选')
        self.assertTrue(d['rows'][0]['hold'])
        self.assertEqual(d['total'],1)
    def test_plan_amount_is_a_reference(self):
        d=self.audit('261\t[TEST001]通识示例\t2\t2',mapping={'TEST001':['美育','计划',1,'通识示例']})
        self.assertEqual(d['rows'][0]['count'],2)
        self.assertIn('教学计划',d['rows'][0]['creditDifference']['reference'])
    def test_same_code_and_different_title(self):
        both=list(search('1004706251',2025))
        self.assertEqual(len(both),2)
        for title in both:
            d=self.audit('261\t[1004706251]'+title['n']+'\t2\t2',year=2025)
            self.assertEqual(d['rows'][0]['module'],title['m'])
        self.assertIsNone(catalog_match('Z','甲',2,{'Z':[('美育','甲',2,'1'),('发展指导','甲',1,'2')]},norm))
        d=self.audit('261\t[1004706251]不存在的同码课程\t2\t2',year=2025)
        self.assertTrue(d['rows'][0]['hold'])
    def test_lookup(self):
        txt=lookup(2023,SONG,MOOC,2,'261')
        self.assertIn('美育',txt)
        self.assertIn('课程库 1.5 分',txt)
        self.assertIn('教务 2 分',txt)
        self.assertFalse(self.audit(f'261\t[{MOOC}]{SONG}\t1.5\t1.5')['creditDifferences'])
    def test_page_data(self):
        self.assertEqual(render((REF/'course-library.json'),REF/'262.json'),(ROOT/'docs/index.html').read_text('utf8'))
        self.assertEqual([len(list(search(year=y))) for y in (None,2023,2024,2026)],[484,464,466,162])
        self.assertEqual([x['m'] for x in search('创造学',2023)],['发展指导'])
        self.assertEqual([x['m'] for x in search('创造学',2024)],['哲学、思维与语言'])
        self.assertEqual(len(list(search(kind='尔雅'))),91)
        self.assertTrue(all(r['a'] and r['c']==1 for r in search(credit=1,only262=True)))
    def test_offline_artwork(self):
        from base64 import b64decode
        page=(ROOT/'docs/index.html').read_text('utf8')
        encoded=page.split('src="data:image/webp;base64,',1)[1].split('"',1)[0]
        self.assertEqual(b64decode(encoded,validate=True),(ROOT/'assets/readme/campus-study.webp').read_bytes())
        self.assertNotIn('__CAMPUS__',page)
        self.assertNotIn('src="http',page)
        self.assertIn('jxufe-ge-favorites-v1',page)
    def test_guide_images(self):
        import re
        guide=(ROOT/'学生登录与截图指南.html').read_text('utf8')
        self.assertIn('href="docs/index.html"',guide)
        for image in re.findall(r'<img [^>]*src="([^"]+)"',guide):
            self.assertTrue(image.startswith('assets/readme/'))
            self.assertTrue((ROOT/image).is_file(),image)
        self.assertTrue((ROOT/'assets/readme/graduation.webp').is_file())
    def test_flow(self):
        self.assertEqual(quick('courses')['need'],[])
        self.assertEqual(quick()['step'],'batch')
        self.assertEqual(quick(have=['year','grades','term'])['need'],['major','requirements','current'])
        self.assertEqual(quick(have=['year','major','grades','term','requirements'],done=True)['mode'],'check')
        self.assertTrue(quick(have=['grades'],done=True)['earned_only'])
        self.assertTrue(quick('3',have=['year','major','term','grades','next','requirements','current'])['next'])
        self.assertEqual(quick('2',have=['year','major','term','current','requirements'],done=True)['grades'],False)
    def test_fast_workbook(self):
        a=self.base/'grades.tsv'
        a.write_text(f'学期\t课程\t学分\t获得学分\n261\t[{MOOC}]{SONG}\t2\t2\n','utf8')
        b=self.base/'req.tsv'
        b.write_text('项目\t学分\n美育\t2\n合计\t2\n','utf8')
        out=self.base/'report.xlsx'
        with redirect_stdout(io.StringIO()):
            run(['--grades',str(a),'--requirements',str(b),'--year','2023','--major','示例专业','--study-term','261','--study-empty','--out',str(out)])
        overview,detail=dict(sheets(out)).values()
        self.assertIn('学分差异',str(overview))
        self.assertNotIn('在学资料不完整',str(overview))
        self.assertEqual(float(overview[6][4]),0)
        self.assertIn('课程库 1.5 分',str(detail))
        self.assertEqual(float(detail[6][7]),2)
        self.assertEqual(float(overview[6][5]),0)
        self.assertEqual(sorted(x.name for x in self.base.iterdir()),['grades.tsv','report.xlsx','req.tsv'])

if __name__=='__main__':unittest.main()

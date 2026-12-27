"""Quick intake, teaching-record priority, and provenance. All students are fictional."""
import unittest,io
from datetime import datetime,timezone
from unittest.mock import patch
from catalog_site import latest_entry,cohort_rule,source_years,display_years
from contextlib import redirect_stdout
from catalog_site import search,render,totals,offerings,matching_sections,CAMPUSES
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
        self.assertEqual(render((REF/'course-library.json')),(ROOT/'docs/index.html').read_text('utf8'))
        self.assertEqual([len(list(search(year=y))) for y in (None,2023,2024,2020)],[484,464,466,162])
        self.assertEqual([x['m'] for x in search('创造学',2023)],['发展指导'])
        self.assertEqual([x['m'] for x in search('创造学',2024)],['哲学、思维与语言'])
        self.assertEqual(len(list(search(kind='尔雅'))),91)
        self.assertTrue(all(r['a'] and r['c']==1 for r in search(credit=1,only262=True)))
    def test_intake_rollover(self):
        for year in (2026,2027,2028):
            for month,day,hour,expected in [(1,1,0,year-1),(7,1,12,year-1),
                    (8,31,15,year-1),(8,31,16,year),(12,31,23,year)]:
                self.assertEqual(latest_entry(datetime(year,month,day,hour,tzinfo=timezone.utc)),expected)
    @patch('catalog_site.latest_entry',return_value=2026)
    def test_single_range_per_catalog_record(self,now):
        groups={'A':[2021,2022,2023],'B':[2024,2025]}
        self.assertEqual(display_years(groups,{'A':2,'B':3}),'2021–2026 级')
        self.assertEqual(display_years(groups,{'A':2}),'2021–2023 级')
        self.assertEqual(display_years(groups,{'B':3}),'2024–2026 级')
        self.assertEqual(display_years(groups,{'E':4}),'各年级')
        now.return_value=2024
        self.assertEqual(display_years(groups,{'B':3}),'2024 级')
        now.return_value=2028
        self.assertEqual(display_years(groups,{'B':3}),'2024–2028 级')
        groups['C']=[2027]
        self.assertEqual(display_years(groups,{'B':3}),'2024–2025 级')
        self.assertEqual(display_years(groups,{'B':3,'C':5}),'2024–2025、2027–2028 级')
    @patch('catalog_site.latest_entry',return_value=2026)
    def test_reference_is_only_for_browsing(self,_):
        rows=list(search(year=2026))
        self.assertEqual(len(rows),466)
        self.assertEqual(sum(r.get('referenceYear')==2025 for r in rows),304)
        self.assertEqual(sum('E' in r['s'] and 'referenceYear' not in r for r in rows),162)
        self.assertFalse(any('referenceYear' in r for r in search(year=2025)))
        self.assertEqual(totals(search(year=2026,only262=True),'麦庐园'),(82,195))
        r,=search('创造学',year=2026,campus='麦庐',day='周三')
        self.assertEqual((r['m'],len(r['sections'])),('哲学、思维与语言',3))
        with self.assertRaisesRegex(ValueError,'2026'):
            list(search(year=2027))
        d=self.audit('261\t[1004505561]创造学\t1.5\t1.5',year=2026)
        self.assertTrue(d['rows'][0]['hold'])
    @patch('catalog_site.latest_entry',return_value=2028)
    def test_new_sheet_replaces_reference(self,_):
        groups,_=source_years([('2026年修订 适用2024-2025级',[]),('校内',[['适用2026级']]),('外校网课（适用各年级）',[])])
        self.assertEqual(cohort_rule(groups,2026),('Y2026',None))
        self.assertEqual(cohort_rule(groups,2027),('Y2026',2026))
        self.assertEqual(cohort_rule(groups,2028),('Y2026',2026))
        self.assertEqual(cohort_rule(groups,2023),('E',None))
    @patch('catalog_site.load',side_effect=AssertionError('unexpected runtime schedule load'))
    def test_offline_directory(self,_):
        from catalog_site import directory,unique_courses
        data=directory()
        self.assertEqual((data['term'],data['campuses']),('262',list(CAMPUSES)))
        entries=unique_courses(data['courses'])
        self.assertEqual(len(entries),475)
        self.assertEqual(sum(len(v)>1 for v in entries),9)
        for x in data['courses']:
            self.assertLessEqual(set(x),{'id','n','m','c','t','s','conflicts','bundle','sites'})
            self.assertEqual('sites' in x,x['t']=='校内课')
            self.assertLessEqual(set(x.get('sites',[])),set(CAMPUSES))
        self.assertEqual([len(unique_courses(search(kind=t))) for t in ['校内课','校级慕课','尔雅','智慧树']],[301,12,91,71])
        self.assertEqual([len(v) for v in unique_courses(search('1004706251'))],[1,1])
        page=(ROOT/'docs/index.html').read_text('utf8')
        for label in ('id="year"','id="gradeTitle"','星期','termBox','class-list','课表行'):
            self.assertNotIn(label,page)
        for label in ('实际学分以教务处公布为准','所属板块','参考学分','年级有差异','校区待确认'):
            self.assertIn(label,page)
    def test_published_campuses(self):
        from catalog_site import unique_courses
        for module,counts in [('',[84,82,33]),('发展指导',[3,5,2])]:
            rows=unique_courses(search(module=module,kind='校内课'))
            self.assertEqual([sum(c in v[0]['sites'] for v in rows) for c in CAMPUSES],counts)
            self.assertEqual(sum(bool(v[0]['sites']) for v in rows),99 if not module else 5)
        versions,=unique_courses(search('创造学'))
        self.assertEqual([x['m'] for x in versions],['发展指导','哲学、思维与语言'])
        self.assertTrue(all(x['sites']==list(CAMPUSES) for x in versions))
        for item in search('习近平党建思想'):
            self.assertEqual(item['sites'],[])
    def test_campus_totals(self):
        rows=list(search(only262=True))
        self.assertEqual(totals(rows),(99,467))
        self.assertEqual([totals(rows,c) for c in CAMPUSES],[(84,224),(82,195),(33,48)])
        cohort=list(search(year=2023,only262=True))
        self.assertEqual(totals(cohort),(97,463))
        self.assertEqual([totals(cohort,c) for c in CAMPUSES],[(82,222),(80,193),(33,48)])
        self.assertEqual(totals(search(year=2024,campus='麦庐园校区')),(82,195))
        self.assertEqual(totals(search(year=2023,campus='麦庐',day='周三')),(11,16))
    def test_campus_scope(self):
        self.assertEqual(totals(search('创造学',only262=True)),(1,39))
        self.assertEqual(totals(search('创造学',campus='枫林园',day='星期二')),(1,3))
        r,=search('创造学',year=2023,campus='麦庐',day='周三')
        self.assertEqual([s['no'] for s in r['sections']],['019','020','029'])
        self.assertEqual(r['sections'][0]['times'],['1-12周 周三 第1-2节'])
        self.assertEqual(r['sections'][0]['lines'],[1135])
        self.assertEqual(list(search('创造学',campus='蛟桥',day='三')),[])
        self.assertFalse(list(search(campus='未收录校区')))
        self.assertFalse(list(search(year=2020,campus='麦庐')))
    def test_campus_restricted_and_online(self):
        for t in ['尔雅','智慧树','校级慕课']:
            self.assertFalse(list(search(campus='蛟桥',kind=t)))
            self.assertTrue(list(search(kind=t,only262=True)))
        item,=search('习近平党建思想',year=2023,only262=True)
        self.assertTrue(item['restricted'])
        self.assertFalse(list(search('习近平党建思想',campus='麦庐')))
        item,=search('1005601312',year=2023,campus='枫林')
        self.assertTrue(item['punctuation'])
        self.assertEqual(item['sections'][0]['lines'],[4745])
    def test_campus_privacy_and_repeats(self):
        first=[3,'[1111111111]测试','1','001','老师甲','1-8周 二[3-4]不公开教室','蛟桥园校区','任选课/公共课','不公开名单']
        second=first[:]
        second[0],second[5]=4,'9-12周 三[3-4]'
        missing=first[:]
        missing[0],missing[3],missing[6]=5,'002',''
        bare=first[:]
        bare[0],bare[3],bare[5]=6,'003','1-8周 []'
        x={'id':'test','sections':offerings([first,first,second,missing,bare])}
        self.assertEqual(totals([x,x]),(1,2))
        self.assertEqual(totals([x],day='二'),(1,1))
        self.assertEqual(totals([x],day='三'),(1,1))
        self.assertEqual(matching_sections(x)[0]['lines'],[3,4])
        self.assertNotIn('不公开',str(x))
        self.assertNotIn('老师甲',str(x))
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

"""Offline forward examples. Only fictional students and temporary course files."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
from plan import build
from ingest import cohort_title,term
from timing import decode,times
from offers import combination_choices

class Cases(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base=Path(folder.name)
        self.cfg=dict(year=2024,major='示例专业',term='262',targets={'专业选修':4,'发展指导':2,'必修课':2},
                      selection='s.tsv',plan='p.tsv',grades='g.tsv',schedule='t.tsv',campus='虚构校区',library='示例2024级.tsv')
        self.write('示例2024级','模块\t课程代码\t课程名称\t学院\t学分\n发展指导\tNEW\t示例新课\t示例\t2')
        self.write('s','学期\t课程\t学分\t状态\t班号\t上课时间\n251\t[A]甲\t2\t选中\t01\t\n262\t[B]乙\t2\t选中\t01\t1-16周(单) 一[1-2]')
        self.write('g','学期\t课程\t学分\t获得学分\n251\t[A]甲\t2\t2')
        self.write('p','课程代码\t课程名称\t学分\t模块\nA\t甲\t2\t专业选修\nB\t乙\t2\t专业选修\nC\t丙\t2\t发展指导\nD\t丁\t2\t必修课')
        self.write('t','课程\t学分\t上课班号\t任课教师\t上课时间地点\t校区\t课程类别一\n[C]丙\t2\t01\t教师\t1-16周(单) 一[2-3]\t虚构校区\t选修\n[C]丙\t2\t02\t教师\t1-16周(双) 一[1-2]\t虚构校区\t选修')
    def write(self,name,body,more=False):
        p=self.base/(name+'.tsv')
        with p.open('a' if more else 'w',encoding='utf8') as f:f.write(body+'\n')
    def audit(self,**opts):return build(dict(self.cfg,**opts),self.base)
    def test_overlap_withdraw_and_return(self):
        self.write('s','262\t[B]乙\t2\t正选\t01\t1-16周(单) 一[1-2]\n262\t[B]乙\t2\t已退选\t01\t',True)
        d=self.audit()
        self.assertEqual((d['enrollment']['codes'],d['current'],d['summary'][0]['planGap']),(1,[],2))
        self.assertEqual(d['operations']['已撤销'],1)
        self.write('s','262\t[B]乙\t2\t已选\t03\t1-8周 一[1-2]',True)
        self.assertEqual([r['section'] for r in self.audit()['current']],['03'])
    def test_different_sections(self):
        self.write('s','262\t[B]乙\t2\t选中\t02\t2-10周 二[1-2]\n262\t[B]乙\t2\t退选\t01\t',True)
        self.assertEqual([x['section'] for x in self.audit()['current']],['02'])
    def test_same_code_different_term(self):
        self.write('s','262\t[A]甲\t2\t退选\t01\t\n262\t[B]乙\t2\t未选中\t05\t',True)
        d=self.audit()
        self.assertEqual((d['enrollment']['codes'],d['total']),(2,2))
    def test_empty_status_and_waitlist(self):
        self.write('s','262\t[NEW]示例新课\t2\t候补\t01\t\n262\t[Q]没状态\t2\t\t02\t',True)
        d=self.audit()
        self.assertEqual((d['enrollment']['codes'],d['operations']['状态待核']),(2,2))
    def test_incomplete_row(self):
        self.write('s','262\t没代码\t2\t选中\t01\t\n262\t[K]待完善\t--\t正选\t02\t',True)
        d=self.audit()
        self.assertEqual((len(d['rejected']),d['enrollment']['codes'],d['unmarked']['unresolved']),(2,2,True))
    def test_periods(self):
        self.assertEqual(term('2025—2026 学年 第二学期'),'252')
        self.assertEqual(term('2025-2026学年第二阶段'),'25S')
        self.assertEqual(term('262.0'),'262')
        self.assertEqual(term('25s'),'25S')
    def test_even_and_odd(self):
        a,b=times('1-16周（单） 周日【1-2】'),times('1-16周(双) 天[1-2]')
        self.assertFalse(a&b)
        self.assertEqual(a|b,times('1-16周 日[1-2]'))
        self.assertFalse(decode('1-8周 []')[1])
        self.assertFalse(decode('8-1周 二[2-3]')[1])
        self.assertFalse(decode('1-8周 二[1-2]，9-12周 []')[1])
    def test_unparsed_partial_overlap(self):
        self.write('t','[C]丙\t2\t03\t教师\t1-2周 一[1-2]，3-8周 []\t虚构校区\t选修',True)
        d=self.audit()
        self.assertEqual([r['section'] for r in d['candidates']],['02'])
        self.assertEqual({r[3] for r in d['conflicts']},{'01','03'})
    def test_course_categories_and_campus(self):
        self.write('t','[C]丙\t2\t03\t教师\t1-16周 二[1-2]\t虚构校区\t必修课\n[C]丙\t2\t04\t教师\t1-16周 二[1-2]\t其他校区\t选修\n[D]丁\t2\t05\t教师\t1-16周 二[1-2]\t虚构校区\t选修',True)
        self.assertEqual([r['section'] for r in self.audit()['candidates']],['02'])
        self.assertEqual(self.audit(schedule_term='261')['candidates'],[])
    def test_pairs_and_recognition(self):
        (self.base/'pairs.json').write_text(json.dumps([['A','C'],['A','C'],['C','A']]),encoding='utf8')
        self.assertEqual(self.audit(pair_file='pairs.json')['candidates'],[])
        self.write('s','262\t[C]丙\t2\t正选\t01\t2-10周 二[1-2]',True)
        d=self.audit(pair_file='pairs.json')
        self.assertEqual(len([x for x in d['issues'] if x[1]=='对应课查重']),1)
        self.assertEqual(d['summary'][0]['now'],0)
        self.assertEqual(d['total'],2)
        self.assertEqual({r['id'] for r in d['rows'] if r.get('linkHold')},{'A','C'})
    def test_failed_and_retake(self):
        self.write('g','251\t[B]乙\t2\t0',True)
        d=self.audit()
        self.assertEqual((d['summary'][0]['now'],d['summary'][0]['future']),(2,2))
        self.write('g','262\t[B]乙\t2\t2',True)
        d=self.audit()
        self.assertEqual((d['summary'][0]['now'],d['summary'][0]['future']),(4,0))
    def test_no_transcript(self):
        d=self.audit(grades=[])
        self.assertFalse(d['gradeSeen'])
        self.assertEqual(d['total'],0)
        self.assertEqual(d['summary'][0]['planGap'],0)
    def test_failed_is_known_zero(self):
        self.write('g','学期\t课程\t学分\t获得学分\n251\t[A]甲\t2\t0')
        d=self.audit()
        self.assertTrue(d['gradeSeen'])
        self.assertEqual(d['summary'][0]['planGap'],2)
        self.assertEqual(d['valid'],0)
    def test_only_grades(self):
        d=self.audit(selection=[])
        self.assertEqual((d['total'],d['enrollment']['codes'],d['candidates']),(2,0,[]))
    def test_grade_only_and_partial(self):
        self.write('g','251\t[D]丁\t2\t2',True)
        d=self.audit(recognized={'A':['专业选修','学院批准部分计入',1.5]})
        self.assertEqual([r['codes'] for r in d['ledger']],[1,1,1])
        self.assertEqual((d['total'],d['summary'][0]['now'],d['summary'][0]['planGap']),(4,1.5,.5))
        self.assertEqual(d['summary'][2]['planGap'],0)
    def test_disputed_face_value(self):
        self.write('g','学期\t课程\t学分\t获得学分\n251\t[A]甲\t3\t3')
        d=self.audit()
        self.assertEqual((d['enrollment']['credits'],d['total'],d['unmarked']['earned']),(4,3,3))
    def test_same_name_other_code(self):
        self.write('s','262\t[A2]甲\t2\t选中\t03\t2-6周 一[1-2]',True)
        d=self.audit()
        self.assertEqual(d['unmarked']['num'],2)
        self.assertEqual(d['summary'][0]['now'],0)
    def test_year_specific_mapping(self):
        self.write('s','262\t[NEW]示例新课\t2\t选中\t03\t2-6周 一[1-2]',True)
        self.assertEqual(self.audit()['summary'][1]['enrolled'],2)
        self.assertEqual(self.audit(year=2023)['unmarked']['num'],1)
        self.assertFalse(cohort_title('历史库（适用 2024—2025 级）',2023))
        self.assertTrue(cohort_title('适用各年级',2029))
    def test_semester_specific(self):
        self.write('示例原表2024级','模块\t课程代码\t课程名称\t学院\t学分\n专业选修\tNEW\t示例新课\t示例\t2')
        self.write('s','251\t[NEW]示例新课\t2\t选中\t03\t2-6周 一[1-2]',True)
        self.assertEqual(self.audit(term_libraries={'251':'示例原表2024级.tsv'})['summary'][0]['enrolled'],6)
        self.write('s','262\t[NEW]示例新课\t2\t选中\t03\t2-6周 一[1-2]',True)
        self.assertEqual(self.audit(term_libraries={'251':'示例原表2024级.tsv'})['unmarked']['num'],1)
    def test_blank_semester(self):
        self.write('s','\t[NEW]示例新课\t2\t选中\t03\t2-6周 一[1-2]',True)
        d=self.audit()
        self.assertEqual(d['summary'][1]['future'],0)
        self.assertEqual(len(d['current']),1)
    def test_external_cap(self):
        self.write('s','262\t[1600000001]示例网课一\t2\t选中\t01\t\n251\t[1600000002]示例网课二\t1\t选中\t01\t',True)
        proof={'1600000001':['专业选修','演示',2],'1600000002':['发展指导','演示',1]}
        d=self.audit(mapping=proof,external_cap=2)
        self.assertEqual(d['externalUsed'],0)
        self.assertEqual(sum(x['possible'] for x in d['summary']),3)
        with self.assertRaises(ValueError):self.audit(recognized=proof,external_cap=2)
        d=self.audit(recognized={**proof,'1600000001':['专业选修','部分认定',1]},external_cap=2)
        self.assertEqual(d['externalUsed'],2)
    def test_completeness(self):
        for cfg in (dict(requirement_total=99),dict(selection_count=99),dict(grade_count=99),dict(grade_total=99),dict(year_of_plan=2022)):
            with self.assertRaises(ValueError):self.audit(**cfg)
    def test_partial_text_input(self):
        self.write('s','学年学期：2024-2025学年第一学期\n课程\t学分\t课程类别\t任课教师\t上课班级\t上课班级名称\t选课方式\t外年级/专业\n选课\t选课\n状态\t人数\t上课时间/上课地点\n[A]甲\t2\t通识\t甲\t01\t类别\t本人选\t否\t选中\t12\t2-6周 一[1-2]\n[B]乙\t2\t通识\t乙\t02\t类别\t本人选\t否\t候补\t12\t2-6周 一[1-2]')
        d=self.audit()
        self.assertEqual(d['enrollment']['codes'],1)
        self.assertEqual(d['rows'][0]['history'],'241')
    def test_ten_actual_cohort_changes(self):
        from plan import REF,catalog,norm
        lib=(REF/'course-library.json')
        a,b=[catalog(lib,y) for y in (2023,2024)]
        changed={k for k in a.keys()&b.keys() if norm(a[k][0][0])!=norm(b[k][0][0])}
        self.assertEqual(changed,{'1001000061','1004505561','1004507091','1004706241','1004908901','1004908911','1004908921','1004908931','1004910032','1005302471'})
        requirements={norm(db[k][0][0]):2 for k in changed for db in (a,b)}
        for year,db in ((2023,a),(2024,b)):
            data=['学期\t课程\t学分\t状态']
            for k in sorted(changed):
                _,name,c,_=db[k][0]
                data.append(f'262\t[{k}]{name}\t{c}\t选中')
            self.write('s','\n'.join(data))
            report=self.audit(library=str(lib),plan=[],grades=[],year=year,targets=requirements)
            self.assertEqual({r['id']:r['module'] for r in report['rows']},{k:norm(db[k][0][0]) for k in changed})
        old=self.audit(library=str(lib),plan=[],grades=[],year=2023,targets=requirements)
        self.assertEqual([x['id'] for x in old['rows'] if x['module']=='未标记'],['1004706241'])
    def test_unused_official(self):
        self.assertEqual(self.audit(official=[['总分',100,0,'旧时间']])['summary'],self.audit()['summary'])

if __name__=='__main__':unittest.main()

"""Fictional data only. Exercise the shared cap and past-report boundaries."""
from unittest.mock import patch
import unittest,json
from test_cases import Cases
from ingest import term

class Review(unittest.TestCase):
    setUp=Cases.setUp
    write=Cases.write
    audit=Cases.audit
    def test_elective_screenshot_with_compulsory_courses(self):
        self.write('s','学期\t课程\t学分\t选课状态\t课程类别\n251\t[A]甲\t2\t正选\t公共课/必修课\n262\t[A]甲\t2\t正选\t公共课/必修课')
        d=self.run_mode(plan=[],targets={'专业选修':4},requirement_total=4)
        self.assertEqual(d['unmarked']['num'],0)
        x=d['summary'][-1]
        self.assertTrue(x['required'] and x['noTarget'])
        self.assertEqual((x['now'],x['studied'],x['newNext'],x['num']),(2,2,0,1))
        self.assertEqual((x['target'],x['forecast'],x['gap']),(None,None,None))
        self.assertEqual(sum(r['enrolled'] for r in d['summary']),d['enrollment']['credits'])
    def test_compulsory_ambiguous_stays_unmarked(self):
        self.write('s','学期\t课程\t学分\t选课状态\t课程类别\n251\t[A]甲\t2\t正选\t公共课/必修课\n252\t[A]甲\t2\t正选\t公共课/选修课')
        d=self.run_mode(plan=[],targets={'专业选修':4})
        self.assertEqual(d['unmarked']['num'],1)
        self.assertEqual(len(d['summary']),1)
    def test_required_explicit_target_unchanged(self):
        self.write('s','学期\t课程\t学分\t选课状态\t课程类别\n251\t[A]甲\t2\t正选\t公共课/必修课')
        d=self.run_mode(plan=[],targets={'必修课':6},mapping={'A':['必修课','示例教学计划']})
        self.assertEqual(len(d['summary']),1)
        self.assertEqual((d['summary'][0]['gap'],d['summary'][0]['now']),(4,2))
    def run_mode(self,**kw):
        return self.audit(study_term='261',next_term='262',**kw)
    def previous(self,*,year=2024,size=2,date='2026-01-02',earned=2,units=4):
        return [('学分总览',[[],[],['','',f'{year} 级  示例专业  ·  截至 261 学期  ·  {date}'],[],
                            ['',f'成绩已获 {earned} 分 / 已学 {units} 分'],[]]),
                ('课程明细',[[],[],['','',f'成绩已获 {earned} 分 · {size} 条去重记录'],[],[],
                             ['课程名称','课程代码','已获','已学'],['甲','A',2,2],['丙','C','—',2]])]
    def test_pending_to_earned(self):
        self.write('g','261\t[C]丙\t2\t2',True)
        with patch('review.sheets',return_value=self.previous()):
            d=self.run_mode(baseline_report='old.xlsx')
        self.assertEqual(d['study']['change']['converted'],2)
        self.assertEqual(d['study']['change']['earned'],2)
        self.assertEqual(d['study']['totalsByPeriod']['added'],0)
        self.assertEqual(d['study']['totals']['newNext']['credits'],2)
        self.assertEqual(d['total'],4)
    def test_unchanged_snapshot(self):
        self.write('s','261\t[C]丙\t2\t正选\t01\t',True)
        with patch('review.sheets',return_value=self.previous()):
            d=self.run_mode(baseline_report='old.xlsx')
        self.assertEqual(d['study']['change']['earned'],0)
        self.assertEqual(d['study']['totalsByPeriod']['added'],0)
    def test_missing_previously_studied(self):
        with patch('review.sheets',return_value=self.previous()):
            with self.assertRaisesRegex(ValueError,'缺失'):self.run_mode(baseline_report='old.xlsx')
    def test_incompatible_snapshot(self):
        self.write('s','261\t[C]丙\t2\t正选\t01\t',True)
        for kw in [dict(year=2022),dict(date='2028-03-01'),dict(earned=3),dict(size=3),dict(units=5)]:
            with self.subTest(kw=kw),patch('review.sheets',return_value=self.previous(**kw)):
                with self.assertRaises(ValueError):self.run_mode(baseline_report='old.xlsx',snapshot_date='2026-02-01')
    def test_no_double_baseline(self):
        with self.assertRaisesRegex(ValueError,'对比起点'):self.run_mode(baseline_grades='g.tsv',baseline_report='old.xlsx')
    def test_self_check_ignores_previous(self):
        d=self.run_mode(mode='check',baseline_report='not-found.xlsx')
        self.assertFalse(d['study']['previousReport'])
        self.assertIsNone(d['study']['change'])
    def test_full_width_duplicate(self):
        self.write('s','学年学期：２６１\n课程\t学分\t选课状态\n［ Ｃ ］丙\t2\t正选\n[C]丙\t2\t正选')
        d=self.run_mode(mode='check')
        self.assertEqual(d['enrollment']['records'],1)
        self.assertEqual(d['summary'][1]['studied'],2)
        self.assertEqual(term('2026-2027学年第2学期'),'262')
        self.assertEqual(term('261学期'),'261')
    def test_codes_preserve_leading_zeros(self):
        self.write('s','学期\t课程代码\t课程名称\t学分\t选课状态\n261\t００１２３\t丙\t2\t正选\n261\t00123.00\t丙\t2\t正选')
        d=self.run_mode(mode='check')
        self.assertEqual([r['id'] for r in d['rows'] if r['name']=='丙'],['00123'])
    def test_future_changed_name_credits(self):
        self.write('s','262\t[A]甲新版\t1\t正选\t02\t',True)
        d=self.run_mode()
        r=next(r for r in d['rows'] if r['id']=='A')
        self.assertEqual((r['count'],r['newNext'],r['name'],r['credit']),(2,0,'甲',2))
        self.assertIn('下期同码',r['why'])
    def test_duplicate_missing_progress(self):
        self.write('s','学期\t课程\t学分\t选课状态\t修读状态\n261\t[C]丙\t2\t正选\t未开课\n261\t[C]丙\t2\t正选\t')
        self.assertEqual(self.run_mode(mode='check')['summary'][1]['studied'],0)
    def test_conflicting_next_rows_do_not_erase_grade(self):
        self.write('s','262\t[A]甲\t2\t正选\t02\t\n262\t[A]甲新版\t1\t正选\t02\t',True)
        d=self.run_mode()
        self.assertEqual(d['summary'][0]['now'],2)
        self.assertEqual(next(r for r in d['rows'] if r['id']=='A')['newNext'],0)
    def test_future_same_name_different_code(self):
        self.write('s','262\t[Z]甲\t2\t正选\t03\t',True)
        d=self.run_mode()
        self.assertEqual(d['summary'][0]['now'],2)
        self.assertEqual(next(r for r in d['rows'] if r['id']=='Z')['module'],'未标记')
    def test_future_paired(self):
        (self.base/'pairs.json').write_text(json.dumps([['A','B']]),'utf8')
        d=self.run_mode(pair_file='pairs.json')
        self.assertEqual(d['summary'][0]['now'],2)
        self.assertTrue(next(r for r in d['rows'] if r['id']=='B')['linkHold'])
        self.assertEqual(d['summary'][0]['netNext'],0)
    def online(self,**kw):
        self.write('s','学期\t课程\t学分\t选课状态\n261\t[16001]示例一\t2\t正选\n261\t[16002]示例二\t2\t正选\n262\t[16002]示例二\t2\t正选')
        return self.run_mode(mapping={'16001':['专业选修','示例'],'16002':['发展指导','示例']},**kw)
    def test_shared_once(self):
        d=self.online(external_cap=2)
        v=d['study']['shared']
        self.assertEqual((v['need'],v['ceiling'],v['remaining'],v['credits']),(4,2,2,4))
        self.assertEqual(d['total'],2)
        self.assertTrue(all(m['forecast'] is None for m in d['summary'][:2]))
    def test_used_allowance(self):
        v=self.online(external_cap=2,recognized={'16001':['专业选修','部分认可',1.5]})['study']['shared']
        self.assertEqual((v['used'],v['ceiling'],v['remaining']),(1.5,.5,1.5))
    def test_no_assumed_cap(self):
        self.assertIsNone(self.online()['study']['shared']['remaining'])
        self.assertIsNone(self.online(external_cap=2,grades=[])['study']['shared']['remaining'])
    def test_no_spill(self):
        x=self.online(external_cap=8,targets={'专业选修':2,'发展指导':4,'必修课':2})['study']['shared']
        self.assertEqual((x['need'],x['ceiling'],x['remaining']),(4,2,2))
    def test_ignore_withdrawn_and_failed(self):
        self.write('s','261\t[16003]示例三\t2\t正选\t01\t\n261\t[16003]示例三\t2\t退选\t01\t\n261\t[16004]示例四\t2\t正选\t01\t',True)
        self.write('g','261\t[16004]示例四\t2\t0',True)
        self.assertIsNone(self.run_mode(mapping={'16004':['专业选修','示例']},external_cap=2)['study']['shared'])

if __name__=='__main__':unittest.main(defaultTest='Review')

"""Fictional transcripts for self-check, progress comparison and deduplication."""
import unittest
from test_cases import Cases

class Modes(unittest.TestCase):
    setUp=Cases.setUp
    write=Cases.write
    audit=Cases.audit
    def run_mode(self,mode='auto',**kw):
        return self.audit(mode=mode,study_term='261',next_term='262',**kw)

    def test_scope_filters_before_resolving(self):
        self.write('s','261\t[C]丙\t2\t选中\t01\t\n262\t[A]甲冲突\t1\t选中\t01\t',True)
        d=self.run_mode('check',selection_count=4,schedule='not-present.xls')
        self.assertEqual([r['id'] for r in d['rows']],['A','C'])
        self.assertEqual(d['summary'][0]['now'],2)
        self.assertEqual(d['enrollment']['records'],2)
        self.assertFalse(d['study']['next'] or d['candidates'] or d['screening'])
        self.assertNotIn('下学期',str(d['issues']))
        self.assertNotIn('262',[r['term'] for r in d['history']])
        with self.assertRaises(ValueError):self.run_mode('check',selection_count=2)

    def test_auto(self):
        self.assertEqual(self.run_mode()['mode'],'compare')
        self.assertEqual(self.audit(selection=[],term='',schedule='')['mode'],'check')
        self.assertEqual(self.run_mode(selection=[])['mode'],'check')
        self.assertEqual(self.run_mode('compare',selection=[])['mode'],'compare')
        with self.assertRaises(ValueError):self.run_mode('guess')

    def test_transcript_only(self):
        d=self.audit(selection=[],term='',schedule='')
        self.assertEqual(d['total'],2)
        self.assertEqual(d['summary'][0]['state'],'有差额')
        self.assertNotIn('本学期待确认',str(d['issues']))
        self.assertFalse(d['study']['available'])

    def test_current_only(self):
        self.write('s','261\t[C]丙\t2\t正选\t01\t',True)
        d=self.run_mode('check',grades=[])
        self.assertEqual(d['summary'][1]['state'],'待出分')
        self.assertFalse(d['gradeSeen'])
        self.assertNotIn('已达标',[m['state'] for m in d['summary']])
        self.assertEqual(d['study']['totals']['studied']['credits'],2)

    def test_same_code_paste_grade_and_multiple_terms(self):
        self.write('s',('261\t[A]甲\t2\t正选\t01\t\n'*2)+'262\t[A]甲\t2\t正选\t02\t',True)
        self.write('g','261\t[A]甲\t2\t2\n251\t[A]甲\t2\t2',True)
        d=self.run_mode()
        self.assertEqual(len(d['rows']),2)
        self.assertEqual(d['total'],2)
        x=d['summary'][0]
        self.assertEqual((x['before'],x['added'],x['studied'],x['newNext'],x['forecast']),(2,0,2,2,0))
        a=next(r for r in d['rows'] if r['id']=='A')
        self.assertEqual((a['newNext'],a['displayTerm']),(0,'251'))

    def test_failed_retake(self):
        self.write('g','251\t[B]乙\t2\t0',True)
        self.write('s','261\t[B]乙\t2\t正选\t02\t',True)
        x=self.run_mode()['summary'][0]
        self.assertEqual((x['now'],x['before'],x['added'],x['newNext']),(2,2,2,0))
        self.assertEqual(x['state'],'待出分')

    def test_failed_and_passed(self):
        self.write('g','251\t[B]乙\t2\t0\n261\t[B]乙\t2\t2',True)
        x=self.run_mode()['summary'][0]
        self.assertEqual((x['before'],x['added'],x['now'],x['newNext']),(2,2,4,0))
        self.assertEqual(x['state'],'已达标')

    def test_partial_credit(self):
        self.write('s','261\t[C]丙\t2\t正选\t01\t',True)
        x=self.run_mode(recognized={'B':['专业选修','示例认定',1]})['summary'][0]
        self.assertEqual((x['newNext'],x['netNext'],x['forecast']),(2,1,1))
        self.assertEqual(x['state'],'需补选')

    def test_old_transcript(self):
        self.write('old','学期\t课程\t学分\t获得学分\n251\t[A]甲\t2\t2\n251\t[A]甲\t2\t2')
        self.write('g','252\t[B]乙\t2\t2',True)
        d=self.audit(baseline_grades='old.tsv',selection=[],term='')
        x=d['summary'][0]
        self.assertTrue(d['study']['baseline'])
        self.assertEqual((x['before'],x['added'],x['studied'],d['total']),(2,2,4,4))
        self.assertFalse(d['study']['available'])
        d=self.run_mode('check',baseline_grades='missing.tsv')
        self.assertFalse(d['study']['baseline'])

    def test_reject_inconsistent_previous(self):
        for item in ('[B]乙','[A]新名'):
            self.write('old','学期\t课程\t学分\t获得学分\n251\t'+item+'\t2\t2')
            with self.assertRaisesRegex(ValueError,'新旧成绩不一致'):self.run_mode(baseline_grades='old.tsv')

    def test_current_grade_without_old_transcript(self):
        self.write('g','261\t[B]乙\t2\t2',True)
        d=self.run_mode('compare',selection=[])
        self.assertEqual(d['study']['totalsByPeriod']['added'],2)
        self.assertEqual(d['summary'][0]['before'],2)

    def test_missing_dates(self):
        self.write('g','学期\t课程\t学分\t获得学分\n\t[A]甲\t2\t2')
        d=self.run_mode()
        self.assertEqual(d['study']['totalsByPeriod']['undated'],2)
        self.assertEqual((d['summary'][0]['before'],d['summary'][0]['added']),(0,0))

    def test_same_name_different_codes(self):
        self.write('s','261\t[Z]甲\t2\t正选\t01\t',True)
        d=self.run_mode('check')
        self.assertEqual(d['unmarked']['num'],2)
        self.assertEqual(d['summary'][0]['now'],0)

    def test_modes_agree_on_earned(self):
        self.write('s','261\t[C]丙\t2\t正选\t01\t',True)
        a,b=[self.run_mode(m) for m in ('check','compare')]
        for left,right in zip(a['summary'],b['summary']):
            for k in ('now','studied','gap','before','added'):self.assertEqual(left[k],right[k])
        self.assertEqual(a['total'],b['total'])

    def test_invalid_terms(self):
        with self.assertRaises(ValueError):self.audit(study_term='261',next_term='261')
        self.write('g','262\t[A]甲\t2\t2',True)
        with self.assertRaises(ValueError):self.run_mode('check')

if __name__=='__main__':unittest.main(defaultTest='Modes')

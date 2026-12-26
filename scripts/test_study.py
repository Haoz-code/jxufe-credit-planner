"""Exercises only fictional, per-test temporary files."""
from test_cases import Cases
import unittest
class Study(unittest.TestCase):
    setUp = Cases.setUp
    write = Cases.write
    audit = Cases.audit
    def run_split(self,**kw):
        return self.audit(study_term='261',next_term='262',**kw)
    def test_paste_multiple_terms(self):
        self.write('s','学年学期：2026-2027学年第一学期\n课程\t学分\t选课状态\t上课班级\n[C]丙\t2\t选中\t01\n[C]丙\t2\t选中\t01\n学年学期：2026-2027学年第二学期\n课程\t学分\t选课状态\t上课班级\n[B]乙\t2\t选中\t01\n[D]丁\t2\t候补\t02')
        d=self.run_split()
        self.assertEqual(d['study']['totals']['studied'],dict(codes=2,credits=4))
        self.assertEqual(d['study']['totals']['selectedNext'],dict(codes=1,credits=2))
        self.assertEqual(d['total'],2)
        self.assertEqual(d['summary'][0]['studyGap'],2)
        self.assertEqual(d['summary'][0]['projectedGap'],0)
    def test_repeat_no_extra(self):
        self.write('s','262\t[A]甲\t2\t选中\t03\t\n261\t[B]乙\t2\t选中\t01\t',True)
        m=self.run_split()['summary'][0]
        self.assertEqual([m[k] for k in ('studied','selectedNext','newNext','now')],[4,4,0,2])
    def test_retake_after_failure(self):
        self.write('g','261\t[B]乙\t2\t0',True)
        self.write('s','261\t[B]乙\t2\t选中\t01\t',True)
        m=self.run_split()['summary'][0]
        self.assertEqual((m['studied'],m['newNext'],m['studyGap'],m['projectedGap']),(2,2,2,0))
    def test_explicit_not_started(self):
        self.write('s','学期\t课程\t学分\t选课状态\t修读状态\n261\t[C]丙\t2\t选中\t未开课\n261\t[D]丁\t2\t选中\t已结课\n262\t[B]乙\t2\t选中\t在学')
        d=self.run_split()
        self.assertEqual([r['studied'] for r in d['summary']],[2,0,2])
        self.assertEqual(d['study']['totals']['selectedNext']['credits'],2)
    def test_withdrawn(self):
        self.write('s','261\t[C]丙\t2\t选中\t01\t\n261\t[C]丙\t2\t退选\t01\t\n262\t[B]乙\t2\t退选\t01\t',True)
        d=self.run_split(next_empty=True,study_empty=True)
        self.assertEqual(d['study']['totals']['studied']['credits'],2)
        self.assertEqual(d['study']['totals']['selectedNext']['credits'],0)
        self.assertTrue(d['study']['available'])
    def test_missing(self):
        d=self.audit()
        self.assertFalse(d['study']['term'])
        self.assertFalse(d['study']['available'])
        self.assertFalse(self.run_split()['study']['seen'])
        with self.assertRaises(ValueError):self.audit(study_term='261',next_term='252')
        with self.assertRaises(ValueError):self.run_split(snapshot_date='2024-02-31')
    def test_unscored_past(self):
        self.write('s','251\t[C]丙\t2\t正选\t01\t',True)
        m=self.run_split()['summary'][1]
        self.assertEqual((m['studied'],m['selectedNext'],m['usable']),(0,0,0))
    def test_in_progress_without_grades(self):
        self.write('s','261\t[C]丙\t2\t选中\t01\t',True)
        d=self.run_split(grades=[])
        self.assertEqual(d['study']['totals']['studied']['credits'],2)
        self.assertEqual(d['total'],0)
        self.assertFalse(d['gradeSeen'])
    def test_second_phase(self):
        self.write('s','25S\t[C]丙\t2\t选中\t01\t\n261\t[B]乙\t2\t选中\t01\t',True)
        d=self.audit(study_term='25S',next_term='261',term='261')
        self.assertEqual(d['study']['totals']['studied']['credits'],4)
        self.assertEqual(d['study']['totals']['selectedNext']['credits'],2)
if __name__=='__main__':unittest.main(defaultTest='Study')

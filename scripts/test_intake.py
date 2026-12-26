"""Fictional regression tests for corrections, repeated courses and the study cutoff."""
import unittest
from unittest.mock import patch
import test_cases
from ingest import records,sheets,cohort_title
from excel_export import portable,verify
from review import prior_workbook
from plan import write_reports


class Regression(unittest.TestCase):
    setUp = test_cases.Cases.setUp
    write = test_cases.Cases.write
    audit = test_cases.Cases.audit

    def run_mode(self, mode='check', **opts):
        return self.audit(mode=mode, study_term='261', next_term='262', **opts)

    def test_ambiguous_withdrawal_preserves_earlier_earned_credit(self):
        self.write('s', '261\t[A]甲\t2\t正选\t01\t\n261\t[A]甲\t2\t正选\t02\t\n261\t[A]甲\t2\t退选\t\t', True)
        d = self.run_mode()
        self.assertEqual((d['total'], d['summary'][0]['now'], d['unmarked']['num']), (2, 2, 0))
        self.assertTrue(any('退选' in issue[1] for issue in d['issues']))

    def test_later_failure_supersedes_earlier_ungraded_completion(self):
        self.write('s', '学期\t课程\t学分\t状态\t修读状态\n251\t[C]丙\t2\t正选\t已结课')
        self.write('g', '261\t[C]丙\t2\t0', True)
        m = self.run_mode()['summary'][1]
        self.assertEqual((m['studied'], m['inStudy'], m['leftStudy']), (0, 0, 2))
        self.assertNotEqual(m['state'], '待出分')

    def test_future_grade_rejected_including_zero_and_blank(self):
        for earned in ('0', ''):
            self.write('g', '学期\t课程\t学分\t获得学分\n251\t[A]甲\t2\t2\n262\t[B]乙\t2\t' + earned)
            for mode in ('check', 'compare'):
                with self.subTest(earned=earned, mode=mode), self.assertRaises(ValueError):
                    self.run_mode(mode)

    def test_correction_cannot_reclassify_earlier_term(self):
        self.write('s', '262\t[A]甲\t2\t选中\t03\t', True)
        with self.assertRaises(ValueError):
            self.run_mode('compare', plan=[], corrections={'A': ['专业选修', '仅适用于下期', 2, '甲', '262']})

    def test_correction_cannot_override_conflicting_plan_credit(self):
        self.write('p', '课程代码\t课程名称\t学分\t模块\nA\t甲\t3\t专业选修')
        with self.assertRaises(ValueError):
            self.run_mode(corrections={'A': ['专业选修', '学生口述', 2, '甲', '251']})

    def test_changed_future_repeat_is_not_allocated_after_unstarted_course(self):
        self.write('s', '学期\t课程\t学分\t状态\t修读状态\n261\t[C]丙\t2\t正选\t未开课\n262\t[C]新版丙\t3\t正选\t')
        d = self.run_mode('compare')
        m = d['summary'][1]
        self.assertEqual(d['study']['totals']['selectedNext']['credits'], 3)
        self.assertEqual((m['studied'], m['netNext'], m['leftNext']), (0, 0, 2))
        self.assertNotEqual(m['state'], '下期已选够')


class Transfer(unittest.TestCase):
    setUp=test_cases.Cases.setUp
    write=test_cases.Cases.write
    audit=test_cases.Cases.audit

    def test_real_heading_and_repeated_headers(self):
        header='课程代码\t课程名称\t学分\t获得学分'
        self.write('g',f'2025–2026学年第一学期\n{header}\n261\t同名数字课号\t2\t2\n{header}\nA\t甲\t2\t2\n学期 261\n{header}\nB\t乙\t2\t2')
        d=self.audit(mode='compare',study_term='261',selection=[],term='')
        self.assertEqual([(r['term'],r['id']) for r in d['history']],[('251','261'),('251','A'),('261','B')])
        s=d['study']['totalsByPeriod']
        self.assertEqual((s['before'],s['added'],s['undated']),(4,2,0))

    def test_semester_title_with_totals(self):
        title='课程\t学分\t选课状态'
        for tail in ('选课学分合计：5','选课门数合计：2','学号\t待删除'):
            self.write('s',f'学年学期：2025-2026学年第一学期\n{title}\n[A]甲\t2\t正选\n学年学期：2026-2027学年第一学期\t{tail}\n{title}\n[B]乙\t2\t正选')
            self.assertEqual([r['term'] for r in records(self.base/'s.tsv','selection')],['251','261'])

    def test_unknown_semester_in_previous_report(self):
        self.write('g','学期\t课程\t学分\t获得学分\n第一学期\t[A]甲\t2\t2')
        opts=dict(mode='compare',study_term='261',selection=[],term='')
        data=self.audit(**opts)
        portable(data,self.base/'previous.xlsx')
        self.assertEqual(self.audit(**opts,baseline_report='previous.xlsx')['study']['change']['earned'],0)

    def test_term_variants(self):
        for termname in ('261','学期 261','学期：２６１','学年学期：261','学年学期\t261','学年学期：\t2026-2027学年第一学期','2026-2027学年第一学期','学年学期：2026-2027学年第一学期\t学号：教学示例\t姓名：虚构'):
            with self.subTest(termname=termname):
                self.write('s',termname+'\n课程\t学分\t选课状态\n[A]甲\t2\t正选')
                self.assertEqual(next(records(self.base/'s.tsv','selection'))['term'],'261')

    def test_pending_and_empty_credit(self):
        for header in ('获得学分','实得学分','已获学分','取得学分'):
            with self.subTest(header=header):
                self.write('g',f'学期\t课程\t学分\t{header}\t是否通过\n251\t[A]甲\t2\t待出分\t通过\n261\t[B]乙\t2\t\t是')
                d=self.audit(mode='check',study_term='261',selection=[])
                self.assertEqual([v['got'] for v in d['rows']],[None,None])
                self.assertFalse(d['gradeSeen'])
                self.assertEqual(d['total'],0)
                self.assertIn('成绩字段不全',str(d['issues']))
        self.write('g','学期\t课程\t学分\t是否通过\n251\t[A]甲\t2\t通过\n261\t[B]乙\t2\t否')
        self.assertEqual([v['got'] for v in records(self.base/'g.tsv','grades')],[2,0])

    def test_cancel_sparse_row(self):
        self.write('s','学期\t课程代码\t课程名称\t学分\t选课状态\t班号\n261\tA\t甲\t2\t正选\t01\n261\tB\t乙\t2\t正选\t02\n261\tB\t\t\t退 选\t02')
        d=self.audit(mode='check',study_term='261')
        self.assertFalse(d['rejected'])
        self.assertEqual(d['operations']['已撤销'],1)
        self.assertEqual(d['operations']['退选记录'],1)
        self.assertEqual([r['id'] for r in d['rows']],['A'])
        self.assertEqual(d['enrollment']['credits'],2)
        self.write('withdraw','学期\t课程代码\t选课状态\t班号\n261\tA\t已退选\t01')
        d=self.audit(mode='check',study_term='261',selection=['s.tsv','withdraw.tsv'])
        self.assertEqual(d['operations']['已撤销'],2)
        self.assertEqual(d['enrollment']['credits'],0)
        self.assertEqual(d['total'],2)
        self.write('withdraw','学期\t课程代码\t课程\t选课状态\t班号\n261\tA\t[B]乙\t退选\t01')
        d=self.audit(mode='check',study_term='261',selection=['s.tsv','withdraw.tsv'])
        self.assertEqual(len(d['rejected']),1)
        self.assertEqual(d['operations']['已撤销'],1)

    def test_present_empty_study_and_absent(self):
        for title in ('修读状态','学习状态','上课状态',''):
            with self.subTest(header=title):
                self.write('s',f'学期\t课程\t学分\t选课状态\t{title}\n261\t[C]丙\t2\t正选\t')
                d=self.audit(mode='check',study_term='261')
                r=next(r for r in d['rows'] if r['id']=='C')
                self.assertEqual(r['studied'],0 if title else 2)
                self.assertEqual(d['history'][0]['study'],'待确认' if title else '')
                self.assertEqual(d['enrollment']['credits'],2)

    def test_undated_report_roundtrip(self):
        self.write('g','学期\t课程\t学分\t获得学分\n\t[A]甲\t2\t2\n261\t[B]乙\t2\t2')
        opts=dict(mode='compare',study_term='261',selection=[],term='')
        d=self.audit(**opts)
        path=self.base/'old.xlsx'
        portable(d,path)
        verify(d,path)
        self.assertEqual(d['study']['totalsByPeriod']['undated'],2)
        after=self.audit(**opts,baseline_report='old.xlsx')
        self.assertEqual(after['study']['totalsByPeriod']['before'],4)
        self.assertEqual(after['study']['change']['earned'],0)
        self.assertEqual(after['study']['totalsByPeriod']['added'],0)
        for field,value in [('学期','251'), ('已获','1'), ('课程名称','课程冲突'), ('页首已学','已学 1 分'),('页首成绩','成绩已获 1 分 · 2 条去重记录'),('页首成绩','成绩待查 · 2 条去重记录')]:
            with self.subTest(field=field,value=value):
                tabs=dict(sheets(path))
                detail=tabs['课程明细']
                row=next(r for r in detail[6:] if r[9]=='A')
                if field=='页首已学':tabs['学分总览'][4][1]=value
                elif field=='页首成绩':detail[2][2]=value
                else:row[detail[5].index(field)]=value
                with patch('review.sheets',return_value=tabs.items()),self.assertRaises(ValueError):
                    prior_workbook(path,self.cfg,d['rows'])


class BeforeSharing(unittest.TestCase):
    setUp = test_cases.Cases.setUp
    write = test_cases.Cases.write
    audit = test_cases.Cases.audit

    def test_enumerated_cohorts_ignore_revision_year(self):
        title='2026年修订，适用2021、2022、2023级'
        self.assertEqual([y for y in range(2020,2027) if cohort_title(title,y)],[2021,2022,2023])

    def test_total_in_pasted_table(self):
        self.write('r','序号\t项目\t学分\n1\t专业选修\t4\n2\t合计\t6')
        with self.assertRaisesRegex(ValueError,'合计'):
            self.audit(requirements='r.tsv',targets={})
        self.write('r','项目\t学分\n专业选修\t4\n发展指导\t2\n合计\t6')
        d=self.audit(requirements='r.tsv',targets={})
        self.assertEqual([m['target'] for m in d['summary']],[4,2])

    def test_explicitly_empty_course_schedule(self):
        cfg=dict(study_term='261',next_term='262',selection=[],mode='compare')
        self.assertEqual(self.audit(**cfg)['candidates'],[])
        d=self.audit(**cfg,current_empty=True,next_empty=True,study_empty=True)
        self.assertEqual([r['section'] for r in d['candidates']],['01','02'])

    def test_stats_no_targets(self):
        self.write('g','学期\t课程\t学分\t获得学分\n251\t[A]甲\t2\t2\n251\t[A]甲\t2\t2\n261\t[Q]无课程库对应\t3\t3')
        for plan in ([],['p.tsv']):
            d=self.audit(grades='g.tsv',plan=plan,targets={},selection=[],term='',study_term='261')
            self.assertTrue(d['statsOnly'])
            self.assertFalse(d['candidates'] or d['options'])
            self.assertEqual(d['total'],5)
            self.assertEqual(len(d['rows']),2)
            self.assertEqual(len(d['summary']),len(plan))
            if plan:
                m=d['summary'][0]
                self.assertEqual([m['state'],m['target'],m['gap'],m['forecast']],['仅统计',None,None,None])
            file=self.base/('summary'+str(len(plan))+'.xlsx')
            portable(d,file)
            verify(d,file)
            front,detail=dict(sheets(file)).values()
            self.assertIn('未提供毕业学分要求',str(front))
            self.assertNotIn('已达标',str(front))
            self.assertTrue(all(r[8]=='—' for r in detail[6:]))

    def test_stats_no_targets_compare(self):
        d=self.audit(targets={},study_term='261',next_term='262',mode='compare')
        self.assertEqual(d['summary'][0]['state'],'仅统计')
        self.assertEqual(d['summary'][0]['newNext'],2)
        file=self.base/'compare.xlsx'
        portable(d,file)
        verify(d,file)
        self.assertEqual(dict(sheets(file))['学分总览'][6][7],'—')

    def test_no_cross_student_outputs(self):
        out=self.base/'reports'
        d=self.audit()
        write_reports(d,out,html=True)
        before={p.name:p.read_bytes() for p in out.iterdir()}
        for opts in ({},{'excel':True},{'html':True}):
            with self.assertRaises(ValueError):write_reports(dict(d,major='不同专业'),out,**opts)
            self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},before)

    def test_grade_order_stable(self):
        records=['251\t[A]甲\t2\t2','252\t[A]甲\t2\t1']
        for group in (records,records[::-1]):
            self.write('g','学期\t课程\t学分\t获得学分\n'+'\n'.join(group))
            with self.assertRaisesRegex(ValueError,'不同的已获学分'):self.audit()

    def test_no_grade_term_does_not_make_failed_retake_current(self):
        self.write('s','学期\t课程\t学分\t状态\n261\t[A]甲\t2\t正选')
        for t in ('','待核','—','未知'):
            self.write('g',f'学期\t课程\t学分\t获得学分\n{t}\t[A]甲\t2\t0')
            self.assertEqual(self.audit(study_term='261',mode='check')['rows'][0]['studied'],0)

    def test_earliest_past_completion_kept(self):
        self.write('s','学期\t课程\t学分\t状态\t修读状态\n251\t[B]乙\t2\t正选\t已结课\n262\t[B]乙\t2\t正选\t未开课')
        d=self.audit(study_term='261',next_term='262',mode='compare')
        item=next(r for r in d['rows'] if r['id']=='B')
        self.assertEqual((item['displayTerm'],item['before'],item['newNext']),('251',2,0))

if __name__=='__main__':unittest.main()

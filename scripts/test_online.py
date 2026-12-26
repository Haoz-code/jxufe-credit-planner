"""Offline examples built from catalog entries and fictional enrollments only."""
import unittest
from collections import Counter
from tempfile import TemporaryDirectory
from pathlib import Path
from plan import build,norm,REF
from online import term_pairs,TERMS,NOTICE,agreement,title,suggestions,describe,catalog_match
from lookup import lookup
from ingest import catalog

HIST='历史、政治与社会'
ER='1602303211'
ZH='1602303181'
MOOC='1504808581'
SONG='中国民歌演唱与赏析'


class Online(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base=Path(folder.name)

    def audit(self,grades='',selection='',**changes):
        cfg=dict(year=2023,major='示例专业',mode='check',study_term='261',
                 targets={HIST:4,'美育':2,'发展指导':2,'哲学、思维与语言':2})
        for f,h,s in [('grades','获得学分',grades),('selection','状态',selection)]:
            if not s:continue
            cfg[f]=f+'.tsv'
            (self.base/cfg[f]).write_text('学期\t课程\t学分\t'+h+'\n'+s+'\n','utf8')
        return build(dict(cfg,**changes),self.base)

    def test_catalog_counts_and_sources(self):
        bank=catalog((REF/'course-library.json'),2023)
        tags=Counter(title(n)[1] for k,v in bank.items() if k.startswith('16') for _,n,_,_ in v)
        self.assertEqual(tags,{'尔雅':91,'智慧树':71})
        for code,entries in bank.items():
            for m,n,c,ref in entries:
                if not title(n)[1]:continue
                with self.subTest(code=code):
                    self.assertEqual(catalog_match(code,title(n)[0],c,bank,norm),(norm(m),ref))
                    self.assertEqual(catalog_match(code,n,c+1,bank,norm),(norm(m),ref))
        self.assertEqual([len(set(term_pairs(t))) for t in ('261','262','251')],[15,16,0])
        self.assertEqual([sum(len(x['rows']) for x in TERMS[t]['pairs']) for t in ('261','262')],[18,19])

    def test_actual_and_normalized_name_count_once(self):
        d=self.audit(f'261\t[{MOOC}]{SONG}（MOOC）\t1.5\t1.5',f'261\t[{MOOC}]{SONG}\t1.5\t正选')
        self.assertEqual((len(d['rows']),d['total'],d['summary'][1]['now']),(1,1.5,1.5))
        self.assertTrue(d['rows'][0]['normalized'])
        self.assertIn('平台标注',d['rows'][0]['why'])
        self.assertIsNone(d['study']['shared'])

    def test_erya_and_zhihuishu_share_one_ceiling(self):
        s=f'261\t[{ER}]国学智慧（尔雅网络课程）\t1\t1\n261\t[{ZH}]感悟考古（智慧树）\t1\t1'
        d=self.audit(s,f'261\t[{ER}]国学智慧\t1\t正选')
        report=d['study']['shared']
        self.assertEqual((d['total'],d['summary'][0]['now'],d['unmarked']['num']),(2,0,0))
        self.assertTrue(report['automatic'])
        self.assertEqual(report['byModule'],[dict(module=HIST,credits=2)])
        self.assertEqual((report['limit'],report['ceiling'],report['remaining']),(2,2,2))
        self.assertIsNone(self.audit(s,external_cap=None)['study']['shared']['limit'])
        self.assertIsNone(self.audit(s.replace('261','252',1))['study']['shared']['limit'])
        self.assertEqual(self.audit(s,external_cap=1)['study']['shared']['ceiling'],1)
        partial=self.audit(s,recognized={ER:[HIST,'虚构认定',.5]})
        self.assertEqual((partial['summary'][0]['now'],partial['study']['shared']['used']),(.5,.5))

    def test_unmatched_and_failed_cannot_fill_pool(self):
        s=f'261\t[{ZH}]感悟考古\t1\t0\n261\t[{ER}]国学智慧\t1\t1'
        d=self.audit(s,pending={ER:[HIST,'归属争议']})
        self.assertIsNone(d['study']['shared'])
        self.assertEqual(d['summary'][0]['now'],0)
        a=self.audit(selection=f'261\t[{ZH}]感悟考古\t1\t正选')
        self.assertIsNone(a['study']['shared']['remaining'])

    def test_platform_conflict_and_different_credit(self):
        for name,c in [('国学智慧（智慧树）',1),('国学智慧II',1)]:
            r=self.audit(f'261\t[{ER}]{name}\t{c}\t{c}')['rows'][0]
            self.assertEqual((r['module'],r['got'],r['count']),('未标记',c,0))
            self.assertIn('未完全匹配',r['why'])
            self.assertEqual(r['alternatives'][0]['code'],ER)
        self.assertFalse(agreement('1001','讲座（MOOC）','讲座'))
        self.assertFalse(agreement(MOOC,SONG+'（尔雅）',SONG+'（MOOC）'))

    def test_year_and_historical_override(self):
        s='251\t[1004505561]创造学\t1.5\t1.5'
        self.assertEqual(self.audit(s)['rows'][0]['module'],'发展指导')
        self.assertEqual(self.audit(s,year=2024)['rows'][0]['module'],'哲学、思维与语言')
        d=self.audit(s,year=2026)
        self.assertEqual((d['rows'][0]['module'],d['rows'][0]['alternatives']),('未标记',[]))
        p='专用2023级.tsv'
        (self.base/p).write_text('模块\t课程代码\t课程名称\t学分\n美育\tB\t示例课\t1.5\n','utf8')
        self.assertFalse(self.audit(s,term_libraries={'251':p})['rows'][0]['alternatives'])

    def test_candidates_are_not_credit(self):
        d=self.audit('251\t[DEMO]创造学—虚构副标题（MOOC）\t2\t2')
        r=d['rows'][0]
        self.assertEqual((r['count'],r['module'],r['got']),(0,'未标记',2))
        self.assertEqual(r['alternatives'][0]['module'],'发展指导')
        self.assertIn('学分不同',r['why'])
        self.assertIn('仅供参考',r['why'])
        self.assertEqual(d['referenceNotice'],NOTICE)
        self.assertFalse(any(x['now'] for x in d['summary']))

    def test_three_or_less(self):
        db={str(i):[('美育','示例课程',1,'示例')] for i in range(6)}
        options=suggestions('DEMO','示例课程',1,'261',db,{},norm)
        self.assertEqual(len(options),3)
        self.assertIn('暂无可靠候选',describe(suggestions('DEMO','天文观测',1,'261',db,{},norm)))

    def test_pair_lookup_is_term_specific(self):
        def pair(t):
            return self.audit(f'{t}\t[1504001112]成本会计学（MOOC）\t2\t2',study_term='262')['rows'][0]
        self.assertNotIn('1004001082',[x['code'] for x in pair('261')['alternatives']])
        self.assertEqual(pair('262')['alternatives'][0]['code'],'1004001082')
        self.assertEqual(pair('262')['count'],0)

    def test_pair_does_not_automatically_award_both(self):
        s='261\t[1004201913]金融学\t3\t3\n261\t[1504203393]货币银行学（MOOC）\t3\t3'
        proof={k:['示例模块','虚构方案'] for k in ('1004201913','1504203393')}
        def audit(v):return self.audit(v,targets={'示例模块':6},mapping=proof)
        d=audit(s)
        self.assertEqual((d['total'],d['summary'][0]['now']),(6,0))
        self.assertTrue(all(x['linkHold'] for x in d['rows']))
        self.assertFalse(any(x.get('linkHold') for x in audit(s.replace('261','241'))['rows']))
        self.assertEqual(audit(s[:-1]+'0')['summary'][0]['now'],3)

    def test_lookup_is_not_an_audit(self):
        name=lookup(2023,'感悟考古')
        self.assertIn('代码待补',name)
        self.assertIn('未标记',name)
        hit=lookup(2023,'感悟考古',ZH,1,'261')
        self.assertIn(HIST,hit)
        self.assertIn('本次不计算',hit)
        self.assertIn('共用 2 分',hit)
        self.assertNotIn('共用 2 分',lookup(2023,'感悟考古',ZH,1,'251'))

    def test_personal_plan_candidate_is_not_credit(self):
        d=self.audit('261\t[OLDX]示例实务\t1\t1',mapping={'NEWX':['发展指导','示例方案',1,'示例实务']})
        r=d['rows'][0]
        self.assertIn('本人教学计划',r['why'])
        self.assertEqual((r['count'],r['alternatives'][0]['code']),(0,'NEWX'))

    def test_external_does_not_reset_per_semester(self):
        bank=catalog((REF/'course-library.json'),2023)
        picked={}
        for k,v in bank.items():
            m,n,c,_=v[0]
            if k.startswith('16') and c==1:picked.setdefault(norm(m),(k,n))
        self.assertGreaterEqual(len(picked),3)
        sample='\n'.join(f"{'262' if i else '261'}\t[{k}]{n}\t1\t1" for i,(k,n) in enumerate(picked.values()))
        d=self.audit(sample,study_term='262',targets={k:1 for k in picked})
        r=d['study']['shared']
        self.assertEqual((r['limit'],r['ceiling'],r['remaining']),(2,2,len(picked)-2))
        self.assertTrue(all(m['now']==0 for m in d['summary']))

if __name__=='__main__':unittest.main()

from plan import build,load,ROOT,REF,records,times,norm,catalog
from hashlib import sha256
def run():
    assets=ROOT/'assets'
    d=build(load(assets/'example.json'),assets)
    assert d['enrollment']==dict(credits=4,codes=3,records=3)
    assert d['operations']=={'重复或已更新':1,'有效正选':3,'退选记录':1}
    cfg=load(assets/'example.json')
    cfg['official']=[['总学分',200,0,'故意不同的历史样本']]
    assert build(cfg,assets)['summary']==d['summary']
    cfg['required_modules']=['实践选修']
    r=build(cfg,assets)
    assert not r['candidates'] and not r['options'] and r['summary'][1]['target']==2
    assert r['summary'][1]['required']
    assert next(x for x in load(REF/'262.json') if x[0]==2868)[7].startswith('必修课/')
    assert d['total']==3 and len(d['rows'])==4
    assert d['summary'][0]['now']==3 and d['summary'][0]['after']==0
    assert d['summary'][1]['possible']==0 and d['summary'][1]['after']==2
    assert len(d['questions'])==2 and 'TEST04' in d['questions'][1] and '实践选修' not in d['questions'][1]
    assert d['unmarked']==dict(num=1,credits=1,codes=1,enrolled=1,earned=0,unresolved=True)
    assert d['rows'][-1]['module']=='未标记' and d['rows'][-1]['possible']==0
    assert d['summary'][1]['enrolled']==0 and d['options'][0][1]=='核实后备选'
    demo=load(assets/'example.json')
    supplied=dict(demo,corrections={'TEST04':['实践选修','本人说明',1,'示例课丁','示例下学期']})
    fixed=build(supplied,assets)
    assert fixed['unmarked']['num']==0 and fixed['summary'][1]['enrolled']==1 and fixed['summary'][1]['future']==1
    assert fixed['summary'][1]['now']==0 and fixed['summary'][1]['planGap']==1
    assert not fixed['questions']
    assert fixed['total']==d['total'] and fixed['enrollment']==d['enrollment']
    assert next(r for r in fixed['rows'] if r['id']=='TEST04')['why'].startswith('学生补充')
    waiting=build(dict(demo,mapping={'TEST04':['实践选修','年度课程库',1,'示例课丁']}),assets)
    assert waiting['summary'][1]['possible']==1 and waiting['summary'][1]['now']==0
    assert not waiting['unmarked']['num']
    wrong=build(dict(demo,mapping={'TEST04':['实践选修','旧表',1,'同码另一课']},pending={}),assets)
    assert wrong['unmarked']['num']==1 and wrong['summary'][1]['enrolled']==0
    revised=build(dict(demo,mapping={'TEST04':['实践选修','旧表',2,'示例课丁']},pending={}),assets)
    assert revised['unmarked']['num']==0 and revised['summary'][1]['enrolled']==1
    assert revised['creditDifferences']==['TEST04'] and revised['total']==3
    conflicting=build(dict(demo,mapping={'TEST01':['实践选修','另一版本',2,'示例课甲']}),assets)
    assert conflicting['unmarked']['earned']==2 and conflicting['total']==3 and conflicting['summary'][0]['now']==1
    for change in (dict(year_of_plan=2023),dict(corrections={'TEST04':['实践选修','误写',2,'示例课丁']}),dict(corrections={'TEST04':['未知模块','误写',1,'示例课丁']}),dict(corrections={'TEST04':['实践选修','误写',1,'示例课丁','早年']})):
        try:build(dict(demo,**change),assets)
        except ValueError:pass
        else:raise AssertionError('错配的补充不应通过')
    assert build(demo,assets)['unmarked']==d['unmarked']
    assert [x['section'] for x in d['candidates']]==['002']
    assert d['rows'][0]['repeat']==1 and len(d['history'])==8
    assert not times('1-8周 三[1-2]')&times('9-16周 三[1-2]')
    assert norm('2022发展指导选修2学分')=='发展指导'
    assert norm('2022学科大类课最低修满学分')=='学科大类选修'
    l=(REF/'course-library.json')
    assert '发展指导课' in catalog(l,2023)['1004505561'][0]
    assert '发展指导课' not in catalog(l,2025)['1004505561'][0]
    assert '1004505561' not in catalog(l,2030)
    for fname,length,digest in load(REF/'manifest.json'):
        data=(REF/fname).read_bytes()
        assert len(data)==length and sha256(data).hexdigest()==digest
    assert len(load(REF/'pairs.json'))==19
    assert len(set(tuple(sorted(p)) for p in load(REF/'pairs.json')))==16
    assert len(load(REF/'262.json'))==5743
    print('OK: synthetic cohort, credits, repeats, withdrawal, shared schedule, unmarked, correction isolation, ambiguity, grade-specific lookup and public reference indexes')
if __name__=='__main__':run()

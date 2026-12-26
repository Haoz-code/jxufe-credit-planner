"""Local comparison with a compact workbook, plus a conditional shared-credit estimate."""
from collections import defaultdict
from datetime import date
import re
from ingest import sheets,plain,amount,term,namekey,course_code
from study import rank

def prior_workbook(path,cfg,rows):
    # Use exported values only. Never follow links, evaluate formulas or import old module assignments.
    if path.suffix.lower()!='.xlsx':raise ValueError('上次报告请提供双页 Excel 原件')
    tabs=dict(sheets(path))
    front=tabs.get('学分总览',[]);detail=tabs.get('课程明细',[])
    if len(front)<6 or len(detail)<7:raise ValueError('上次报告缺学分总览或课程明细，请提供 v1.6 起的双页 Excel')
    def at(rs,i,j):
        return plain(rs[i][j]) if len(rs[i])>j else ''
    profile=at(front,2,2)
    if namekey(profile.split('·',1)[0])!=namekey(str(cfg['year'])+'级'+cfg['major']):
        raise ValueError('上次报告的年级或专业与当前资料不一致')
    prev_date=re.search(r'(\d{4}-\d{2}-\d{2})\s*$',profile)
    if prev_date and cfg.get('snapshot_date') and date.fromisoformat(prev_date[1])>date.fromisoformat(cfg['snapshot_date']):
        raise ValueError('上次报告的日期晚于本次，请核对先后顺序')
    was=re.search(r'截至\s*(\d\d[12S])\s*学期',profile)
    now=rank(term(cfg.get('study_term','')))
    if was and now and rank(was[1])>now:raise ValueError('上次报告的学期晚于本次')
    meta=at(detail,2,2)
    size=re.search(r'(\d+)\s*条去重记录',meta)
    earned=re.search(r'成绩已获\s*([\d.]+)\s*分',meta)
    studied=re.search(r'(?:^|[^\u4e00-\u9fff])已学\s*([\d.]+)\s*分',at(front,4,1))
    headers=[plain(v) for v in detail[5]]
    columns=next((keys for keys in [('已学',),('此前已学','本期新增'),('上次已获','本次新增'),('上次已学','本次新增')]
                  if all(k in headers for k in keys)),None)
    if not columns or not size or not studied or any(headers.count(k)!=1 for k in ('课程名称','课程代码','已获',*columns)):
        raise ValueError('上次报告的表头或合计不完整，请提供未编辑的双页原件')
    current={r['id']:r for r in rows}
    seen=set();previous=set();passed=set();s=g=0
    for i in range(6,len(detail)):
        if not any(map(plain,detail[i])):continue
        def field(key):return at(detail,i,headers.index(key))
        k=course_code(field('课程代码'))
        if not k or k in seen:raise ValueError('上次报告课程代码重复或缺失，请检查第 '+str(i+1)+' 行')
        seen.add(k)
        v=field('已获')
        a=0 if v in ('—','待查','') else amount(v)
        units=sum(amount(field(h)) for h in columns)
        # An undated pass is included in the studied total, but neither period
        # column claims it. Require both report totals and the current record.
        if (a and units==0 and earned and columns==('此前已学','本期新增')
                and headers.count('学期')==1
                and field('学期') in ('','—','待核','学期待核','未知','未注明','此前','之前','历史')
                and ('下期新增' not in headers or amount(field('下期新增'))==0)):
            units=a
        if units==0 and not a:continue  # prospective selections and unfinished plan entries
        r=current.get(k)
        if not r or namekey(r['name'])!=namekey(field('课程名称')):
            raise ValueError('上次已学课程在本次缺失或名称不符，请核实是否同一学生、完整范围及课程代码 '+k)
        if a and (a!=r['got'] or a!=units):raise ValueError('上次实得与本次不符，请核对课程 '+k)
        if units!=r['studied']:raise ValueError('上次已学课程本次学分或修读状态变化，请补完整记录或先做当前自查 '+k)
        previous.add(k);s+=units;g+=a
        if a:passed.add(k)
    if len(seen)!=int(size[1]) or abs(s-amount(studied[1]))>1e-6 or (earned and abs(g-amount(earned[1]))>1e-6):
        raise ValueError('上次报告明细和总计不符或有学期未明的记录，请核对原表')
    return previous,passed if earned else None

def changes(rows,previous,passed,grade_seen):
    for r in rows:
        r['newlyEarned']=bool(passed is not None and r['got'] and r['id'] not in passed)
        r['converted']=bool(r['newlyEarned'] and r['id'] in previous)
    if passed is None or not grade_seen:return None
    new=[r for r in rows if r['newlyEarned']]
    earned=round(sum(r['got'] for r in new),6)
    converted=round(sum(r['got'] for r in new if r['converted']),6)
    courses='、'.join(r['name'] for r in new[:2])
    if len(new)>2:courses+=f'等 {len(new)} 门'
    note=f'与上次相比，{courses}新增实得 {earned:g} 分。'
    if converted:note+=f'其中 {converted:g} 分是原在学课程出分，已学总量不重复增加。'
    return dict(earned=earned,converted=converted,courses=len(new),convertedCourses=sum(r['converted'] for r in new),note=note)

def shared_limit(rows,summary,limit,used,grade_seen):
    # A ceiling, not an allocation. Exclude unmarked rows, failed attempts and duplicate/paired claims.
    modules={x['module']:x for x in summary if not x['required']}
    pool=defaultdict(float);count=0
    for r in rows:
        if r['module'] not in modules or not r['id'].startswith('16') or not r['hold'] or r.get('linkHold') or r.get('pendingDecision'):continue
        credit=min(r['allow'],r['studied'] or r['newNext'])
        if credit<=0:continue
        count+=1
        pool[r['module']]+=credit
    if not pool:return None
    report=dict(modules=list(pool),courses=count,credits=round(sum(pool.values()),6),limit=limit,used=used,
                need=None,ceiling=None,remaining=None)
    context=f'参考上限 {limit:g} 分，' if limit is not None else ''
    report['note']=f'{count} 门外校网课有模块依据，{context}需核实共享上限、已有额度和分配方式。'
    report['byModule']=[dict(module=k,credits=round(v,6)) for k,v in pool.items()]
    report['breakdown']='待认定网课按模块列示（未抵扣）　'+'　'.join(f'{k} {v:g} 分' for k,v in pool.items())
    if limit is not None and used>limit:
        report['note']='已确认的认定额超过参考上限，保留教务认定，暂停估算，请复核适用规则。'
        return report
    if limit is None or not grade_seen or any(modules[k]['incomplete'] for k in pool):return report
    need=round(sum(modules[k]['leftNext'] for k in pool),6)
    possible=round(sum(min(modules[k]['leftNext'],v) for k,v in pool.items()),6)
    ceiling=min(max(0,round(limit-used,6)),possible)
    report.update(need=need,ceiling=ceiling,remaining=max(0,round(need-ceiling,6)))
    if need:
        used_note=f'（已占 {used:g} 分）' if used else '（假设此前未占用）'
        rest=f'，仍差至少 {report["remaining"]:g} 分。' if report['remaining'] else '，实际分配待核。'
        report['note']=f'若均通过并获认可，共用 {limit:g} 分上限{used_note}，相关 {len(pool)} 项预计缺 {need:g} 分，{count} 门网课最多补 {ceiling:g} 分'+rest
    return report

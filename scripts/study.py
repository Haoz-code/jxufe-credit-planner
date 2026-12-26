"""Split studied courses and next-term selections. Never use the audit date to guess the teaching term."""
from datetime import date
import re
from ingest import term
from collections import defaultdict

def rank(t):
    if re.fullmatch(r'[0-9]{2}[12S]',t):return int(t[:2]),'12S'.index(t[-1])
    return None

COMPLETED={'已学','已结课','已学完','已修完','已结课待出分','结课待出分'}
STARTED=COMPLETED|{'在学','在修','正在修读','学习中','修读中','进行中','待出分'}

def study_evidence(now,selections,grades,blocked):
    """Use the same effective attempts for attribution, repeats and period totals."""
    here=[r for r in selections if now and r['term']==now]
    states={v.get('study','') for v in here}-{''}
    scored={r['term'] for r in grades if r['got'] is not None}
    valid=bool(here and not blocked and not states-STARTED and now not in scored and '' not in scored)
    # A later recorded failure supersedes older, ungraded completion flags.
    past=[r for r in selections if not blocked and rank(now) and rank(r['term'])
          and rank(r['term'])<rank(now) and r.get('study') in COMPLETED
          and all(rank(t) and rank(t)<rank(r['term']) for t in scored)]
    first=min((r['term'] for r in past),key=rank,default='')
    return valid,first

def split_periods(cfg,rows,good,hist,summary,issues,blocked):
    now=term(cfg.get('study_term',''))
    target=term(cfg.get('next_term',cfg.get('term','')))
    stamp=str(cfg.get('snapshot_date','')).strip()
    if stamp:date.fromisoformat(stamp)
    if not now or target==now:target=''
    if rank(target) and rank(now) and rank(target)<rank(now):
        if cfg.get('next_term'):raise ValueError('下学期不能早于本学期')
        target=''
    take=defaultdict(list)
    for r in good:take[r['id']].append(r)
    if not now and (good or (cfg.get('mode')=='compare' and not cfg.get('baseline_grades'))):issues.append(['本学期待确认','无法拆分','请粘贴当前学期正选表头或说明本学期，不能按最新选课学期倒推。'])
    if target and not any(v['term']==target for v in good) and not cfg.get('next_empty'):
        issues.append([target,'下学期正选待补','未提供下学期正选。空白不等于没有选课。'])
    if now and good and not any(v['term']==now for v in good) and not cfg.get('study_empty'):
        issues.append([now,'本学期正选待补','只有已获分记录时，不能认定当期没有在学课程。'])
    for r in rows:
        k=r['id'];sels=take[k]
        here=[v for v in sels if now and v['term']==now]
        later=[v for v in sels if target and v['term']==target]
        extra={v.get('study','') for v in here}-{''}
        starts=extra.issubset(STARTED)
        if not starts:issues.append([r['name'],'本学期暂未纳入已学','修读状态为'+ '、'.join(sorted(extra))+'，请核实开课和进度。'])
        valid=r.pop('_currentStudy')
        earned=bool((r['got'] or 0)>0)
        if earned and now and ((target and r['term']==target) or (rank(r['term']) and rank(now) and rank(r['term'])>rank(now))):
            raise ValueError('有效成绩晚于当前学期，请核对成绩和学期 '+k)
        past=bool(r['completedTerm'])
        r['pastComplete']=past
        r['studied']=r['got'] if earned else r['credit'] if valid or past else 0
        r['selectedNext']=later[-1]['credit'] if later else 0
        r['newNext']=0 if r['studied'] else r['selectedNext']
        r['thisTerm']=here[-1]['credit'] if here else 0
        r['block']='已学' if r['studied'] else '已选' if later else '学校安排' if r['status']=='计划未修' else '未通过' if r['status']=='未通过' else '待核实'
        if r['studied'] and later:r['block']='已学，另有重复正选'
        if now and sels and not (r['studied'] or later or r['status']=='未通过'):
            issues.append([r['name'],'未纳入已学或已选','请补充课程修读学期、状态或成绩，原始正选仍保留。'])
        if now and r['status'] not in ('已获分','计划未修') and (r['status']!='未通过' or valid or past or later):
            r['status']='本期修读' if valid else '结课待分' if past else '下期已选' if later else '状态待核'
            r['future']=min(r['allow'],r['studied'] or r['newNext']) if not r['hold'] else 0
            r['usable']=r['future']
    def stats(key,rr):
        return dict(codes=sum(bool(x[key]) for x in rr),credits=round(sum(x[key] for x in rr),6))
    for m in summary:
        rr=[r for r in rows if r['module']==m['module']]
        for k in ('studied','selectedNext','newNext','thisTerm'):m[k]=stats(k,rr)['credits']
        m['studyGap']=max(0,round(m['target']-m['studied'],6))
        m['projectedGap']=max(0,round(m['studyGap']-m['newNext'],6))
        if now:
            for key in ('future','usable'):m[key]=round(sum(r[key] for r in rr),6)
            m['planGap']=max(0,round(m['target']-m['usable'],6))
            m['after']=max(0,round(m['gap']-m['future'],6))
    totals={k:stats(k,rows) for k in ('studied','selectedNext','newNext','thisTerm')}
    def fmt(k):return f"{totals[k]['codes']} 门 {totals[k]['credits']:g} 分"
    seen=bool(now and (totals['thisTerm']['codes'] or cfg.get('study_empty')))
    available=bool(target and (totals['selectedNext']['codes'] or cfg.get('next_empty')))
    brief='本学期未确认，不能从最新正选推断哪些课正在学。'
    if now:
        brief=f"已学含已获分及 {now} 学期在学课程（{fmt('studied')}）" if seen else f"已学暂按已有记录，待补 {now} 学期正选"
        brief+='　·　'+(f"已选只看 {target} 学期（{fmt('selectedNext')}），去重新增 {totals['newNext']['credits']:g} 分" if available else '下学期正选待补')
    if stamp:brief=stamp+'　'+brief
    return dict(term=now,next=target,date=stamp,seen=seen,available=available,brief=brief,totals=totals)

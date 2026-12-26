"""Separate today's evidence from scenarios. No guessing the current term from the latest row."""
from ingest import term, records, namekey
from study import rank
from enrollment import resolve_selection
from review import prior_workbook,changes

def append_statistics(summary,rows,required_modules):
    """Keep evidence-backed modules with no supplied target out of gap calculations."""
    known={m['module'] for m in summary}
    stats={}
    for r in rows:
        key=r['module']
        if key not in known and key!='未标记':
            stats.setdefault(key,[]).append(r)
    for key,group in stats.items():
        required=key=='必修课' or key in required_modules
        sums={k:round(sum(r[k] for r in group),6) for k in ('studied','selectedNext','newNext','thisTerm',
              'usable','future','possible','before','added','undated','inStudy','netNext')}
        selected=[r for r in group if r['repeat']]
        summary.append(dict(module=key,label=key,required=required,noTarget=True,target=None,
            enrolled=round(sum(r['credit'] for r in selected),6),num=len(selected),
            now=round(sum(r['count'] for r in group),6),ref='课程记录与适用计划',
            tip=f'{len(group)} 门。未提供该项要求，只统计学分。',
            gap=None,planGap=None,after=None,studyGap=None,projectedGap=None,leftStudy=None,
            leftNext=None,forecast=None,review=any(r['hold'] for r in group),incomplete=True,
            state='学校安排' if required else '仅统计',**sums))

def scope(cfg,hist,rejected):
    now=term(cfg.get('study_term',''))
    nxt=term(cfg.get('next_term',cfg.get('term','')))
    mode=cfg.get('mode','auto')
    if mode not in ('auto','check','compare'):raise ValueError('mode 仅限 auto、check 或 compare')
    if cfg.get('next_term') and now and (nxt==now or (rank(now) and rank(nxt) and rank(nxt)<rank(now))):
        raise ValueError('下学期必须晚于本学期，请核对学期顺序')
    if not cfg.get('next_term') and now and rank(nxt) and rank(now) and rank(nxt)<rank(now):nxt=''
    if nxt==now:nxt=''
    if mode=='auto':
        legacy=not now and (nxt and any(r['role']=='selection' for r in hist))
        future=nxt and (cfg.get('next_empty') or any(r['role']=='selection' and r['term']==nxt for r in hist))
        mode='compare' if legacy or future or cfg.get('baseline_grades') or cfg.get('baseline_report') else 'check'
    # Apply any supplied source row count to the complete import, before filtering by time.
    if cfg.get('selection_count') is not None:
        good=resolve_selection([dict(r) for r in hist],[])[0]
        if len(good)!=cfg['selection_count']:
            raise ValueError(f'有效正选条数与原表不一致，读取 {len(good)} 条。请核对分页、班号和退选状态')
    def keep(r):
        t=r['term']
        if r['role']!='selection':return True
        if mode=='compare' and nxt and t==nxt:return True
        if now and rank(now) and rank(t):return rank(t)<=rank(now)
        return not (nxt and t==nxt and (now or cfg.get('next_term')))
    dropped={r['id'] for r in hist if not keep(r)}
    hist[:]=[r for r in hist if keep(r)]
    rejected[:]=[r for r in rejected if keep(r)]
    dropped-={r['id'] for r in hist}
    return mode,dropped

def baseline(cfg,base,rows):
    # A previous transcript is a reference set, never a source of extra grades.
    inputs=cfg.get('baseline_grades')
    if not inputs:return None
    latest={r['id']:r for r in rows}
    seen=set()
    for filename in inputs if isinstance(inputs,list) else [inputs]:
        for old in records(base/filename,'grades'):
            if old['got'] is None:raise ValueError('旧成绩未提供获得学分 '+old['id'])
            if old['got']<=0:continue
            k=old['id'];new=latest.get(k)
            if not new or old['got']!=new['got'] or namekey(old['name'])!=namekey(new['name']) or old['credit']!=new['credit']:
                raise ValueError('新旧成绩不一致，请先核对学生、主修范围、课程和学分，不能推断退课或扣分 '+k)
            seen.add(k)
    return seen

def progress(cfg,base,mode,study,rows,hist,summary,grade_seen,issues,unresolved,rejected):
    old=baseline(cfg,base,rows) if mode=='compare' else None
    previous_grades=old
    report=bool(mode=='compare' and cfg.get('baseline_report'))
    if report:
        if old is not None:raise ValueError('旧成绩和上次报告请选择一份作为对比起点')
        old,previous_grades=prior_workbook(base/cfg['baseline_report'],cfg,rows)
    study['previousReport']=report
    study['change']=changes(rows,old,previous_grades,grade_seen)
    now=study['term']
    prev={r['id'] for r in hist if r['role']=='grades' and (r['got'] or 0)>0
          and rank(now) and rank(r['term']) and rank(r['term'])<rank(now)}
    current={r['id'] for r in hist if r['role']=='grades' and (r['got'] or 0)>0 and now and r['term']==now}
    first={}
    for h in hist:
        if h['role']=='grades' and (h['got'] or 0)>0 and rank(h['term']):
            k=h['id']
            if k not in first or rank(h['term'])<rank(first[k]):first[k]=h['term']
    for r in rows:
        k=r['id'];s=r['studied']
        r['displayTerm']=first.get(k,r['completedTerm'] or (now if r['status']=='本期修读' else study['next'] if r['status']=='下期已选' else r['term']))
        if old is not None:before=k in old;added=not before
        else:
            before=k in prev or r['pastComplete']
            added=not before and (k in current or r['status']=='本期修读')
        r['before']=s if before else 0
        r['added']=s if added else 0
        r['undated']=round(s-r['before']-r['added'],6)
        if mode=='compare' and r['undated']:r['displayTerm']='学期待核'
        r['inStudy']=0 if r['hold'] else min(s,r['allow'])
        r['netNext']=0 if r['hold'] else min(r['newNext'],r['allow'])
        r['stage']=('上次已有' if old is not None else '此前已学') if r['before'] else ('本次新增' if old is not None else '本期新增') if r['added'] else '学期待核' if s else r['status']
    fields=('before','added','undated','inStudy','netNext')
    def calc(rr):return {key:round(sum(r[key] for r in rr),6) for key in fields}
    totals=calc(rows)
    if totals['undated'] and mode=='compare':
        issues.append(['已学学期待核','对比范围',f"有 {totals['undated']:g} 分缺可核实的修读学期。保留在已学，不分配到此前或本期。"])
    for x in summary:
        rr=[r for r in rows if r['module']==x['module']]
        x.update(calc(rr))
        x['leftStudy']=max(0,round(x['target']-x['inStudy'],6))
        x['leftNext']=max(0,round(x['leftStudy']-x['netNext'],6))
        x['review']=any(r['hold'] and (r['studied'] or r['newNext']) for r in rr)
        x['incomplete']=bool(rejected) or any(r['status'] in ('状态待核','未核成绩') for r in rr)
        real=x['now']>=x['target']
        if x['required']:state='学校安排'
        elif real:state='已达标'
        elif x['review']:state='待认定'
        elif not x['leftStudy']:state='待出分'
        elif x['incomplete']:state='待核记录'
        elif mode=='compare' and study['available'] and not x['leftNext']:state='下期已选够'
        elif not grade_seen:state='待查成绩'
        elif unresolved and not x['studied']:state='先核归属'
        elif mode=='check' or not study['available']:state='有差额'
        elif not study['seen']:state='待核记录'
        elif unresolved:state='先核归属'
        else:state='需补选'
        x['state']=state
        missing_current=not study['seen'] and (study['available'] or any(r['role']=='selection' for r in hist))
        uncertain=x['review'] or x['incomplete'] or (x['leftNext'] and
            (not grade_seen or missing_current or (unresolved and not x['required'])))
        x['forecast']=0 if real else None if uncertain else x['leftNext']
    study.update(totalsByPeriod=totals,baseline=old is not None)
    if study['available']:
        study['brief']=study['brief'].split('　·　')[0]+'　·　'+study['next']+' 学期去重后新增 '+format(study['totals']['newNext']['credits'],'g')+' 分'
    if mode=='check':
        study['brief']=('截至 '+now+' 学期。' if now else '仅按所提供的记录核对。')+'已学含修读中，实得以有效成绩为准。'
    elif not study['next']:
        study['brief']=study['brief'].replace('　·　下学期正选待补','')

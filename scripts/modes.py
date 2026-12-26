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

def explain(audit, focus='audit'):
    """Summarize the same evidence from a planning or verification perspective."""
    if focus not in ('audit','direction'):
        raise ValueError('focus 仅限 audit（学分核对）或 direction（选课参考）')
    st=audit['study']
    grades=audit['gradeSeen']
    forward=audit['mode']=='compare' and st['available']
    groups={k:[] for k in ('已达标','本期通过后够','下期通过后够','仍有缺口','待核实')}
    def ungraded(rows):
        return round(sum(r['studied'] for r in rows if not r['got']),6)
    pending=ungraded(audit['rows'])
    pending_known=bool(pending or st['seen'])
    for m in audit['summary']:
        rr=[r for r in audit['rows'] if r['module']==m['module']]
        units=ungraded(rr)
        m['pendingCredits']=units if units or st['seen'] else None
        m['displayState']=m['state']
        if m.get('noTarget') or m['required']:continue
        state=m['state']
        if not grades:
            group='待核实'
            m['displayState']='待查成绩'
        elif state=='已达标':group='已达标'
        elif state=='待出分':
            group='本期通过后够'
            m['displayState']='在学或待分' if any(r['status']=='本期修读' for r in rr) else '待出分'
        elif state=='下期已选够':group='下期通过后够'
        elif state in ('有差额','需补选') and m['forecast'] is not None:group='仍有缺口'
        else:
            group='待核实'
            if state in ('有差额','需补选'):m['displayState']='待核记录'
        m['progressGroup']=group
        groups[group].append(m['module'])
    total=sum(len(v) for v in groups.values())
    parts=[f"成绩已获 {audit['total']:g} 分" if grades else '成绩待查',
           f'在学或待分 {pending:g} 分' if pending_known else '在学记录待补',
           f"已学 {st['totals']['studied']['credits']:g} 分（含在学或待分）"]
    if forward:
        parts.extend([f"下期已选 {st['totals']['selectedNext']['credits']:g} 分",
                      f"去重新增 {st['totals']['newNext']['credits']:g} 分"])
    totals='    /    '.join(parts)
    if audit.get('earnedOnly'):
        blanks=sum(r['got'] is None for r in audit['rows'])
        note=f'另有 {blanks} 门未列获得学分，未计入总分。' if blanks else ''
        return dict(focus='audit',title='已获学分统计',totals=parts[0],
                    counts=f"去重后 {audit['valid']} 门有学分。"+note,
                    message='仅汇总有效成绩，不判断毕业要求。'+note,groups=groups,pending=None)
    captions={'本期通过后够':'在学通过后达标','下期通过后够':'下期通过后达标'}
    categories='    '.join(f'{captions.get(key,key)} {len(v)} 项' for key,v in groups.items() if v)
    counts=f'选修及限选 {total} 项    '+categories if total else ''
    if not grades:counts=''
    direction=focus=='direction'
    def compact(items):
        return '、'.join(items[:3])+(f'等 {len(items)} 项' if len(items)>3 else '')
    gap=[]
    for m in audit['summary']:
        if m.get('progressGroup')=='仍有缺口':
            estimate=m['forecast']<m['gap']
            qualifier=('下期通过后仍差' if forward and m['netNext'] else '在学通过后仍差') if estimate else '还差'
            shortfall=f"{qualifier} {m['forecast']:g} 分"
            gap.append(m['module']+('（'+shortfall+'）' if direction else shortfall))
    if not grades:
        message='请先补入学以来的主修有效成绩。选课记录不能证明已获学分。'
    elif audit['statsOnly']:
        message='请补毕业学分要求，再查各类缺口。' if not direction else '请补毕业学分要求，再判断哪些类别值得优先选。'
    elif not total:
        message='未提供选修或限选要求。必修和实践环节请按培养方案核对。'
    else:
        advice=[]
        if gap:
            advice.append(('优先关注' if direction else '')+compact(gap)+'。')
        if groups['待核实']:
            advice.append('先核实'+compact(groups['待核实'])+'的记录或归属。')
        if groups['本期通过后够']:
            advice.append(compact(groups['本期通过后够'])+'的在学或待分课程通过并获认定后达标。')
        if groups['下期通过后够']:
            advice.append(compact(groups['下期通过后够'])+'需等下期课程通过并获认定。')
        if groups['已达标'] and direction:
            advice.append(compact(groups['已达标'])+'已达标，无需为凑分重复选。')
        message=''.join(advice) or '已提供的选修及限选要求都已满足。还需核对必修、实践及其他毕业条件。'
    if audit['unmarked']['num']:
        message+=f"另有 {audit['unmarked']['num']} 门未标记，请先核实归属。"
    return dict(focus=focus,title='选课参考' if direction else '学分核对',
                totals=totals,counts=counts,message=message,groups=groups,pending=pending if pending_known else None)

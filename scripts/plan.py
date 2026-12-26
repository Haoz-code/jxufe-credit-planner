"""Build one student's private credit audit. Standard library only (xlrd optional for xls)."""
import argparse,json,re,collections,subprocess
from pathlib import Path
from timing import times
from study import split_periods,rank,study_evidence
from modes import scope,progress,append_statistics,explain
from review import shared_limit
from online import agreement, same_record, term_pairs, suggestions, describe, reference_cap, catalog_match, discrepancy, NOTICE
from enrollment import resolve_selection,reconcile
from offers import screen
from ingest import term as canonical_term
from ingest import load,records,amount,catalog,namekey,schedule,sheets,plain
ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/'references'
def norm(s):
    s=re.sub(r'^20\d{2}','',s.strip()).split('/')[-1]
    s=re.sub(r'(?:最低修满学分|(?:选修|修)\d+(?:\.\d+)?学分|限选课|（经典阅读）)$','',s)
    return {'专业大类课':'专业大类选修','学科大类课':'学科大类选修','专业方向选修课':'专业方向选修','科学技术与方法':'科学、技术与方法','美育模块':'美育','发展指导课':'发展指导','高阶英语课程':'高阶英语'}.get(s,s)
def compulsory(kind):
    return '必修' in re.sub(r'\s+','',kind).replace('非必修','')
def from_type(kind):
    if compulsory(kind):return '必修课'
    if kind.endswith(('/选修课','/限选课')):return norm(kind.split('/')[-2])
    return ''
def total(values):
    return round(sum(values),6)

UNMARKED='未标记'

def feedback_file(path,year,major):
    # Only process the dedicated input sheet. Never trust other sheet values.
    for sheet,rs in sheets(path):
        if sheet!=UNMARKED:continue
        if len(rs)<6 or [plain(x) for x in rs[5][1:11]]!=['课程代码','课程名称','学期','课面','实得','未标记原因','补充模块','依据或说明','入学年','专业方向']:
            raise ValueError('未标记工作表的表头不匹配，请改为按课程代码提供补充信息')
        for i,r in enumerate(rs[6:],7):
            if '怎样补充归属' in r:break
            row=list(map(plain,r))+['']*11
            k,n,term,c,_,_,m,note,y,maj=row[1:11]
            if not m or m=='未标记':continue
            if not k or not n:raise ValueError(f'未标记第{i}行缺少课程代码或名称')
            if y!=str(year) or maj!=major:raise ValueError(f'未标记第{i}行的入学年或专业不同，不可套用')
            yield k,[m,note or '学生填写未标记工作表',amount(c),n,term]
        return
    raise ValueError('未找到未标记工作表')

def build(cfg,base):
    def path(k):return base/str(k)
    def many(key):
        v=cfg.get(key,[])
        return v if isinstance(v,list) else [v]
    # A transcript can establish the total without a cohort or a curriculum.
    earned_only=cfg.get('earned_only') is True
    if earned_only:
        if (not many('grades') or set(cfg)-{'earned_only','grades','grade_total','grade_count','mode','focus'}
                or cfg.get('mode','check') not in ('auto','check') or cfg.get('focus','audit')!='audit'):
            raise ValueError('只查已获总分时只接收有效成绩。核对模块或选课请改用本人入学年和专业。')
        year=None
        major=''
    else:
        year=int(cfg['year']);major=cfg['major'].strip()
        if not major or not 1900<=year<=2099:raise ValueError('请核实入学年份、主修专业与方向')
    campus=cfg.get('campus','').strip();semester=canonical_term(cfg.get('term',''))
    active={canonical_term(x) for x in many('active_terms')} if 'active_terms' in cfg else {semester}
    active.update(canonical_term(cfg.get(k,'')) for k in ('study_term','next_term','term'))
    active.discard('')
    rejected=[]
    labels={};target={};refs={};notes=cfg.get('tips',{})
    def add(name,x,ref):
        m=norm(name)
        if not m or m==UNMARKED or m in target or amount(x)<=0:raise ValueError('要求重复、空白或目标非正数 '+name)
        labels[m]=name;target[m]=amount(x);refs[m]=ref
    for f in many('requirements'):
        for name,x,ref in records(path(f),'requirements'):add(name,x,ref)
    for m,x in cfg.get('targets',{}).items():add(m,x,cfg.get('basis','个人培养方案'))
    if cfg.get('requirement_total') is not None and abs(total(target.values())-amount(cfg['requirement_total']))>1e-6:
        raise ValueError('模块要求合计与输入不符，请核对表头、部分截图与是否另加必修。')
    # A transcript alone establishes earned credit, never a graduation threshold.
    stats_only=not target
    def eligible(m):
        return bool(m and m!=UNMARKED and (stats_only or m in target))
    required_ids={str(x) for x in many('required_ids')}
    required_modules={norm(x) for x in many('required_modules')}|{m for m in target if compulsory(m) or compulsory(labels[m])}
    if cfg.get('year_of_plan') and int(cfg['year_of_plan'])!=year:raise ValueError('个人方案适用年级不同，请核对年级后再导入')
    mapping={};spec=cfg.get('mapping',{});disputed=set()
    # The graduation screenshot can omit compulsory targets while the plan still lists those courses.
    separate_required={}
    fixes=dict(cfg.get('corrections',{}))
    for f in many('feedback'):
        for code,info in feedback_file(path(f),year,major):
            if code in fixes and norm(info[0])!=norm(fixes[code][0]):raise ValueError('补充归属冲突 '+code)
            fixes[code]=info
    for k,v in spec.items():mapping[k]=v
    for f in many('plan'):
        for r in records(path(f),'plan',rejected):
            if compulsory(r['kind']) or compulsory(r['module']):required_ids.add(r['id'])
            m=norm(r['module']) if r['module'] else from_type(r['kind'])
            k=r['id']
            if not required_modules and compulsory(m) and (not r['kind'] or compulsory(r['kind'])):
                record=(namekey(r['name']),r['credit'])
                if k in mapping or (k in separate_required and separate_required[k][0]!=record):
                    disputed.add(k)
                separate_required[k]=(record,r['ref'])
                continue
            if k in separate_required and (m or r['kind']):disputed.add(k)
            if not eligible(m):
                if m:disputed.add(k)
                continue
            prev=mapping.get(k)
            if prev and (norm(prev[0])!=m or (len(prev)>2 and amount(prev[2])!=r['credit']) or (len(prev)>3 and namekey(prev[3])!=namekey(r['name']))):disputed.add(k)
            mapping[k]=[m,r['ref'],r['credit'],r['name']]
    lib={} if earned_only else catalog(path(cfg['library']) if cfg.get('library') else (REF/'course-library.json'),year)
    term_lib={canonical_term(term):catalog(path(f),year) for term,f in cfg.get('term_libraries',{}).items()}
    groups=collections.defaultdict(list);hist=[];issues=[]
    if stats_only:
        issues.append(['毕业要求待补','仅统计','未提供本人毕业学分要求，只统计学分，不判断达标或补选。'])
    for role in ('selection','grades'):
        for f in many(role):
            for r in records(path(f),role,rejected):
                r['role']=role
                if role=='selection':r['got']=None
                hist.append(r)
    if earned_only and (rejected or not any(x['got'] is not None for x in hist)):
        raise ValueError('请检查有效成绩的课程代码、课名、学分和右侧「获得学分」列，缺少的记录不能按零分计算。')
    mode,dropped=scope(cfg,hist,rejected)
    checking=mode=='check'
    cfg=dict(cfg,mode=mode)
    if checking:
        semester=canonical_term(cfg.get('study_term',''))
        active={semester} if semester else set()
        cfg.update(term=semester,next_term='',advice=[],alerts=cfg.get('check_alerts',[]),
                   scope='当前学分自查',sources=cfg.get('check_sources',[]),
                   coverage=cfg.get('check_coverage','按所提供的成绩和修读记录核对'))
        notes={}
    elif cfg.get('study_term') and not semester and cfg.get('next_term'):
        semester=canonical_term(cfg['next_term'])
    cutoff=rank(canonical_term(cfg.get('study_term','')))
    if cutoff and any(r['role']=='grades' and rank(r['term']) and rank(r['term'])>cutoff for r in hist+rejected):
        raise ValueError('有效成绩晚于当前学期，请核对成绩和学期')
    good,operation_counts,blocked,ambiguous=resolve_selection(hist,issues)
    for r in good:groups[r['id']].append(r)
    for r in hist:
        if r['role']=='grades':groups[r['id']].append(r)
    for r in rejected:
        if r['id']:blocked.add(r['id'])
        issues.append([r['name'] or r['id'] or '待补课程','资料待补',r['ref']+' · '+r['reason']+'，该行未进入总量。'])
    this=canonical_term(cfg.get('study_term',''))
    nxt=canonical_term(cfg.get('next_term',semester)) if this and not checking else ''
    if nxt==this:nxt=''
    if nxt and any(r['role']=='grades' and r['term']==nxt for r in hist+rejected):
        raise ValueError('有效成绩包含指定下学期，请核对成绩和当前学期')
    def upcoming(v):return bool(nxt and v['role']=='selection' and v['term']==nxt)
    uncertain_next=set()
    if nxt and blocked:
        current_blocks=resolve_selection([dict(v) for v in hist if not upcoming(v)],[])[2]
        current_blocks.update(v['id'] for v in rejected if not upcoming(v))
        known={v['id'] for v in hist if (v['got'] or 0)>0}
        known.update(v['id'] for v in good if v['term']==this)
        uncertain_next=(blocked-current_blocks)&known
        blocked-=uncertain_next
    if any(x['role']=='selection' for x in hist) and not good:
        issues.append(['正选记录','未确认正选','本次正选原表未发现最终有效的课程，请核对当前学期和状态。'])
    if not groups:raise ValueError('没有可识别的有效正选或成绩，不能把材料不足当成 0 分。请核对状态、代码、学分和表头。')
    if any(not x['term'] for x in hist):issues.append(['学期缺失','范围待核','部分记录没有学期，不能自动判断在修或重修顺序。'])
    extras=cfg.get('missing',[])
    for k,n,c,m,why in extras:
        if k not in mapping:mapping[k]=[m,why,c,n]
        if k not in groups:groups[k].append(dict(id=k,name=n,credit=amount(c),got=None,term=semester,kind='',role='missing',ref=why,teacher='',section='',time='',module=''))
    def match(k,n,c,term=semester):
        if earned_only:return '', '仅统计有效成绩，未核对毕业模块。',False
        if k in blocked:return '', '源表内存在未解决的课程字段冲突',True
        if k in disputed:return '', '个人方案存在多项归属、不同学分或模块与要求不一致',True
        if k in mapping:
            info=mapping[k];m=norm(info[0])
            if not eligible(m) or not info[1].strip():return '', '映射缺乏出处或模块未列入个人要求',True
            check=(len(info)==3 and float(info[2])!=c) or (len(info)>3 and not same_record(k,info[3],n,term_lib.get(term,lib),c))
            if check:return '',info[1]+'，名称或学分不符',True
            return m,info[1],False
        library=term_lib.get(term,lib)
        found=catalog_match(k,n,c,library,norm)
        if found and eligible(found[0]):
            return found[0],(str(term)+' 学期专用库 ' if term in term_lib else '')+found[1],False
        if k in library:return '', '通识库未能唯一匹配代码、课名、学分和模块',True
        return '', f'本人计划和 {year} 级适用课程库中无对应记录，请核实 {term or "原"} 学期的课程归属',True
    rows=[];byname=collections.defaultdict(set);present_names=collections.defaultdict(set)
    today={k for k,ar in groups.items() if any(not upcoming(x) and x['role']!='missing' for x in ar)}
    for key,arr in groups.items():
        for x in arr:
            byname[namekey(x['name'])].add(key)
            if not upcoming(x):present_names[namekey(x['name'])].add(key)
    for k,arr in groups.items():
        sel=[x for x in arr if x['role']=='selection'];grades=[x for x in arr if x['role']=='grades']
        if any(x['got'] is None for x in grades):issues.append([arr[-1]['name'],'成绩字段不全','没有明确实得或通过证据，请核对原报表。'])
        passed=[x for x in grades if (x['got'] or 0)>0]
        if len({x['got'] for x in passed})>1:
            raise ValueError('同一课程有不同的已获学分，请先核对有效成绩，不能按粘贴顺序决定总分 '+k)
        latest=sel[-1] if sel else arr[-1]
        if cfg.get('study_term') and sel:
            latest=max(reversed(sel),key=lambda v:rank(v['term']) or (-1,-1)) if all(rank(v['term']) for v in sel) else latest
        g=min(passed,key=lambda v:rank(v['term']) or (100,0)) if passed else max(
            grades,key=lambda v:(rank(v['term']) or (-1,-1),v['got'] is not None),default=None)
        # A future repeat must not reclassify an already studied course.
        current_study,completed_term=study_evidence(this,sel,grades,k in blocked)
        protect=bool(nxt and (passed or current_study or completed_term))
        basis=[x for x in arr if not upcoming(x)] if protect else arr
        earlier=[x for x in basis if x['role']=='selection']
        anchor=max(reversed(earlier),key=lambda v:rank(v['term']) or (-1,-1)) if earlier else g or latest
        r=g or latest;got=g['got'] if g else None
        c=anchor['credit'] if protect else latest['credit'] if sel else r['credit']
        n=anchor['name'] if protect else latest['name'] if sel else r['name']
        basis_term=(g['term'] if passed and g['term'] else completed_term or
                    (this if current_study else anchor['term'] if protect else latest['term']))
        m,why,hold=match(k,n,c,basis_term)
        library=term_lib.get(basis_term,lib)
        applicable=library.get(k,[])
        library_match=catalog_match(k,n,c,library,norm)
        normalized=bool(library_match) and any(agreement(k,a['name'],nm)=='label' for a in basis for _,nm,_,_ in applicable)
        if normalized and m:why+='。已核对代码和课名主体，平台标注格式不同'
        if library_match and len(applicable)>1 and m:why+='。同码多条，已逐一核对课名'
        if k not in mapping and any(a['term'] in term_lib for a in basis):
            matches={match(k,n,c,x)[0] for x in {a['term'] for a in basis if a['term']}}
            if len(matches)>1:m,why,hold='','不同修读学期的课程库对应结果不一致，请核实适用学期',True
        kinds=[a['kind'] for a in arr if a['kind']]
        kind=kinds[0] if kinds else ''
        if k in cfg.get('pending',{}):
            hint,why=cfg['pending'][k][:2]
            if not m or not hint or norm(hint)!=m:m=''
            hold=True
        override=cfg.get('recognized',{}).get(k)
        if override:
            if not norm(override[0]) or not override[1].strip():raise ValueError('正式认定缺少证据 '+k)
            m,why=norm(override[0]),'教务认定 · '+override[1]
            hold=False
        elif k in fixes:
            info=fixes[k];new=norm(info[0])
            if not eligible(new):raise ValueError('补充模块未列入本人的毕业要求 '+k)
            if m and m!=new:raise ValueError('补充与已有归属不同，先核实教务再使用正式认定 '+k)
            if k in disputed or k in blocked or (k in mapping and (not m or (len(mapping[k])>2 and amount(mapping[k][2])!=c))) or k in separate_required:
                raise ValueError('补充与原始资料或个人计划存在冲突，先核实课程归属 '+k)
            if len(info)<4 or amount(info[2])!=c or namekey(info[3])!=namekey(n) or (len(info)>4 and info[4] and canonical_term(info[4])!=basis_term):
                raise ValueError('补充信息与本人课程名称、学分或学期不一致 '+k)
            if not m:
                m,why,hold=new,'学生补充 · '+(info[1].strip() or '本人说明')+'。原记录：'+why,False
        if m and not eligible(m):raise ValueError('模块不在要求内 '+m)
        # A screenshot can cover electives only. Keep explicit compulsory evidence
        # separate, without inferring a degree requirement from the student's sum.
        kinds_here=[a['kind'] for a in basis if a.get('kind')]
        proof=separate_required.get(k)
        matching_required=proof and proof[0]==(namekey(n),c)
        if (not m and not required_modules and (matching_required or (not proof and kinds_here))
                and all(compulsory(v) for v in kinds_here)
                and k not in blocked and k not in disputed and k not in mapping
                and k not in cfg.get('pending',{}) and not k.startswith('16')):
            m,why,hold='必修课',(proof[1] if proof else '原表')+'标注必修，仅统计。',False
        elif proof and not override and k not in fixes and k not in cfg.get('pending',{}):
            m,why,hold='','必修计划与课程信息或其他归属有冲突，请核实。',True
        if earned_only and not m:m='仅统计'
        names=present_names if protect else byname
        if any(a['credit']!=c or not same_record(k,a['name'],n,library,c) for a in basis) or len(names[namekey(n)])>1 or len({a['got'] for a in passed})>1:
            if not override:
                m='';hold=True;why+='。同码异名、同名异码或学分有差异，请核实。'
        if protect and any(upcoming(a) and (a['credit']!=c or namekey(a['name'])!=namekey(n) or
                (nxt in term_lib and k not in mapping and match(k,n,c,nxt)[0]!=m)) for a in sel):
            why+='。下期同码记录有差异，保留原修读依据，暂不另加分。'
            issues.append([n,'下期同码信息变化','请核对 '+nxt+' 学期的课程名、学分和适用目录。'])
        if k in uncertain_next:why+='。下期正选字段冲突，仅核对原记录。'
        external_catalog=bool(k.startswith('16') and library_match and library_match[0]==m)
        if not earned_only and k.startswith('16') and not override:
            hold=True;why=why.rstrip('。')+'。外校网课须核实共享上限与分配。'
        if not earned_only and k.startswith('15') and m and not hold and not override:
            why=why.rstrip('。')+'。校级慕课按对应模块核对，不与线下课重复抵扣。'
        if k.startswith('15') and not m:why=why.rstrip('。')+'。校级慕课需对应课程依据。'
        if got is not None and got>c:
            m='';hold=True;why+='。成绩与正选课面不一致，保留两表原数。'
        diff=None if earned_only or r['role']=='missing' else discrepancy(k,n,c,library,mapping.get(k))
        if diff:
            why=diff['note']+why
            issues.append([n,'学分差异',diff['note']])
        if not m:m=UNMARKED;hold=True
        alternatives=[]
        if m==UNMARKED and not earned_only:
            alternatives=suggestions(k,n,c,basis_term,library,mapping,norm)
            why=why.rstrip('。')+'。\n'+describe(alternatives)
        newer=bool(g and sel and latest['term'] and latest['term']!=g['term'] and latest['term'] in active and (not cfg.get('study_term') or not (rank(latest['term']) and rank(g['term'])) or rank(latest['term'])>rank(g['term'])))
        if newer and passed:issues.append([n,'重复选课',f"{g['term']} 已获 {got:g} 分，{latest['term']} 再次选中。同码只计一次，请核对重修目的。"])
        st='计划未修' if r['role']=='missing' else '已获分' if passed else '未通过' if got==0 and not newer else '待出分' if latest['term'] in active else '未核成绩'
        cap=cfg.get('recognized',{}).get(k,[]);allow=amount(cap[2]) if len(cap)>2 else c
        if allow>c:raise ValueError(k+' 认定值超过课面学分')
        if hold:issues.append([n,UNMARKED if m==UNMARKED else '认定待核',why])
        rows.append(dict(id=k,name=n,credit=c,got=got,term=r['term'],kind=kind,module=m,why=why,hold=hold,status=st,allow=allow,
            creditDifference=diff,alternatives=alternatives,evidenceTerm=basis_term,externalCatalog=external_catalog,normalized=normalized,
            pendingDecision=bool(k in cfg.get('pending',{}) and not override),
            _currentStudy=current_study,completedTerm=completed_term,
            ledger='两表都有' if sel and grades else '只见成绩' if grades else '只见正选' if sel else '计划条目',
            gradeRef=g['ref'] if g else '',selectionRef=latest['ref'] if sel else '',repeat=len(sel),ref=r['ref'],teacher=latest['teacher'],history='、'.join(a['term'] for a in sel),section=latest['section'],time=latest['time']))
    unmatched=set(fixes)-set(groups)-dropped
    if unmatched:raise ValueError('补充代码未见于本人资料 '+','.join(sorted(unmatched)))
    def pair_keys(items):
        return {tuple(sorted((str(a),str(b)))) for a,b in items if a!=b}
    # Screen offers with the offer term. Audit existing credits with their actual study terms.
    evidence={r['id']:r['evidenceTerm'] for r in rows if r['status'] not in ('未通过','计划未修')}
    if cfg.get('pair_file'):
        offer_pairs=audit_pairs=pair_keys(load(path(cfg['pair_file'])))
    else:
        offer_pairs=set() if earned_only else pair_keys(term_pairs(semester))
        audit_pairs=set()
        if not earned_only:
            for t in set(evidence.values()):
                audit_pairs.update((a,b) for a,b in pair_keys(term_pairs(t)) if t in (evidence.get(a),evidence.get(b)))
    pairs=sorted(offer_pairs)
    skip={k for k,ar in groups.items() if any(x['role']!='missing' for x in ar)}|set(cfg.get('exclude',[]))
    for a,b in sorted(audit_pairs):
        if a in evidence and b in evidence:
            retain={a,b}&today if nxt and len({a,b}&today)==1 else set()
            issues.append([a+' / '+b,'对应课查重','保留已有课程，下期对应课暂不另计。' if retain else '附件5列为对应课，确认允许同时计入前先挂起。'])
            for r in rows:
                if r['id'] in (a,b) and r['id'] not in retain and r['id'] not in cfg.get('recognized',{}):
                    r['hold']=True
                    r['linkHold']=True
                    r['why']=r['why'].rstrip('。')+'。校方列作对应课，先核实允许计入的课程。'
    for a,b in pairs:
        if a in groups and any(x['role']!='missing' for x in groups[a]):skip.add(b)
        if b in groups and any(x['role']!='missing' for x in groups[b]):skip.add(a)
    order=list(target)+sorted({r['module'] for r in rows if r['module'] not in target and r['module']!=UNMARKED})+[UNMARKED]
    rows.sort(key=lambda r:(order.index(r['module']),r['term'],r['id']))
    for r in rows:
        r['count']=min(r['allow'],r['got'] or 0) if not r['hold'] else 0
        r['future']=r['allow'] if r['status']=='待出分' and not r['hold'] else 0
        r['possible']=min(r['allow'],r['got'] if r['got'] is not None and r['status']!='待出分' else r['credit']) if r['module']!=UNMARKED and r['hold'] and r['status']!='未通过' else 0
        r['usable']=r['count'] if r['status']=='已获分' else (r['allow'] if r['repeat'] and not r['hold'] and r['status']!='未通过' else 0)
    summary=[]
    for m,x in target.items():
        a=[r for r in rows if r['module']==m]
        got,wait,doubt=[total(r[q] for r in a) for q in ('count','future','possible')]
        selected=[r for r in a if r['repeat']]
        raw=total(r['credit'] for r in selected)
        usable=total(r['usable'] for r in a)
        summary.append(dict(module=m,target=x,enrolled=raw,num=len(selected),required=m in required_modules,usable=usable,planGap=max(0,round(x-usable,6)),now=got,future=wait,possible=doubt,gap=max(0,round(x-got,6)),after=max(0,round(x-got-wait,6)),label=labels[m],ref=refs[m],tip=notes.get(m,'')))
    study=split_periods(cfg,rows,good,hist,summary,issues,blocked)
    selected=[r for r in rows if r['repeat']]
    enrollment=dict(credits=total(r['credit'] for r in selected),codes=len(selected),records=sum(r['repeat'] for r in selected))
    unknown=[r for r in rows if r['module']==UNMARKED]
    unresolved=bool(rejected or operation_counts.get('状态待核') or blocked or ambiguous) or any(r['status'] not in ('未通过','计划未修') for r in unknown)
    unmarked=dict(num=len(unknown),credits=sum(r['credit'] for r in unknown),codes=sum(1 for r in unknown if r['repeat']),
        enrolled=sum(r['credit'] for r in unknown if r['repeat']),earned=sum(r['got'] or 0 for r in unknown),unresolved=unresolved)
    extra=[r for r in rows if r['module'] not in target and r['module']!=UNMARKED]
    extra_enrolled=total(r['credit'] for r in extra if r['repeat'])
    assert abs(sum(x['enrolled'] for x in summary)+extra_enrolled+unmarked['enrolled']-enrollment['credits'])<1e-6
    earned_total=total(r['got'] or 0 for r in rows)
    ledger=reconcile(rows,hist)
    if abs(sum(x['earned'] for x in ledger)-earned_total)>1e-6:raise ValueError('正选、成绩交叉核算未通过')
    if abs(sum(r['enrolled'] for r in ledger)-enrollment['credits'])>1e-6:raise ValueError('正选总数与对照不一致')
    if 'grade_total' in cfg and abs(earned_total-cfg['grade_total'])>0.001:raise ValueError('有效成绩合计不符，请检查跨页、重修和范围')
    valid=sum(r['status']=='已获分' for r in rows)
    if 'grade_count' in cfg and valid!=cfg['grade_count']:raise ValueError('有效成绩门数不符')
    grade_seen=any(x['role']=='grades' and x['got'] is not None for x in hist)
    if not grade_seen:issues.insert(0,['缺少有效成绩','材料不足','缺少“获得学分”记录，只统计已选课程，实际拿到的学分待核实。'])
    current=[x for x in good if semester and x['term']==semester]
    limit=amount(cfg['external_cap']) if cfg.get('external_cap') is not None else None
    budget=total(r['usable'] for r in rows if r['id'].startswith('16'))
    if limit is not None and budget>limit+1e-6:
        raise ValueError('外校网课明确认定额与正选预计计入之和超过共享上限，请先核实分配。')
    required_ids.update(k for k,v in mapping.items() if norm(v[0]) in required_modules or compulsory(v[0]))
    skip.update(required_ids)
    skip.update(r['id'] for r in rejected if r['id'])
    data=[]
    if not checking and semester and campus and any(not x['required'] and x['planGap'] for x in summary):
        if cfg.get('schedule_term') and canonical_term(cfg['schedule_term'])!=semester:
            issues.append(['排课','课表学期不符','没有使用其他学期的班次，请核实课表文件与学期。'])
        elif cfg.get('schedule'):
            try:data=list(schedule(path(cfg['schedule']),semester))
            except ValueError as error:
                issues.append(['排课','课表未采用',str(error)])
                data=[]
        elif semester=='262':data=load(REF/'262.json')
    doubtful=any(r['role']=='selection' and r['term'] in ('',semester) for r in rejected)
    doubtful=doubtful or bool(uncertain_next) or any(term==semester for term,k in ambiguous)
    doubtful=doubtful or any(not r['term'] or r['id'] in blocked for r in good if r['term'] in ('',semester))
    candidates,options,conflicts,screening=([],[],[],{}) if checking else screen(data,summary=summary,current=current,skip=skip,byname=byname,match=match,
        compulsory=compulsory,pairs=pairs,issues=issues,semester=semester,campus=campus,unresolved=unresolved,
        enrollment_known=bool(good),confirmed_empty=cfg.get('current_empty') is True,uncertain_events=doubtful,
        async_ids=set(map(str,many('async_ids'))))
    if unknown:
        issues.insert(0,[f"未标记 {len(unknown)} 门",'建议核实教务','课程保留在原始总量，暂不分配给模块。核对本人年级及修读学期，提供课程代码、确认的模块及依据后重算。'])
    questions=[]
    if unknown and not earned_only:
        questions.append(f'我是 {year} 级{major}学生。请问以下课程按我的培养方案分别归入哪个毕业模块，各能计多少学分？')
        for r in unknown:
            questions.append(f"{r['term']} 学期　{r['id']}　{r['name']}　{r['credit']:g} 学分")
    web=[r for r in rows if r['hold'] and r['id'].startswith('16') and r['repeat'] and r['module']!=UNMARKED and r['status']!='未通过']
    if web:
        questions.append(f"我是 {year} 级{major}学生。以下 {len(web)} 门外校网课是否共用学分上限？共可计多少学分，如何在模块间分配？")
        for r in web:
            questions.append(f"{r['term']} 学期　{r['id']}　{r['name']}　{r['credit']:g} 学分　课程库列为{r['module']}")
    if len(good) and not semester and not checking:
        issues.append(['目标学期未指定','仅作统计','未核实学期，不能筛选当期课程与时间。'])
    progress(cfg,base,mode,study,rows,hist,summary,grade_seen,issues,unresolved,rejected)
    estimate,source,inferred=reference_cap(cfg,rows,limit)
    study['shared']=shared_limit(rows,summary,estimate,budget,grade_seen)
    append_statistics(summary,extra,required_modules)
    if study['shared']:
        study['shared'].update(basis=source,automatic=inferred)
        issues.append(['外校网课','额度测算',study['shared']['note']])
    audit=dict(mode=mode,statsOnly=stats_only,scheduleSource=Path(cfg['schedule']).name if cfg.get('schedule') and data else '262.json' if data else '',study=study,questions=questions,ledger=ledger,gradeSeen=grade_seen,operations=operation_counts,screening=screening,
        rejected=rejected,conflicts=conflicts,externalUsed=budget,profile=f'{year}级 {major}   {campus}   {semester}',scope=cfg.get('scope','已提供的毕业要求'),semester=semester,
        summary=summary,enrollment=enrollment,rows=rows,history=hist,valid=valid,total=earned_total,issues=issues+cfg.get('alerts',[]),unmarked=unmarked,year=year,major=major,
        official=cfg.get('official',[]),asof=cfg.get('asof',''),sources=cfg.get('sources',[]),current=current,
        candidates=candidates,options=options,coverage=cfg.get('coverage','成绩覆盖范围待核'),limit=limit,advice=cfg.get('advice',[]))
    audit['creditDifferences']=[r['id'] for r in rows if r['creditDifference']]
    if audit['creditDifferences']:
        audit['creditNotice']=f"学分差异　{len(audit['creditDifferences'])} 门与参考资料不一致，按教务课面统计，实得看「获得学分」。详见课程明细。"
    if not earned_only:audit['referenceNotice']=NOTICE
    if earned_only:
        audit['earnedOnly']=True
        audit['profile']='主修有效成绩'
    audit['overview']=explain(audit,cfg.get('focus','audit'))
    return audit

def write_reports(data,out,*,excel=False,html=False):
    # Exclusive reservation also protects two simultaneous runs in an empty folder.
    out.mkdir(parents=True,exist_ok=True)
    lock=out/'.jxufe-running'
    lock.touch(exist_ok=False)
    try:
        if any(f!=lock for f in out.iterdir()):
            raise ValueError('输出目录已有内容，换一个新目录以免混入其他报告。')
        if excel:
            from excel_export import export
            route=export(data,out/'report.xlsx')
        s=json.dumps(data,ensure_ascii=False,allow_nan=False)
        with (out/'audit.json').open('x',encoding='utf8') as f:f.write(s)
        if html:
            from base64 import b64encode
            tpl=(ROOT/'assets'/'report.html').read_text('utf8')
            art=ROOT/'assets/readme/graduation.webp'
            # Optional artwork should never block a student's report.
            portrait=''
            if art.is_file():
                portrait='<img alt="" width="490" height="392" src="data:image/webp;base64,'+b64encode(art.read_bytes()).decode('ascii')+'">'
            tpl=tpl.replace('__GRADUATION__',portrait)
            with (out/'学分明细.html').open('x',encoding='utf8') as f:
                f.write(tpl.replace('___AUDIT___',s.replace('<',r'\u003c')))
    finally:
        lock.unlink(missing_ok=True)
    if excel:print('已生成并重开核对双页 Excel（'+route+'）',out/'report.xlsx')

def main():
    p=argparse.ArgumentParser();p.add_argument('config',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--html',action='store_true')
    p.add_argument('--mode',choices=['auto','check','compare'],help='自动选择、当前自查或进度对比')
    p.add_argument('--focus',choices=['direction','audit'],help='选课参考或学分核对，独立于统计学期范围')
    p.add_argument('--baseline-grades',type=Path,help='同一学生上一次的完整有效成绩表')
    p.add_argument('--baseline-report',type=Path,help='同一学生上次导出的双页 Excel')
    p.add_argument('--excel',action='store_true',help='直接生成并校验双页 report.xlsx，支持仅有 Python 的环境')
    a=p.parse_args()
    if a.out.resolve().is_relative_to(ROOT):
        p.error('请把学生报告输出到技能目录之外的私有工作目录')
    if a.out.exists() and (not a.out.is_dir() or any(a.out.iterdir())):
        p.error('输出目录已有文件。请用新的空目录，避免混入上次报告。')
    try:
        cfg=load(a.config)
        if a.mode:cfg['mode']=a.mode
        if a.focus:cfg['focus']=a.focus
        if a.baseline_grades:cfg['baseline_grades']=str(a.baseline_grades.resolve())
        if a.baseline_report:cfg['baseline_report']=str(a.baseline_report.resolve())
        data=build(cfg,a.config.resolve().parent)
    except (ValueError,FileNotFoundError,KeyError) as exc:
        p.error('未生成新报告，原输出可能属于之前的运行。请核实材料。 '+str(exc))
    try:
        write_reports(data,a.out,excel=a.excel,html=a.html)
    except (ValueError,OSError,KeyError,subprocess.TimeoutExpired) as exc:
        p.error('报告未完成，请勿交付旧文件。'+str(exc))
    if data.get('referenceNotice'):print(data['referenceNotice'])
    if data.get('creditNotice'):print(data['creditNotice'])
    if data['study']['shared']:
        shared=data['study']['shared']
        print(shared['breakdown'],shared['note'],shared['basis'])
    if data['statsOnly']:print('未提供毕业要求。仅统计已有课程，不判断达标、差额或补选。')
    for key in ('title','totals','counts','message'):
        if data['overview'][key]:print(data['overview'][key])
    print(data['valid'],data['total'],len(data['rows']),len(data['candidates']))
    print(UNMARKED,data['unmarked'])
    print('模块 要求 已获计入 在学或待分 当前还差 状态' if data['mode']=='check' else '模块 要求 此前 新增 已学 下期新增 预计差额 状态')
    for m in data['summary']:
        values=[m['now'] if data['gradeSeen'] else '待查',m['pendingCredits'] if m['pendingCredits'] is not None else '—',m['gap'] if data['gradeSeen'] else '待查'] if data['mode']=='check' else [m['before'],m['added'],m['studied'],m['newNext'] if data['study']['available'] else '—',m['forecast'] if m['forecast'] is not None else '待核']
        if m.get('noTarget'):values[-1]='—'
        print(m['module'],m['target'] if m['target'] is not None else '未提供',*values,m['displayState'])
if __name__=='__main__': main()

"""Selection planning and timetable evidence. No enrollment actions."""
import collections
import itertools
import re
from timing import decode, times, first_meeting
from ingest import amount, namekey

def combination_choices(gaps,candidates,conditional,links,issues,current_verified):
    result=[]
    for module,gap in gaps.items():
        available=[x for x in candidates if x['module']==module]
        pool=[x for x in available if x['state']!='时间待核']
        if not pool:continue
        # Keep different courses represented even when the first one has dozens of sections.
        def distribute():
            byid=collections.defaultdict(list)
            for r in pool:byid[r['id']].append(r)
            for group in itertools.zip_longest(*byid.values()):
                yield from (r for r in group if r is not None)
        trimmed=list(itertools.islice(distribute(),80))
        if len(pool)>len(trimmed):
            issues.append([module,'组合范围',f'有 {len(pool)} 个排课候选，优先跨课程取 80 个试排。其余可在备选班次筛选。'])
        def conflict(left,right):
            return (left['id']==right['id'] or namekey(left['name'])==namekey(right['name']) or
                    right['id'] in links[left['id']] or bool(times(left['time'])&times(right['time'])))
        def score(pick):
            total=round(sum(x['credit'] for x in pick),6)
            weekdays={day for x in pick for _,day,_ in times(x['time'])}
            return total,len(weekdays),tuple((x['id'],x['section']) for x in pick)
        choices=[]
        for size in (1,2,3):
            if sum(sorted((x['credit'] for x in trimmed),reverse=True)[:size])+1e-7<gap:continue
            for pick in itertools.combinations(trimmed,size):
                if sum(x['credit'] for x in pick)+1e-7<gap:continue
                if any(conflict(a,b) for a,b in itertools.combinations(pick,2)):continue
                choices.append(pick)
            if choices:break
        choices.sort(key=score)
        if not choices:
            issues.append([module,'未找到足额组合','本轮每组最多 3 门，已列出可核实的单门班次。不能据此认定没有课可选。'])
            continue
        # Prefer a different course set over two nearly identical section variants.
        picks=[choices[0]]
        first={a['id'] for a in picks[0]}
        if len(choices)>1:
            picks.append(next((p for p in choices[1:] if {a['id'] for a in p}!=first),choices[1]))
        for j,pick in enumerate(picks):
            if not current_verified:label='需核课表' if not j else '备选待核'
            elif module in conditional:label='核实后备选' if not j else '核实后替代'
            else:label='优先方案' if not j else '替代方案'
            lines=[a['name']+'  '+a['section']+'班  '+a['time'] for a in pick]
            result.append([module,label,gap,score(pick)[0],'\n'.join(lines)])
    return result

def screen(data,*,summary,current,skip,byname,match,compulsory,pairs,issues,semester,campus,unresolved,
           enrollment_known,confirmed_empty,uncertain_events,async_ids):
    links=collections.defaultdict(set)
    for a,b in pairs:links[a].add(b);links[b].add(a)
    excluded=[]
    slots_held=[]
    # Only the school's documented external asynchronous format, or explicitly verified ids.
    incomplete=uncertain_events
    for x in current:
        slots,complete,_=decode(x['time'])
        async_ok=(x['id'] in async_ids or (semester=='262' and x['id'].startswith('16'))) and not slots
        if not complete and not async_ok:
            incomplete=True
            issues.append([x['name'],'正选时间待核','个人课表时间不完整。仍排除已知冲突，其他班次保留时间待核提示。'])
        x['timeCheck']='校方未排固定时段' if async_ok else '已解析' if complete else '时间待核'
        for other,used in slots_held:
            clash=used & slots
            if other['id']!=x['id'] and clash:
                issues.append([x['name']+' / '+other['name'],'时间冲突',first_meeting(clash)+' 等时段重叠，请核对实际个人课表。'])
        slots_held.append((x,slots))
    gaps={x['module']:x['planGap'] for x in summary if not x['required'] and x['planGap']>1e-7}
    conditional={x['module'] for x in summary if unresolved or x['possible']>0}
    ready=bool(current or confirmed_empty) and not incomplete
    if not enrollment_known and not confirmed_empty and gaps:
        issues.append(['缺正选','未推荐班次','仅凭成绩不能判断当期已选课程。请补充正选记录后再排课。'])
        return [],[],[],{}
    if not gaps:return [],[],[],{}
    if not campus or not semester:
        issues.append(['排课','材料不足','缺少校区或计划学期，暂不推荐班次。'])
        return [],[],[],{}
    if not data:
        issues.append(['排课','缺适用课表',f'没有 {semester} 学期的适用课表，未沿用其他学期班次。'])
        return [],[],[],{}
    if not current and not confirmed_empty:
        issues.append([semester,'当期课表未确认','未读到当期正选，班次只供参考。确认当前确实没有排课后可按空课表重算。'])
    candidates=[]
    blocked=set(skip)
    order={x['module']:i for i,x in enumerate(summary)}
    stats=collections.Counter()
    used={}
    # One teaching section may occupy several rows. A clash in any meeting blocks the section.
    meetings=collections.defaultdict(dict)
    for i,full,v,no,teacher,time,place,cat,cl in data:
        code=re.match(r'^[\[【]([\w-]+)[\]】]',full.strip())
        if code and no and place.strip()==campus:
            meetings[code[1],str(no)][time or '时间待定']=None
    for i,full,v,no,teacher,time,place,cat,cl in data:
        stats['课表总行数']+=1
        code=re.match(r'^[\[【]([\w-]+)[\]】]\s*(.+)',full.strip())
        if not code:stats['代码异常']+=1;continue
        if place.strip()!=campus:stats['其他校区']+=1;continue
        k,n=code.groups()
        if compulsory(cat):stats['学校安排']+=1;continue
        try:c=amount(v)
        except ValueError:stats['课面缺失']+=1;continue
        m,ref,hold=match(k,n,c)
        if hold or m not in gaps or c<=0:stats['非待补模块或归属待核']+=1;continue
        if k.startswith('16'):stats['外校额度需单核']+=1;continue
        if k in blocked or byname.get(namekey(n),set())&blocked:
            stats['已选、等价或已排除']+=1;continue
        if no and (k,str(no)) in meetings:time='，'.join(meetings[k,str(no)])
        slots,complete,blocks=decode(time)
        clashes=[(x,held&slots) for x,held in slots_held if held&slots]
        if clashes:
            stats['已知时间冲突']+=1
            detail='，'.join(x['name']+'（'+first_meeting(hours)+'）' for x,hours in clashes)
            excluded.append([m,n,k,str(no),c,time,detail,str(i)])
            continue
        state='时间待核' if not complete or incomplete or not no else '未见冲突' if ready else '未导入个人课表'
        identifier=(k,str(no)) if no else (k,time,teacher)
        if identifier in used:
            prev=used[identifier]
            if prev['time']!=time or prev['credit']!=c or namekey(prev['name'])!=namekey(n):
                prev['state']='时间待核'
                issues.append([n,'同班多条课表',f"班号 {no} 的时间、学分或名称不同，请查课表第 {prev['src']}、{i} 行。"])
            stats['重叠课表行']+=1
            continue
        entry=dict(id=k,name=n,credit=c,module=m,section=str(no),time=time,teacher=teacher,campus=place,src=i,
                   why=ref,state=state,classes=cl[:150],blocks=blocks,links=sorted(links[k]),namekey=namekey(n))
        used[identifier]=entry
        candidates.append(entry)
    stats['可查候选']=len(candidates)
    if stats['课表总行数']==stats['其他校区']:issues.append([campus,'校区不一致','课表中没有该校区，核实校区全名、开课范围和学期。'])
    if stats['代码异常'] or stats['课面缺失']:issues.append([semester,'排课字段不完整',f"有 {stats['代码异常']} 条课程代码不明，{stats['课面缺失']} 条课面缺失。未纳入班次。"])
    candidates.sort(key=lambda a:(order[a['module']],a['state']=='时间待核',abs(gaps[a['module']]-a['credit']),a['id'],a['section']))
    options=combination_choices(gaps,candidates,conditional,links,issues,ready)
    for m in gaps:
        pool=[x for x in candidates if x['module']==m]
        clashed=sum(x[0]==m for x in excluded)
        if not pool:
            issues.append([m,'未找到匹配班次',f'本次课表中有 {clashed} 个班次与已选课冲突，其他班次未同时满足校区、归属及查重条件。请核实当期开课。'])
        elif all(x['state']=='时间待核' for x in pool):
            issues.append([m,'仅有时间待核班次','核实上课时间及班号后再组合，未当作无冲突。'])
    return candidates,options,excluded,dict(stats)

"""Apply positive and cancellation events in source order. Keep provenance on every input row."""
from collections import Counter
import re
from ingest import namekey

YES = {'','选中','已选','正选','正选在学','已选中','已选/免听','选课成功','已选课','已确认','已正选','已选成功','选课成功(正选)'}
CANCEL = {'已退选','退选','被取消','取消','已取消','已退','退课','已退课','退选成功','已撤销','已取消选课','取消选课'}
NEGATIVE = {'未选中','未选','落选','选课失败','未中签','未选上'}
def clean_status(s):
    return re.sub(r'\s+', '', s).replace('（','(').replace('）',')')

def resolve_selection(history,issues):
    """Never let a failed bid void a different section or a cancellation void an earlier term."""
    live={}
    blocked=set()
    ambiguity=set()
    for row in history:
        if row['role']!='selection':
            row['decision']='成绩记录'
            continue
        t,k,no=row['term'],row['id'],row['section'].strip()
        code=(t,k)
        key=(t,k,no)
        status=clean_status(row['status'])
        if status in NEGATIVE:
            row['decision']='未选中'
            continue
        if status in CANCEL:
            row['decision']='退选记录'
            if not t:
                issues.append([row['name'],'退选学期缺失','未自动撤销其他学期的正选。请核对 '+row['ref']])
                blocked.add(k)
                continue
            matches=[z for z in live if z[:2]==code]
            if key in live:matches=[key]
            elif no and (t,k,'') not in live:matches=[]
            elif no:matches=[(t,k,'')]
            if len(matches)>1:
                issues.append([row['name'],'退选班号缺失',f'{t} 学期同码多班，无法判定退选班次。该学期相关记录先不计，排课仍需确认。'])
                ambiguity.add(code)
                blocked.add(k)
            for old in matches:
                prior,_=live.pop(old)
                prior['decision']='退选待核' if len(matches)>1 else '已撤销'
            continue
        if status not in YES:
            row['decision']='状态待核'
            issues.append([row['name'],'选中状态未确认',row['ref']+' 显示“'+row['status']+'”，保留原记录，未计入正选。'])
            continue
        # A row copied from two pages has the same key. Different class codes can be legitimate.
        if key in live:
            before,prev=live.pop(key)
            if (namekey(prev['name']),prev['credit'])!=(namekey(row['name']),row['credit']):
                blocked.add(k)
                issues.append([row['name'],'同班数据不一致','同一选课的课程名称或学分不一致。按末行保留课面，归属待确认。'])
            before['decision']='重复或已更新'
            current=dict(row)
            for field in ('teacher','kind','time','study'):
                current[field]=current[field] or prev[field]
            # A timetable can store two meetings as separate lines under one class code.
            if prev['time'] and row['time'] and prev['time']!=row['time']:
                current['time']='，'.join(dict.fromkeys(prev['time'].split('，')+[row['time']]))
                issues.append([row['name'],'同班多段时间',f'{t} 学期同班记录有不同上课时段。为避免漏查冲突，将时段合并核对。'])
        else:
            current=dict(row)
        row['decision']='有效正选'
        current['decision']='有效正选'
        live[key]=(row,current)
    effective=[x[1] for x in live.values()]
    stats=Counter(r['decision'] for r in history if r['role']=='selection')
    if stats['重复或已更新'] or stats['已撤销']:
        issues.append(['正选操作核对','历史保留',f"已合并 {stats['重复或已更新']} 条同班重复或更新记录，撤销 {stats['已撤销']} 条后续退选记录。见修读记录。"])
    return effective,dict(stats),blocked,ambiguity

def reconcile(rows,history):
    """Disjoint reconciliation of unique enrollment and transcript figures, including failed attempts."""
    names=['两表都有','只见正选','只见成绩']
    result=[]
    for title in names:
        group=[x for x in rows if x.get('ledger')==title]
        result.append(dict(label=title,codes=len(group),enrolled=round(sum(x['credit'] for x in group if x['repeat']),6),
                           earned=round(sum(x['got'] or 0 for x in group),6),passed=sum(x['status']=='已获分' for x in group)))
    return result

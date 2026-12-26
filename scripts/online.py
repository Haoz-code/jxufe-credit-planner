"""Versioned online course evidence. Suggestions never grant credit."""
from difflib import SequenceMatcher
from pathlib import Path
import re
import unicodedata
from ingest import load, namekey, amount

RULES = load(Path(__file__).resolve().parents[1]/'references'/'online-rules.json')
TERMS = RULES['terms']
NOTICE = '当前知识库仅供参考。未完全匹配的课程不自动抵扣，具体归属与可计学分请联系学校教务处核实。'
TAGS = {
    '慕课': ('mooc','校级慕课','慕课','校级mooc','中国大学mooc'),
    '尔雅': ('尔雅网络课程','尔雅网课','超星尔雅网络课程','超星尔雅','尔雅','尔雅课程'),
    '智慧树': ('智慧树网络课程','智慧树网课','智慧树','智慧树课程'),
}
def title(name):
    """Only strip a whole delivery label, never a course level or a subtitle."""
    s=namekey(unicodedata.normalize('NFKC',name)).replace('【','[').replace('】',']')
    for tag, names in TAGS.items():
        for word in names:
            for left,right in [('(',')'),('[',']')]:
                marker=left+word+right
                if len(s)>len(marker) and s.lower().endswith(marker):
                    return s[:-len(marker)],tag
                if len(s)>len(marker) and s.lower().startswith(marker):
                    return s[len(marker):],tag
    if s.lower().endswith('mooc') and len(s)>4:
        return s[:-4].rstrip('-—'),'慕课'
    return s,''


def agreement(code, source, official):
    """Compare titles *after* an exact code match, using an authoritative platform."""
    if namekey(source)==namekey(official):
        return 'exact'
    a,platform=title(source)
    b,expected=title(official)
    if a!=b or not a:
        return ''
    if platform and expected and platform!=expected:
        return ''
    if expected in ('尔雅','智慧树') and code.startswith('16'):
        return 'label'
    if (expected=='慕课' or (code.startswith('15') and platform=='慕课')) and not code.startswith('16'):
        return 'label'
    return ''


def same_record(code, a, b, library, credit):
    if namekey(a)==namekey(b):
        return True
    return any(agreement(code,a,n) and agreement(code,b,n)
               for _,n,c,_ in library.get(code,()))

def catalog_match(code,name,credit,library,normalize):
    """Match identity, never use a catalog amount to break ties or replace portal credit."""
    if not name or credit is None or credit<=0:return None
    entries=[e for e in library.get(code,()) if agreement(code,name,e[1])]
    if not entries:return None
    modules={normalize(m) for m,_,_,_ in entries}
    if len(modules)!=1:return None
    return modules.pop(),entries[0][3]


def discrepancy(code,name,credit,library,plan=None):
    """Return both values for the exact course only. No arithmetic uses the reference."""
    refs=sorted({v for _,nm,v,_ in library.get(code,()) if agreement(code,name,nm)})
    different={}
    if refs and refs!=[credit]:different['课程库']=refs
    if plan and len(plan)>3 and same_record(code,name,plan[3],library,credit):
        v=amount(plan[2])
        if v!=credit:different['教学计划']=[v]
    if not different:return None
    text='，'.join(k+' '+' / '.join(f'{n:g}' for n in vs)+' 分' for k,vs in different.items())
    return dict(portal=credit,reference=different,note=f'学分差异｜{text}，课面按教务 {credit:g} 分。')


def term_pairs(term):
    return [tuple(c[0] for c in entry['courses']) for entry in TERMS.get(term,{}).get('pairs',[])]


def pair_suggestions(code, semester, mapping, library, normalize, name='', credit=None):
    for item in TERMS.get(semester,{}).get('pairs',[]):
        pair=item['courses']
        if code not in (pair[0][0],pair[1][0]):
            continue
        own=int(code==pair[1][0])
        _,expected,unit=pair[own]
        other,n,c=pair[1-own]
        reason=[]
        if name and not agreement(code,name,expected):reason.append('清单课名不同')
        if credit is not None and credit!=unit:reason.append('清单学分不同')
        if c!=unit:reason.append('两课分值不同')
        reason.append('对应课，不能自动替代')
        options={normalize(m) for m,nm,unit,_ in library.get(other,()) if unit==c and namekey(n)==namekey(nm)}
        info=mapping.get(other)
        if info and len(info)>3 and info[1] and info[2]==c and namekey(info[3])==namekey(n):
            options={normalize(info[0])}
        yield dict(code=other, name=n, credit=c, module='或'.join(sorted(options)) or '模块待查',
                   source=f'{semester} 对应清单第 {item["rows"][0]} 项',reason='、'.join(reason))


def similarity(s,t):
    if s==t:return 1.0
    if min(len(s),len(t))<3 or max(len(s),len(t))>96:return 0
    if re.split('[—–:：-]',s)[0]==t or re.split('[—–:：-]',t)[0]==s:
        return .95
    if abs(len(s)-len(t))>max(len(s),len(t))*.36:return 0
    return SequenceMatcher(None,s,t,autojunk=False).ratio()


def plan_entries(mapping):
    for key,v in mapping.items():
        if len(v)<4 or not v[1] or not v[3]:continue
        try:c=amount(v[2])
        except ValueError:continue
        yield key,[(v[0],v[3],c,'本人教学计划 · '+v[1])]


def suggestions(code,name,credit,semester,library,mapping,normalize):
    """Only the applicable catalog is searched. Exact identifiers outrank title clues."""
    proposed=list(pair_suggestions(code,semester,mapping,library,normalize,name,credit))
    stem,platform=title(name)
    ranked=[]
    for key,entries in [*plan_entries(mapping),*library.items()]:
        for mod,n,c,source in entries:
            other,tag=title(n)
            score=1.0 if code==key else similarity(stem,other)
            if score<.80:continue
            diff=[]
            if not code:diff.append('代码待补')
            elif key!=code:diff.append('异码')
            if credit is None:diff.append('学分待补')
            elif credit!=c:diff.append('学分不同')
            if tag and platform and tag!=platform:diff.append('平台冲突')
            elif stem!=other:diff.append('课名不同' if code==key else '近名')
            elif tag!=platform:diff.append('授课标注不同')
            reason='、'.join(diff) or '存在冲突，需核实'
            ranked.append(((key==code,score,c==credit),dict(code=key,name=n,credit=c,module=normalize(mod),
                         source=source,reason=reason)))
    seen=set()
    out=[]
    for item in proposed+[v for k,v in sorted(ranked,key=lambda x:x[0],reverse=True)]:
        key=(item['code'],item['module'],item['credit'],item['name'])
        if key in seen:continue
        out.append(item);seen.add(key)
        if len(out)==3:break
    return out


def describe(items):
    if not items:return '未完全匹配，暂无可靠候选。'
    parts=[]
    for v in items:
        name=v['name']
        if len(name)>24:name=name[:23]+'…'
        row=re.search(r'第\s*(\d+)\s*行',v['source'])
        src='本人教学计划' if v['source'].startswith('本人教学计划') else ('库第'+row[1]+'行') if row else v['source'][:22]
        parts.append(f"{name} [{v['code']}] {v['credit']:g} 分 · {v['module']}（{v['reason']}，{src}）")
    return '未完全匹配，仅供参考\n'+'\n'.join(parts)


def reference_cap(cfg,rows,limit):
    """No assumed cap for unknown terms. Limit applies to the whole pool, once."""
    if 'external_cap' in cfg:
        return limit,str(cfg.get('external_cap_basis','')).strip(),False
    active=[r for r in rows if r['id'].startswith('16') and r['status'] not in ('计划未修','未通过')]
    if not active:return None,'',False
    terms={r['evidenceTerm'] for r in active}
    if not terms.issubset(TERMS) or not all(r.get('externalCatalog') for r in active):
        return None,'',False
    vals={TERMS[t]['external_cap'] for t in terms}
    if len(vals)!=1:return None,'',False
    return vals.pop(),'、'.join(sorted(terms))+' 学期附件 3 第五部分第 3 条，仅作共享上限测算',True

"""Compile the public course directory. Only catalog fields and verified campus names enter the browser."""
import json,re
from base64 import b64encode
from collections import defaultdict
from datetime import datetime,timedelta,timezone
from pathlib import Path
from ingest import load,sheets,catalog,cohort_title
from online import RULES,title,agreement
from plan import ROOT,REF,norm

CAMPUSES=('蛟桥园','麦庐园','枫林园')
DAYS='一二三四五六日'
BEIJING=timezone(timedelta(hours=8))

def latest_entry(instant=None):
    """Newest selectable September intake in China, independent of device timezone."""
    now=(instant or datetime.now(BEIJING)).astimezone(BEIJING)
    return now.year-int(now.month<9)

def source_years(tables):
    """Use the sheet's declared entry years, not the workbook revision date."""
    groups={}
    labels={}
    for label,rows in tables:
        title=label+' '+''.join(map(str,rows[0] if rows else []))
        if '各年级' in title or '所有年级' in title:
            labels[label]='E'
            continue
        years=[y for y in range(2000,2100) if cohort_title(title,y)]
        if not years:continue
        if any(set(years).intersection(v) for v in groups.values()):
            raise ValueError('Overlapping entry years in the campus catalog')
        key={2021:'A',2024:'B'}.get(years[0],'Y'+str(years[0]))
        groups[key]=years
        labels[label]=key
    if not groups:raise ValueError('Missing campus catalog entry years')
    return groups,labels

def cohort_rule(groups,year):
    """A later intake can browse by reference only. Never use this in a personal audit."""
    if year is None:return '',None
    end=latest_entry()
    if year>end:raise ValueError(f'该年级尚未入学。当前最晚可查 {end} 级，每年 9 月 1 日更新。')
    known={y:key for key,years in groups.items() for y in years}
    if year in known:return known[year],None
    last=max(known)
    return (known[last],last) if year>last else ('E',None)

def year_label(years):
    """Merge adjacent intakes without filling gaps in the evidence."""
    ranges=[]
    for y in sorted(set(years)):
        if ranges and y==ranges[-1][1]+1:ranges[-1][1]=y
        else:ranges.append([y,y])
    return '、'.join(str(a) if a==b else f'{a}–{b}' for a,b in ranges)+' 级' if ranges else ''

def display_years(groups,scopes):
    """Browsing labels only. Keep original group keys for source citations and audits."""
    if 'E' in scopes:return '各年级'
    first=min(map(min,groups.values()))
    return year_label(y for y in range(first,latest_entry()+1) if cohort_rule(groups,y)[0] in scopes)

def directory():
    html=(ROOT/'docs/index.html').read_text('utf8')
    return json.loads(html.split('<script type="application/json" id="data">',1)[1].split('</script>',1)[0])

def campus_name(value):
    text=value.strip().removesuffix('校区')
    return next((name for name in CAMPUSES if text in (name,name[:-1])), '')

def schedule_title(code,source,listed):
    # Punctuation varies between the catalog and schedule. Never relax the code check.
    return agreement(code,source.replace('：',':'),listed.replace('：',':'))

def offerings(rows):
    """Only export reviewed fields from the public elective schedule, never rooms or people."""
    groups={}
    for pos,_,_,number,_,when,where,kind,_ in rows:
        if kind.strip()!='任选课/公共课':continue
        campus=campus_name(where)
        number=number.strip()
        if not re.fullmatch(r'\d{1,4}',number) or not isinstance(pos,int):continue
        item=groups.setdefault((campus,number),dict(site=campus,no=number,times=[],lines=[]))
        if pos not in item['lines']:item['lines'].append(pos)
        for slot in re.split('[,，;；]',when):
            # The private timetable can include the room after the closing bracket.
            m=re.match(r'^\s*([0-9周单双,\- ]+周)\s*([一二三四五六日])\[([\d\-]+)\]',slot)
            if m:
                day=m[2]
                moment=m[1].strip()+' 周'+day+' 第'+m[3]+'节'
                if moment not in item['times']:item['times'].append(moment)
    return list(groups.values())

def matching_sections(row,campus='',day=''):
    site=campus_name(campus) if campus else ''
    if campus and not site:return []
    day=day.removeprefix('星期').removeprefix('周')
    return [b for b in row.get('sections',[]) if b['site'] and (not site or site==b['site'])
            and (not day or any('周'+day+' ' in t for t in b['times']))]

def totals(rows,campus='',day=''):
    groups={(r['id'],b['site'],b['no']) for r in rows for b in matching_sections(r,campus,day)}
    return len({key[0] for key in groups}),len(groups)

def historical_rows(courses):
    """Join verified public electives by code and name, excluding other class types."""
    classes=defaultdict(list)
    for row in load(REF/'262.json'):
        match=re.match(r'^\[(\d+)\]\s*(.+)$',row[1].strip())
        if match:classes[match[1]].append((match[2],row))
    for item in courses:
        k,n,via=item['id'],item['n'],item['t']
        hits=[row for nm,row in classes[k] if schedule_title(k,n,nm)]
        amounts=sorted({float(row[2]) for row in hits})
        record=dict(item,a=amounts)
        if hits and via=='校内课':
            record['sections']=offerings(hits)
            if any(r[7].strip()!='任选课/公共课' for r in hits):record['restricted']=True
        if any(nm!=n and nm.replace('：',':')==n.replace('：',':') for nm,_ in classes[k]):
            record['punctuation']=True
        yield record

def unique_courses(rows):
    """Preserve distinct titles that share a code and all cohort-specific variants."""
    matches={}
    for x in rows:
        matches.setdefault((x['id'],x['n'],x['t']),[]).append(x)
    return list(matches.values())

def campus_index(entries):
    """Project only the names of campuses. No times, classrooms or people in the HTML."""
    for entry,row in zip(entries,historical_rows(entries),strict=True):
        if entry['t']=='校内课':
            sites={section['site'] for section in matching_sections(row)}
            entry['sites']=[site for site in CAMPUSES if site in sites]

def index(library):
    rows={}
    def add(k,n,module,credit,scope,line,duplicate=False,grouped=False):
        if not grouped and not re.fullmatch(r'\d{10}',k):raise ValueError('Unexpected course ID '+k)
        key=k,n,module,credit
        tag=title(n)[1]
        via=tag if tag in ('尔雅','智慧树') else '校级慕课' if tag=='慕课' or k.startswith('15') else '校内课'
        record=rows.setdefault(key,dict(id=k,n=n,m=norm(module),c=credit,t=via,s={}))
        record['s'][scope]=line
        if duplicate:record.setdefault('conflicts',[]).append(scope)
        if grouped:record['bundle']=True
    tables=list(sheets(library))
    groups,labels=source_years(tables)
    for scope,years in groups.items():
        year=max(years)
        bank=catalog(library,year)
        for k,items in bank.items():
            for m,n,c,ref in items:
                group='E' if '各年级' in ref or '所有年级' in ref else scope
                add(k,n,m,c,group,int(re.search(r'第(\d+)行',ref)[1]),len(items)>1)
    # Preserve the combined catalog row. Never infer an individual code/level pairing.
    notes=[]
    for label,rs in tables:
        if label not in labels:continue
        scope=labels[label]
        module=''
        for line,row in enumerate(rs,1):
            if len(row)<4:continue
            m,k,n,c=(str(row[i]).strip() for i in (0,1,2,3)) if len(row)==4 else (str(row[i]).strip() for i in (0,1,2,4))
            module=m or module
            if '、' in k and re.fullmatch(r'\d{10}(、\d{10})+',k):
                add(k,n,module,float(c),scope,line,grouped=True)
            elif not k and n in ('学科前沿课','竞赛指导课'):
                notes.append([scope,n,c,line])
    entries=list(rows.values())
    assert sum(r['t']=='尔雅' for r in entries)==91 and sum(r['t']=='智慧树' for r in entries)==71
    assert sum('A' in r['s'] for r in entries)==302 and sum('B' in r['s'] for r in entries)==304
    assert len(notes)==2
    campus_index(entries)
    return dict(term='262',campuses=list(CAMPUSES),date=RULES['catalog_date'],courses=entries,notes=notes,cohorts=groups)

def render(library):
    data=index(library)
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    tpl=(ROOT/'assets/catalog.html').read_text('utf8')
    assert tpl.count('__COURSES__')==1 and tpl.count('__CAMPUS__')==1
    # Keep the downloadable catalog self-contained, including the illustration.
    art=(ROOT/'assets/readme/campus-study.webp').read_bytes()
    tpl=tpl.replace('__CAMPUS__',b64encode(art).decode('ascii'))
    return tpl.replace('__COURSES__',raw).strip()+'\n'

def search(query='',year=None,module='',kind='',credit=None,only262=False,campus='',day='',*,data=None):
    """Regular lookups only use the public data block. Timetable flags request a historical lookup."""
    if data is None:data=directory()
    group,reference=cohort_rule(data['cohorts'],year)
    courses=data['courses']
    if only262 or campus or day:courses=historical_rows(courses)
    for r in courses:
        if year is not None and not ('E' in r['s'] or group in r['s']):continue
        if module and norm(module)!=r['m'] or kind and kind!=r['t']:continue
        if credit is not None and r['c']!=credit or only262 and not r['a']:continue
        if campus or day:
            sections=matching_sections(r,campus,day)
            if not sections:continue
            r=dict(r,sections=sections)
        if query and query.casefold() not in (r['id']+r['n']+r['t']).casefold():continue
        if reference and 'E' not in r['s']:
            r=dict(r,referenceYear=reference)
        yield r

def main():
    import argparse
    p=argparse.ArgumentParser(description='按校区、板块、类型或课名查通识课程，可按入学年级核对归属')
    p.add_argument('--build',action='store_true')
    p.add_argument('--year',type=int)
    p.add_argument('--find',default='')
    p.add_argument('--module',default='')
    p.add_argument('--kind',default='')
    p.add_argument('--credit',type=float)
    archive=p.add_argument_group('262 学期历史课表，仅供复核该学期的记录')
    archive.add_argument('--only262',action='store_true',help='单独查询 262 学期历史记录')
    p.add_argument('--campus',default='',help='校内课可选蛟桥园、麦庐园或枫林园，参考 262 学期课表')
    archive.add_argument('--day',default='',help='仅与 --only262 一起使用')
    p.add_argument('--page',type=int,default=1)
    a=p.parse_args()
    if not a.build:
        if a.day and not a.only262:p.error('查星期请核对当期课表。复核 262 学期历史安排时可指定 --only262。')
        if a.kind in ('校级慕课','尔雅','智慧树') and not a.only262:a.campus=''
        if a.campus and not campus_name(a.campus):p.error('校区未收录，请选蛟桥园、麦庐园或枫林园。')
        if a.day and not re.fullmatch(r'(?:周|星期)?[一二三四五六日]',a.day):p.error('请填写周一至周日。')
        data=directory()
        groups=data['cohorts']
        try:
            group,reference=cohort_rule(groups,a.year)
            rows=list(search(a.find,a.year,a.module,a.kind,a.credit,a.only262,a.campus if a.only262 else '',a.day,data=data))
            if a.campus and not a.only262:
                rows=[r for r in rows if campus_name(a.campus) in r.get('sites',())]
        except ValueError as exc:p.error(str(exc))
        results=unique_courses(rows)
        start=12*max(0,a.page-1)
        names={k:year_label(v)+'校内表' for k,v in groups.items()}
        names['E']='各年级外校表'
        print(len(results),'门课程。所属板块按学校通识课程库标注，实际学分以教务处公布为准。')
        latest=max(groups,key=lambda k:max(groups[k]))
        if a.year is None and latest_entry()>max(groups[latest]) and any(latest in row['s'] for row in rows):
            print(f'{latest_entry()} 级暂参考 {names[latest]}，核算个人学分前需核实。')
        if reference and any('E' not in row['s'] for row in rows):
            print(f'{a.year} 级校内课程暂参考 {names[group]}，不能直接用于个人学分认定。外校网课按各年级表查询。')
        if not a.only262 and any(r['t']=='校内课' for r in rows):
            print(f"校区参考 {data['term']} 学期课表，未匹配时标为校区待确认。当期开课以教务系统为准。")
        if a.only262:
            print('以下仅为 262 学期历史课表，不能推断其他学期的安排。校内公共任选课按代码、班次分别去重。')
            for site in [a.campus] if a.campus else CAMPUSES:
                courses,sections=totals(rows,site)
                print(campus_name(site),courses,'门',sections,'个班')
            if not a.campus:print('跨校区去重后共 %d 门、%d 个班'%totals(rows))
            print('课表 v4 仅供参考，余量及选课资格看教务。')
        variants={(v[0]['id'],v[0]['n'],v[0]['t']):v for v in unique_courses(data['courses'])}
        for chosen in results[start:start+12]:
            r=chosen[0]
            versions=variants[r['id'],r['n'],r['t']]
            shown=chosen if a.year else versions
            labels=['年级有差异'] if len(versions)>1 else []
            if any(v.get('conflicts') for v in versions):labels.append('同码待核')
            if r['t']=='校内课':labels.append('、'.join(r['sites']) or '校区待确认')
            print(r['id'],r['n'],r['t'],*labels)
            for v in shown:
                refs='、'.join(names[k]+' 第'+str(line)+'行' for k,line in v['s'].items() if not group or k in (group,'E'))
                print(' ',v['m'],f"参考 {v['c']:g} 学分",refs)
            if not a.only262:continue
            if r.get('restricted'):print('  课表含非公共任选班次，已排除这些班次。')
            if r.get('punctuation'):print('  课名全半角冒号不同，已按代码和规范课名对应。')
            if a.campus or a.day:
                for b in r['sections']:
                    print(' ',b['site'],b['no']+'班','、'.join(b['times']) or '时间待核','课表行',*b['lines'])
        if group=='E':print('本年级只有适用各年级的外校表。')
        return
    page=render((REF/'course-library.json'))
    out=ROOT/'docs/index.html'
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(page.encode('utf8'))
    print('Built',out.name,out.stat().st_size)

if __name__=='__main__':main()

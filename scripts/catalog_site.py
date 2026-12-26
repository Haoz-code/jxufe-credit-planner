"""Compile the public course directory. Only catalog fields and timetable matches are emitted."""
import json,re
from base64 import b64encode
from collections import defaultdict
from pathlib import Path
from ingest import load,sheets,catalog
from online import RULES,title,agreement
from plan import ROOT,REF,norm

def index(library, timetable):
    classes=defaultdict(list)
    for row in load(timetable):
        match=re.match(r'^\[(\d+)\]\s*(.+)$',row[1].strip())
        if match:classes[match[1]].append((match[2],float(row[2])))
    rows={}
    def add(k,n,module,credit,scope,line,duplicate=False,grouped=False):
        if not grouped and not re.fullmatch(r'\d{10}',k):raise ValueError('Unexpected course ID '+k)
        key=k,n,module,credit
        tag=title(n)[1]
        via=tag if tag in ('尔雅','智慧树') else '校级慕课' if tag=='慕课' or k.startswith('15') else '校内课'
        amounts=sorted({v for nm,v in classes[k] if agreement(k,n,nm)})
        record=rows.setdefault(key,dict(id=k,n=n,m=norm(module),c=credit,t=via,s={},a=amounts))
        record['s'][scope]=line
        if duplicate:record.setdefault('conflicts',[]).append(scope)
        if grouped:record['bundle']=True
    for year,scope in [(2023,'A'),(2025,'B')]:
        bank=catalog(library,year)
        for k,items in bank.items():
            for m,n,c,ref in items:
                group='E' if '各年级' in ref else scope
                add(k,n,m,c,group,int(re.search(r'第(\d+)行',ref)[1]),len(items)>1)
    # Preserve the combined catalog row. Never infer an individual code/level pairing.
    notes=[]
    for label,rs in sheets(library):
        scope='A' if '2021' in label else 'B' if '2024' in label else 'E'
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
    return dict(date=RULES['catalog_date'],courses=entries,notes=notes)

def render(library,timetable):
    data=index(library,timetable)
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    tpl=(ROOT/'assets/catalog.html').read_text('utf8')
    assert tpl.count('__COURSES__')==1 and tpl.count('__CAMPUS__')==1
    # Keep the downloadable catalog self-contained, including the illustration.
    art=(ROOT/'assets/readme/campus-study.webp').read_bytes()
    tpl=tpl.replace('__CAMPUS__',b64encode(art).decode('ascii'))
    return tpl.replace('__COURSES__',raw).strip()+'\n'

def search(query='',year=None,module='',kind='',credit=None,only262=False):
    """Use only the small, pre-built public data block. No HTML execution or schedule scan."""
    html=(ROOT/'docs/index.html').read_text('utf8')
    courses=json.loads(html.split('<script type="application/json" id="data">',1)[1].split('</script>',1)[0])['courses']
    group='A' if year and 2021<=year<=2023 else 'B' if year in (2024,2025) else 'E'
    for r in courses:
        if year and not ('E' in r['s'] or group in r['s']):continue
        if module and norm(module)!=r['m'] or kind and kind!=r['t']:continue
        if credit is not None and r['c']!=credit or only262 and not r['a']:continue
        if query and query.casefold() not in (r['id']+r['n']+r['t']).casefold():continue
        yield r

def main():
    import argparse
    p=argparse.ArgumentParser(description='按年级、模块、类型或课名查表')
    p.add_argument('--build',action='store_true')
    p.add_argument('--year',type=int)
    p.add_argument('--find',default='')
    p.add_argument('--module',default='')
    p.add_argument('--kind',default='')
    p.add_argument('--credit',type=float)
    p.add_argument('--only262',action='store_true')
    p.add_argument('--page',type=int,default=1)
    a=p.parse_args()
    if not a.build:
        rows=list(search(a.find,a.year,a.module,a.kind,a.credit,a.only262))
        start=12*max(0,a.page-1)
        print(len(rows),'条记录，参考学分以本人教务为准。A 为 2021–2023 级，B 为 2024–2025 级，E 为各年级。')
        for r in rows[start:start+12]:
            refs='、'.join(k+' 第'+str(v)+'行' for k,v in r['s'].items())
            print(r['id'],r['n'],r['m'],r['t'],r['c'],refs,'同码待核' if r.get('conflicts') else '')
        if a.year and not 2021<=a.year<=2025:print('本年级只有适用各年级的外校表。')
        return
    page=render((REF/'course-library.json'),REF/'262.json')
    out=ROOT/'docs/index.html'
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(page.encode('utf8'))
    print('Built',out.name,out.stat().st_size)

if __name__=='__main__':main()

"""Export the existing audit in a Python-only assistant. Never infer new credit rules here."""
from pathlib import Path
from xml.sax.saxutils import escape
import json, math, os, re, shutil, subprocess, tempfile, zipfile
from ingest import sheets

ROOT=Path(__file__).resolve().parents[1]
TABS=('学分总览','课程明细')
NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
MIME='application/vnd.openxmlformats-officedocument.spreadsheetml.'
ORDER=['需补选','有差额','先核归属','待认定','待核记录','待查成绩','待出分','下期已选够','已达标','仅统计','学校安排']
COLORS=[9,9,10,10,10,10,11,11,12,13,13]
DASH='—'


def styles():
    fonts, fills, xfs=[],['<fill><patternFill patternType="none"/></fill>',
        '<fill><patternFill patternType="gray125"/></fill>'],[]
    def add(bg,fg='372530',align='left',bold=False,size=10,fmt=0):
        fonts.append(f'<font>{"<b/>" if bold else ""}<sz val="{size}"/><color rgb="FF{fg}"/><name val="Microsoft YaHei"/></font>')
        fills.append(f'<fill><patternFill patternType="solid"><fgColor rgb="FF{bg}"/><bgColor indexed="64"/></patternFill></fill>')
        xfs.append(f'<xf numFmtId="{fmt}" fontId="{len(fonts)-1}" fillId="{len(fills)-1}" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyAlignment="1"><alignment horizontal="{align}" vertical="center" wrapText="1"/></xf>')
    # 0–5: alternating text, numbers and percentages. 6–8: title, headings and note.
    for bg in ['FFFFFF','FBF5F2']:
        add(bg)
        add(bg,align='center')
        add(bg,align='center',fmt=164)
    add('811832','FFFFFF','left',True,15)
    add('811832','FFFFFF','center',True)
    add('FCEDEF','9A1E3C','left',True)
    for bg,fg in [('FCE6DF','933A1E'),('FFF0CF','835008'),('E5F0FE','1D548D'),('DFF4E9','115F4D'),('F1E5E1','6C5662')]:
        add(bg,fg,'center',True)
    def section(k,items):return f'<{k} count="{len(items)}">'+''.join(items)+f'</{k}>'
    return (f'<styleSheet xmlns="{NS}"><numFmts count="1"><numFmt numFmtId="164" formatCode="0.0%"/></numFmts>'
        +section('fonts',fonts)+section('fills',fills)
        +'<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        +'<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        +section('cellXfs',xfs)+'<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def cell(ref,style,value):
    # Only internally authored tuples carry a formula. All input text stays literal.
    attr=f'r="{ref}" s="{style}"'
    f=''
    if isinstance(value,tuple):
        f=f'<f>{escape(value[0])}</f>'
        value=value[1]
    if isinstance(value,(int,float)) and math.isfinite(value):
        return f'<c {attr}>{f}<v>{value}</v></c>'
    s=str(value)
    if len(s)>32767 or re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]',s):
        raise ValueError('表格含有不支持的字符或过长的文字，请核对原表。')
    return f'<c {attr} t="inlineStr"><is><t xml:space="preserve">{escape(s)}</t></is></c>'


def sheet(widths,title,subtitle,lead,headers,records,notes,detail=False):
    end=chr(65+len(widths))
    cols=''.join(f'<col min="{i}" max="{i}" width="{n}" customWidth="1"/>' for i,n in enumerate([2,*widths],1))
    merged=['B2:'+end+'2','C3:'+end+'3','B5:'+end+'5']
    rows=[]
    def row(values,h,formats):
        i=len(rows)+1
        cells=''.join(cell(chr(66+j)+str(i),formats[j],v) for j,v in enumerate(values))
        rows.append(f'<row r="{i}" ht="{min(h,409)}" customHeight="1">{cells}</row>')
    row([],6,[])
    row([title],34,[6])
    row([TABS[int(detail)],subtitle],30,[12,3])
    row([],6,[])
    row([lead],max(35,sum(max(1,math.ceil(len(line)/61)) for line in lead.splitlines())*20+8),[8])
    row(headers,30,[7]*len(headers))
    for j,(values,custom) in enumerate(records):
        if len(values)!=len(headers) or len(values)!=len(widths):raise ValueError('导出列数不一致')
        formats=[]
        h=30
        for k,(v,w) in enumerate(zip(values,widths)):
            style=0 if k in (0,len(headers)-1) or (detail and k==1) else 1
            if detail and k==7:style=2
            formats.append(custom.get(k,style+3*(j%2)))
            if isinstance(v,str):
                lines=sum(max(1,math.ceil(sum(2 if ord(c)>255 else 1 for c in s)/(w-2))) for s in v.split('\n'))
                h=max(h,lines*17+7)
        row(values,h,formats)
    for note in notes:
        i=len(rows)+1
        merged.append(f'B{i}:{end}{i}')
        row([note],max(30,math.ceil(len(note)/56)*18+8),[3])
    filt=f'<autoFilter ref="B6:{end}{6+len(records)}"/>' if detail and records else ''
    return (f'<worksheet xmlns="{NS}"><sheetViews><sheetView showGridLines="0" workbookViewId="0">'
            '<pane ySplit="6" topLeftCell="A7" activePane="bottomLeft" state="frozen"/>'
            '<selection pane="bottomLeft" activeCell="B7" sqref="B7"/></sheetView></sheetViews>'
            f'<cols>{cols}</cols><sheetData>'+''.join(rows)+'</sheetData>'+filt
            +f'<mergeCells count="{len(merged)}">'+''.join(f'<mergeCell ref="{s}"/>' for s in merged)+'</mergeCells></worksheet>')


def amount(r):
    return DASH if r['got'] is None else '待核' if r['hold'] and r['got'] else r['count']


def explanation(m,rr):
    if m.get('noTarget'):return m.get('tip') or '未提供总要求，只做统计。'
    state=m['state']
    note={'先核归属':'先核实课程归属，再判断是否需要补选。','待核记录':'请核对修读状态和学期。',
          '待查成绩':'请补有效成绩。','待认定':'请核实能计入的学分。','需补选':'按通过并获认定估算，仍有缺口。',
          '学校安排':'按学校教学计划核对。','下期已选够':'下学期的课通过并获认定后够分。'}.get(state)
    if note:return note
    pending=[r['name'] for r in rr if r['studied'] and not r['got'] and not r['hold']]
    courses='、'.join(pending[:2])+('等课程' if len(pending)>2 else '')
    if state=='待出分':return courses+'通过并获认定后够分。'
    if state=='有差额' and pending:return courses+f"通过并获认定后还差 {m['leftStudy']:g} 分。"
    taken=[f"{r['name']} {r['count']:g} 分" for r in rr if r['count']]
    return '、'.join(taken[:2])+(' 等' if len(taken)>2 else '') or '尚无计入记录。'


def views(d):
    st=d['study']
    check=d['mode']=='check'
    forward=not check and st['available']
    ms=sorted(d['summary'],key=lambda m:ORDER.index(m['state']))
    index={m['module']:i for i,m in enumerate(ms,7)}
    rr=sorted(d['rows'],key=lambda r:index.get(r['module'],0))
    if not rr:raise ValueError('没有可核对的课程，请先补材料。')
    before='上次已学' if st['previousReport'] else '上次已获' if st['baseline'] else '此前已学'
    added='本次新增' if st['baseline'] else '本期新增'
    heading='当前学分自查' if check else '学分变化对比'
    period=('截至 '+st['term']+' 学期' if st['term'] else '按所提供记录')+('   /   前瞻 '+st['next']+' 学期' if forward else '')
    info=d['profile'] if d.get('earnedOnly') else f"{d['year']} 级  {d['major']}   ·   {period}"+('   ·   '+st['date'] if st['date'] else '')
    known=f"成绩已获 {d['total']:g} 分" if d['gradeSeen'] else '成绩待查'
    lead=known+f"    /    已学 {st['totals']['studied']['credits']:g} 分"+('（含修读中）' if st['seen'] else '（按现有记录）')
    electives=[m for m in ms if not m['required'] and not m.get('noTarget')]
    if check and d['gradeSeen'] and electives:
        done=sum(m['state']=='已达标' for m in electives)
        lead+=f"    /    选修及限选 {len(electives)} 项中 {done} 项已达标"
    if forward:lead+=f"    /    下期新增 {st['totals']['newNext']['credits']:g} 分"
    overview=d.get('overview')
    if overview:
        lead='\n'.join(x for x in (overview['totals'],overview['counts']) if x)
        heading=overview['title']+('' if check else '   /   学分变化对比')
    future=['下期新增'] if forward else []
    cols=['所属模块','课程名称','学期',*(['课面','已学'] if check else [before,added]),'已获','实得计入','占要求','课程代码',*future,'状态与认定依据']
    detail=[]
    for i,r in enumerate(rr,7):
        j=index.get(r['module'])
        counted=amount(r)
        ratio=DASH
        if j and ms[j-7]['target'] and isinstance(counted,(float,int)):
            ratio=(f"H{i}/'学分总览'!$C${j}",counted/ms[j-7]['target'])
        reason=[r['status'],r['why'] or r['ref']]
        if r['converted']:reason.insert(0,'上次在学，本次出分')
        elif r['newlyEarned']:reason.insert(0,'新获学分')
        if r['selectedNext'] and not r['newNext']:reason.insert(0,'同码已去重')
        term=DASH if r['status']=='计划未修' else r['displayTerm'] or r['term'] or DASH
        detail.append(([r['module'],r['name'],term,*([r['credit'],r['studied']] if check else [r['before'],r['added']]),
                       r['got'] if r['got'] is not None else DASH,counted,ratio,r['id'],*([r['newNext']] if forward else []),
                       '，'.join(v for v in reason if v)],{0:10} if not j or r['hold'] else {}))
    dt=sheet([24,32,13,13,13,10,14,11,18,*([13] if forward else []),55 if d['unmarked']['num'] else 42],TABS[1]+'   /   '+heading,
        f'{period}   ·   {known}   ·   {len(rr)} 条去重记录','每门课只列一次。占要求按实得计入计算，横线表示暂无成绩或不适用。',cols,detail,[],True)
    head=['毕业模块','要求',*(['已获计入','在学或待分' if overview else '已学','当前还差'] if check else [before,added,'已学',*future,'预计还差' if forward else '学完还差']),'进度','课程与说明']
    front=[]
    for i,m in enumerate(ms,7):
        key=m['module']
        def total(letter,num):
            last=6+len(rr)
            return (f"SUMIF('课程明细'!$B$7:$B${last},B{i},'课程明细'!${letter}$7:${letter}${last})",num)
        if check:
            vals=[total('H',m['now']) if d['gradeSeen'] else '待查',total('F',m['studied'])]
            if overview:
                def raw(k):return total(k,0)[0]
                vals[1]=DASH if m['pendingCredits'] is None else (f"ROUND({raw('F')}-{raw('G')},6)",m['pendingCredits'])
            gap=DASH if not m['target'] else (f'MAX(0,ROUND(C{i}-D{i},6))',m['gap']) if d['gradeSeen'] else '待查'
        else:
            vals=[total('E',m['before']),total('F',m['added']),(f"ROUND(D{i}+E{i}+{m['undated']},6)",m['studied'])]
            if forward:vals.append(total('K',m['newNext']))
            excluded=round(m['studied']-m['inStudy']+(m['newNext']-m['netNext'] if forward else 0),6)
            deduction=f'-G{i}' if forward else ''
            gap=DASH if not m['target'] else '待核' if m['forecast'] is None else (f'MAX(0,ROUND(C{i}-F{i}{deduction}+{excluded},6))',m['forecast'])
        note=explanation(m,[r for r in rr if r['module']==key])
        if m['state']=='待认定':
            held=[f"{r['name'].split('（')[0].split('(')[0]} {r['studied'] or r['newNext']:g} 分" for r in rr
                  if r['module']==key and r['hold'] and (r['studied'] or r['newNext'])]
            if held:note='、'.join(held[:2])+(' 等' if len(held)>2 else '')+'，可计学分待核实。'
        if m['undated'] and not check:note+=f"另有 {m['undated']:g} 分学期待核。"
        color=COLORS[ORDER.index(m['state'])]
        state=m.get('displayState',m['state'])
        if state=='在学或待分':color=10
        elif state in ('待核记录','待查成绩','先核归属','待认定'):color=13
        if state!=m['state'] and state in ('待核记录','待查成绩'):
            gap_note=f"按已确认的课程还差 {m['gap']:g} 分。" if check and d['gradeSeen'] else ''
            note='请补有效成绩。' if state=='待查成绩' else gap_note+'先核实课程归属、修读状态和学期。'
        fmt={len(head)-2:color}
        if color==9:fmt[len(head)-3]=color
        front.append(([key,m['target'] or DASH,*vals,gap,state,note],fmt))
    notes=[overview['message']] if overview and not d['statsOnly'] else []
    if d.get('statsOnly'):notes.append('仅统计已有课程。未提供毕业学分要求，暂不判断达标或差额。请到「课程明细」逐门核对。')
    if st['change']:notes.append(st['change']['note'])
    if any(r['module'] not in index for r in rr):notes.append('未标记的课保留在总数中，暂未分配到模块。请先核实「课程明细」顶部的课程。')
    if st['shared'] and st['shared'].get('breakdown'):notes.append(st['shared']['breakdown'])
    if st['shared']:notes.append(st['shared']['note']+' '+(st['shared'].get('basis') or ''))
    if d.get('referenceNotice'):notes.append(d['referenceNotice'])
    if d.get('creditNotice'):notes.append(d['creditNotice'])
    if not d['gradeSeen']:notes.append('缺有效成绩，实得和实得差额待查。')
    if not st['seen'] and not st['baseline'] and not d.get('earnedOnly'):notes.append('在学资料不完整，只统计有依据的记录。')
    if not d.get('statsOnly'):
        notes.append('当前还差按已获且确认计入的学分计算。横线表示未提供或不适用。' if check else '差额按通过并获认定估算。已学含修读中，下学期已选只作前瞻。')
    if d['rejected']:notes.append('待补原表。'+'、'.join(r['ref']+' '+r['reason'] for r in d['rejected'][:3]))
    ft=sheet([24,9,*([13,11,13] if check else [13,13,10,*([13] if forward else []),13]),14,56],
             '江财学分统计助手   /   '+heading,info,lead,head,front,notes)
    return ft,dt


def portable(data,target):
    part1,part2=views(data)
    def rels(pairs):
        return f'<Relationships xmlns="{PKG}">'+''.join(f'<Relationship Id="rId{i}" Type="{REL}/{k}" Target="{v}"/>' for i,(k,v) in enumerate(pairs,1))+'</Relationships>'
    files={'_rels/.rels':rels([('officeDocument','xl/workbook.xml')]),
           'xl/_rels/workbook.xml.rels':rels([('worksheet','worksheets/sheet1.xml'),('worksheet','worksheets/sheet2.xml'),('styles','styles.xml')]),
           'xl/workbook.xml':f'<workbook xmlns="{NS}" xmlns:r="{REL}"><bookViews><workbookView activeTab="0"/></bookViews><sheets>'+''.join(
               f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>' for i,name in enumerate(TABS,1))+'</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>',
           'xl/styles.xml':styles(),'xl/worksheets/sheet1.xml':part1,'xl/worksheets/sheet2.xml':part2}
    types=['sheet.main','styles','worksheet','worksheet']
    files['[Content_Types].xml']=('<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        +''.join(f'<Override PartName="/{f}" ContentType="{MIME}{k}+xml"/>' for f,k in zip(list(files)[2:],types))+'</Types>')
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for f,v in files.items():z.writestr(f,'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'+v)


def verify(data,path):
    tables=dict(sheets(path))
    if tuple(tables)!=TABS:raise ValueError('表名或工作表数量不符')
    detail=tables[TABS[1]][6:]
    if len(detail)!=len(data['rows']) or len({r[9] for r in detail})!=len(detail):
        raise ValueError('课程行数或去重校验失败')
    modules={m['module']:m for m in data['summary']}
    actual={r['id']:r for r in data['rows']}
    def equals(v,x):
        if isinstance(x,str):return str(v)==x
        return abs(float(v)-x)<1e-6
    for r in detail:
        item=actual[str(r[9])]
        counted=amount(item)
        target=modules.get(item['module'],{}).get('target')
        ratio=counted/target if target and not isinstance(counted,str) else DASH
        if not equals(r[7],counted) or not equals(r[8],ratio):raise ValueError('计入学分或比例校验失败')
    fwd=data['mode']!='check' and data['study']['available']
    for r in tables[TABS[0]][6:6+len(modules)]:
        m=modules.pop(r[1])
        if data['mode']=='check':
            pending=m['studied'] if not data.get('overview') else DASH if m['pendingCredits'] is None else m['pendingCredits']
            values=[m['now'] if data['gradeSeen'] else '待查',pending,DASH if not m['target'] else m['gap'] if data['gradeSeen'] else '待查']
        else:
            values=[m['before'],m['added'],m['studied'],*([m['newNext']] if fwd else []),DASH if not m['target'] else '待核' if m['forecast'] is None else m['forecast']]
        if not all(equals(r[j],x) for j,x in enumerate(values+[m.get('displayState',m['state'])],3)):raise ValueError('学分总览与核算结果不一致')
    if modules:raise ValueError('学分总览缺少模块')


def export(data,target):
    target=Path(target).resolve()
    if target.suffix.lower()!='.xlsx' or target.is_relative_to(ROOT):
        raise ValueError('请在技能目录以外指定 .xlsx 文件。')
    if target.exists():raise ValueError('报告已存在，请换一个新目录以保留原件。')
    target.parent.mkdir(parents=True,exist_ok=True)
    # The default two-sheet workflow requires no Node startup or package lookup.
    node=shutil.which('node') if os.environ.get('JXUFE_EXCEL_ENGINE')=='node' else None
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        out=Path(temp)/'report.xlsx'
        if node:
            inp=Path(temp)/'data.json'
            inp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf8')
            try:
                run=subprocess.run([node,str(ROOT/'scripts/book.mjs'),str(inp),str(out)],cwd=ROOT,capture_output=True,timeout=100)
            except (FileNotFoundError,PermissionError):
                node=None
            else:
                if run.returncode:
                    if (b'ERR_MODULE_NOT_FOUND' in run.stderr and b'@oai/artifact-tool' in run.stderr) or b'SyntaxError' in run.stderr:
                        node=None
                    else:raise ValueError('Excel 导出未通过核对，请检查输入和当前运行环境。')
        if not node:portable(data,out)
        verify(data,out)
        with out.open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src,dst)
    return 'Node.js' if node else 'Python'

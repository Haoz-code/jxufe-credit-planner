"""Local readers. No HTTP, accounts, cookies or saved browser profiles."""
from pathlib import Path
from datetime import datetime,timedelta
import csv,io,json,re,zipfile,posixpath,math,unicodedata
import xml.etree.ElementTree as ET

def plain(x):
    if x is None:return ''
    if isinstance(x,float) and x.is_integer():return str(int(x))
    return str(x).strip()
def load(p):return json.loads(Path(p).read_text('utf-8-sig'))
def text(p):
    b=Path(p).read_bytes()
    for enc in ('utf-8-sig','gb18030'):
        try:return b.decode(enc)
        except UnicodeError:pass
    raise ValueError('请转为 UTF-8 文本')
def display_date(number,use1904=False,has_clock=False):
    n=float(number)
    origin=datetime(1904,1,1) if use1904 else datetime(1899,12,30 if n>=60 else 31)
    when=origin+timedelta(seconds=round(n*86400))
    return when.strftime('%H:%M' if 0<=n<1 else '%Y-%m-%d %H:%M' if has_clock or n%1 else '%Y-%m-%d')
def sheets(path, *, merged=False):
    p=Path(path)
    if p.suffix.lower()=='.xls':
        try: import xlrd
        except ImportError:raise ValueError('旧版 .xls 请用 Excel 另存为 .xlsx 或在本地安装 xlrd。内置 262 课表已有索引。')
        b=xlrd.open_workbook(str(p),formatting_info=merged)
        for sh in b.sheets():
            rows=[sh.row_values(i) for i in range(sh.nrows)]
            if merged:
                for i,r in enumerate(rows):
                    for j,typ in enumerate(sh.row_types(i)):
                        if typ==xlrd.XL_CELL_DATE:r[j]=display_date(r[j],b.datemode)
                for i,j,a,z in sh.merged_cells:
                    if z==a+1 and i<len(rows) and a<len(rows[i]):
                        for ix in range(i+1,min(j,len(rows))):
                            if a<len(rows[ix]):rows[ix][a]=rows[i][a]
            yield sh.name,rows
    elif p.suffix.lower()=='.xlsx':
        with zipfile.ZipFile(p) as z:
            def xml(n):return ET.fromstring(z.read(n))
            def full(e):return ''.join(v.text or '' for v in e.findall('.//{*}t'))
            strings=[full(s) for s in xml('xl/sharedStrings.xml')] if 'xl/sharedStrings.xml' in z.namelist() else []
            rel={e.get('Id'):posixpath.normpath(posixpath.join('xl',e.get('Target'))).lstrip('/') for e in xml('xl/_rels/workbook.xml.rels')}
            book=xml('xl/workbook.xml')
            dated={};base=book.find('{*}workbookPr')
            is1904=base is not None and base.get('date1904') in ('1','true')
            if merged and 'xl/styles.xml' in z.namelist():
                styles=xml('xl/styles.xml')
                fmts={int(n.get('numFmtId')):re.sub(r'"[^"]*"|\\.', '',n.get('formatCode','').lower()) for n in styles.findall('.//{*}numFmt')}
                for j,xf in enumerate(styles.findall('.//{*}cellXfs/{*}xf')):
                    k=int(xf.get('numFmtId',0));fmt=fmts.get(k,'')
                    if 14<=k<=22 or 45<=k<=47 or re.search(r'[ydhs]',fmt):
                        dated[j]=k in (18,19,20,21,22) or 'h' in fmt
            for sh in book.findall('.//{*}sheet'):
                target=rel[next(v for k,v in sh.attrib.items() if k.endswith('}id'))]
                data=[]
                sheet=xml(target)
                for row in sheet.findall('.//{*}sheetData/{*}row'):
                    vals=[]
                    for c in row.findall('{*}c'):
                        col=0
                        for l in re.findall('[A-Z]',c.get('r','')):col=26*col+ord(l)-64
                        if col>512:continue
                        vals.extend(['']*(col-len(vals)-1))
                        v=c.findtext('{*}v','')
                        style=int(c.get('s','0'))
                        if style in dated and c.get('t','n')=='n' and v:v=display_date(v,is1904,dated[style])
                        vals.append(strings[int(v)] if c.get('t')=='s' else full(c) if c.get('t')=='inlineStr' else v)
                    idx=int(row.get('r',len(data)+1))
                    if idx>100000:raise ValueError('请先移除超长空行')
                    data.extend([[]]*(idx-len(data)-1));data.append(vals)
                if merged:
                    for area in sheet.findall('.//{*}mergeCell'):
                        m=re.fullmatch(r'([A-Z]+)(\d+):([A-Z]+)(\d+)',area.get('ref',''))
                        if not m or m[1]!=m[3]:continue
                        col=0
                        for c in m[1]:col=26*col+ord(c)-64
                        start=int(m[2])-1
                        if not 0<=start<len(data) or not 1<=col<=len(data[start]):continue
                        for j in range(start+1,min(int(m[4]),len(data))):
                            if len(data[j])<col:data[j].extend(['']*(col-len(data[j])))
                            data[j][col-1]=data[start][col-1]
                yield sh.get('name'),data
    elif p.suffix.lower()=='.json':
        x=load(p)
        for a in (x if isinstance(x,list) else [x]):
            yield a.get('title','教务'),a['rows']
    elif p.suffix.lower()=='.docx':
        with zipfile.ZipFile(p) as z:
            for n,t in enumerate(ET.fromstring(z.read('word/document.xml')).findall('.//{*}tbl'),1):
                yield '表'+str(n),[[''.join(c.itertext()) for c in r.findall('{*}tc')] for r in t.findall('{*}tr')]
    elif p.suffix.lower() in ('.txt','.csv','.tsv'):
        s=text(p); yield p.stem,list(csv.reader(io.StringIO(s),delimiter='\t' if '\t' in s else ','))
    else:raise ValueError('图片或 PDF 请由助手核对后提取为 TSV')
def course_code(value):
    """Normalize pasted full-width codes without discarding leading zeroes or changing case."""
    v=unicodedata.normalize('NFKC',plain(value)).strip().strip('\u200b\ufeff')
    return re.sub(r'^(\d+)\.0+$',r'\1',v)
def term(t):
    t=re.sub(r'\s+','',unicodedata.normalize('NFKC',plain(t))).replace('–','-')
    if t in {'—','-','--','未知','待核','待确认','学期待核','未注明','暂无'}:return ''
    m=re.fullmatch(r'(?:(?:学年学期|学期):?)?(\d\d[12sS])(?:\.0)?(?:学期)?',t)
    if m:return m[1].upper()
    m=re.search(r'20(\d\d)[-~—/]\d{4}学年(第?[一二12]学期|第二阶段|短学期)',t)
    if m:return m[1]+{'一学期':'1','二学期':'2','1学期':'1','2学期':'2'}.get(m[2].removeprefix('第'),'S')
    return t
def amount(x):
    x=unicodedata.normalize('NFKC',plain(x))
    if not re.fullmatch(r'\d+(?:\.\d+)?',x):raise ValueError('学分缺失或非数字 '+x)
    v=float(x)
    if not math.isfinite(v):raise ValueError('学分不是有限数值')
    return v
def namekey(s):
    return re.sub(r'\s','',s).translate(str.maketrans('（）','()'))
def section_term(row):
    """A semester heading may span cells. A course row with a three-digit ID is not a heading."""
    fields=[unicodedata.normalize('NFKC',s) for s in row if s]
    title=fields[0]
    if re.fullmatch(r'(?:学年学期|学期):?',title) and len(fields)>1:
        title+=fields[1]
        fields=fields[1:]
    explicit=title.startswith(('学年学期','学期'))
    metadata=r'(?:学号|姓名|学院|班级|专业|总学分|选课门数|选课学分)(?:合计)?(?:[:：]|$)'
    if explicit:
        title=re.split(metadata,title,1)[0]
    elif len(fields)>1 and not re.match(metadata,fields[1]):
        return None
    label=term(title)
    if re.fullmatch(r'\d{2}[12S]',label):
        return label
    return '' if explicit else None
def records(path,role,rejected=None):
    if role=='selection':
        from enrollment import CANCEL,clean_status
    n=0
    aliases={'plan':'个人教学计划','grades':'有效成绩','selection':'选课结果','requirements':'毕业学分要求'}
    for sheet,raw in sheets(path):
        h={};t='';split_header=False
        requirement_sum=0
        for i,row in enumerate(raw,1):
            row=list(map(plain,row))
            if not any(row):continue
            normalized=[re.sub(r'\s','',v) for v in row]
            selection_header=role=='selection' and ('选课状态' in normalized or '状态' in normalized)
            if any(v in normalized for v in ('课程','课程名称','课程/环节','课程代码','课程编号','课程编码','毕业模块','模块','项目','环节','课程（环节）','课程名')) and (selection_header or any(v in normalized for v in ('学分','获得学分','应修','要求学分','课程学分','实得学分','模块'))):
                h={v:j for j,v in enumerate(normalized) if v}
                split_header='外年级/专业' in h and '选课方式' in h and '选课状态' not in h
                continue
            if role in ('grades','selection'):
                heading=section_term(normalized)
                if heading is not None:
                    t=heading
                    continue
            if not h or row[0] in ('选课','状态','已选/免听','小计'):continue
            if role!='requirements' and row[0] in ('合计','总计'):continue
            def col(*keys):
                for k in keys:
                    if k in h and h[k]<len(row) and row[h[k]]:return row[h[k]]
                return ''
            ref=f'{aliases.get(sheet,sheet)} 第{i}行'
            credit=col('学分','课程学分','要求学分','应修')
            if role=='requirements':
                name=col('项目','模块','毕业模块')
                if re.sub(r'\s','',name or row[0]) in ('合计','总计'):
                    if credit and abs(requirement_sum-amount(credit))>1e-6:
                        raise ValueError(f'{ref} 要求合计与已读项目不符，请核对漏页、重复项或合计范围。')
                    continue
                if name and name not in ('合计','总计','总学分'):
                    value=amount(credit)
                    requirement_sum+=value
                    n+=1;yield name,value,ref
                continue
            name=col('课程','课程名称','课程/环节','环节','课程（环节）','课程名')
            code=course_code(col('课程代码','课程编号','课程编码','课号','代码'))
            m=re.match(r'^[\[【［]\s*([A-Za-z0-9Ａ-Ｚａ-ｚ０-９_-]+)\s*[\]】］]\s*(.*)',name)
            issue=''
            if m:
                if code and code!=course_code(m[1]):issue='分列代码与课名前代码不一致'
                else:code,name=course_code(m[1]),m[2]
            if not code and (not name or name in ('合计','小计','总计','课程')):continue
            earned_cols=('获得学分','实得学分','已获学分','取得学分')
            got=col(*earned_cols)
            status=col('选课状态','状态','是否通过')
            if role=='selection' and split_header:
                status=(row[8] if len(row)>8 else '') or '状态字段缺失'
            if role=='selection' and ('选课状态' in h or '状态' in h) and not status:status='状态字段缺失'
            # A withdrawal identifies a prior section by term, code and section,
            # even when the portal omits the title and credit from that event.
            cancel=role=='selection' and clean_status(status) in CANCEL
            if not code or (not name and not cancel):issue='缺课程代码或名称'
            elif not re.fullmatch(r'[\w-]+',code):issue='代码格式异常'
            study_cols=('修读状态','学习状态','上课状态')
            study=col(*study_cols)
            if role=='selection' and not study and any(k in h for k in study_cols):study='待确认'
            this_term=term(col('学年学期','学期','修读学期')) or t
            if got in ('—','-','--','未出','待定','暂无','未出分','待出分','缓考'):got=''
            if role!='grades':got=''
            if role=='grades' and not any(k in h for k in earned_cols) and status in ('是','通过','合格','已通过'):got=credit
            if role=='grades' and not got and status in ('否','未通过','不合格','未通过考试'):got='0'
            n+=1
            try:
                face=0 if cancel and credit in ('','—','-','--') else amount(credit)
                earned=amount(got) if got else None
                if earned is not None and earned>face:issue='获得学分超过课面学分'
            except ValueError:
                issue=issue or '学分缺失或格式异常'
            if issue:
                if rejected is None:raise ValueError(ref+' '+issue+'，请补齐或单列人工核实')
                rejected.append(dict(id=code,name=name,term=this_term,credit=credit,got=got,reason=issue,role=role,ref=ref))
                continue
            yield dict(id=code,name=name,credit=face,got=earned,
                term=this_term,kind=col('课程类别','类别','课程性质'),teacher=col('任课教师','教师'),section=col('上课班号','班号','上课班级','上课班级代码'),
                study=study,time=col('上课时间','上课时间地点','上课时间/上课地点','上课时间及地点') or (row[-1] if '周' in row[-1] else ''),status=status,
                module=col('模块','毕业模块'),ref=ref)
    if not n:raise ValueError(f'{Path(path).name} 未找到 {role} 对应表头和数据，请按模板整理。')
def cohort_title(title,year):
    # Only explicitly named cohorts or an all-cohort title are usable.
    val=re.sub(r'\s+','',unicodedata.normalize('NFKC',title))
    if '各年级' in val or '所有年级' in val:return True
    ranges=re.findall(r'(20\d{2})级?[-~—–至](20\d{2})级',val)
    if ranges:return any(int(a)<=year<=int(b) for a,b in ranges)
    lists=re.findall(r'(?:20\d{2}[、,])*20\d{2}级',val)
    return any(str(year) in re.findall(r'20\d{2}',s) for s in lists)

def catalog(p,year):
    result={}
    for name,rs in sheets(p):
        if not rs:continue
        title=name+' '+''.join(map(plain,rs[0]))
        if not cohort_title(title,year):continue
        mod='';cols=None
        for i,row in enumerate(rs,1):
            row=list(map(plain,row))
            h={re.sub(r'\s','',v):j for j,v in enumerate(row)}
            def which(*names):return next((h[s] for s in names if s in h),None)
            header=(which('模块','毕业模块','课程模块'),which('课程编码','课程代码','课程编号'),which('课程名称','课名'),which('新学分','学分','课程学分'))
            if None not in header:
                cols=header;mod=''
                continue
            if not cols or len(row)<=max(cols):continue
            label,k,n,c=(row[col] for col in cols)
            if label:mod=label
            k=course_code(k)
            if mod and n and re.fullmatch(r'[A-Za-z0-9_-]+',k) and c:
                result.setdefault(k,[]).append((mod,n,amount(c),f'{name} 第{i}行'))
    return result


def term_marks(value):
    text=re.sub(r'\s+','',unicodedata.normalize('NFKC',str(value))).replace('–','-')
    tags={v.upper() for v in re.findall(r'(?<!\d)(\d\d[12sS])学期',text)}
    for yr,period,unit in re.findall(r'20(\d\d)[-~—/至]20\d\d学年(?:第)?([一二12短])(学期|阶段)',text):
        tags.add(yr+('S' if unit=='阶段' else {'一':'1','二':'2','1':'1','2':'2','短':'S'}[period]))
    return tags

def check_term(t,terms,source):
    if t and terms and t not in terms:
        raise ValueError(f'{source} 标注的学期是 {"/".join(sorted(terms))}，与查询的 {t} 不一致，未使用该材料')

def schedule(p,semester='',*,query=False):
    """Read a single revision. Never combine rows of other terms with the target term."""
    seen_header=False;matched=False;skipped=False
    check_term(semester,term_marks(Path(p).stem),Path(p).name)
    for sn,rs in sheets(p,merged=True):
        h={}; tags=term_marks(sn)
        if re.fullmatch(r'\d\d[12Ss]',sn):tags.add(term(sn))
        for i,raw in enumerate(rs,1):
            r=list(map(plain,raw))
            norm=[re.sub(r'\s+','',unicodedata.normalize('NFKC',v)) for v in r]
            title=('课程','课程名称','课程名','开课课程','课程(环节)','课程/环节')
            credits=('学分','课程学分','课面学分')
            timing=('上课时间地点','上课时间','上课时间及地点','上课时间/上课地点','时间地点','上课时间、地点','排课时间','上课时段','上课时间/地点','时间')
            if any(k in norm for k in title) and (any(k in norm for k in credits) or (query and any(k in norm for k in timing))):
                h={k:j for j,k in enumerate(norm) if k};seen_header=True
                continue
            if not h:
                if i<=8:tags.update(term_marks(' '.join(r)))
                continue
            def col(*fields):return next((r[h[k]] for k in fields if k in h and h[k]<len(r) and r[h[k]]),'')
            name=col(*title)
            if not name or name in ('合计','总计','备注','小计'):continue
            rawterm=col('学期','学年学期','开课学期','学期代码')
            actual=term(rawterm)
            marks=term_marks(rawterm)
            if re.fullmatch(r'\d\d[12S]',actual):marks.add(actual)
            if semester and ((tags and semester not in tags) or (marks and semester not in marks)):
                skipped=True
                continue
            if len(tags)>1 and not marks:raise ValueError(f'{sn} 第 {i} 行包含多学期，须明确课程所属学期')
            if rawterm and semester and not marks and rawterm!=semester:
                raise ValueError(f'{sn} 第 {i} 行学期格式待核，请补全年份和学期')
            code=course_code(col('课程代码','课程编号','课程编码','课号','代码'))
            m=re.match(r'^[\[【［]\s*([\w-]+)\s*[\]】］]',name)
            if m and code and course_code(m[1])!=code:raise ValueError(f'{sn} 第 {i} 行课程代码冲突')
            full='['+course_code(m[1])+']'+name[m.end():] if m else '['+code+']'+name
            kinds='/'.join(filter(None,(col('课程类别一'),col('课程类别二'),col('课程类别'),col('课程性质'),col('修读性质'))))
            when=col(*timing)
            when=' '.join(filter(None,[when or ' '.join(filter(None,[col('周次','上课周次'),col('星期','上课星期'),col('节次','上课节次')])),col('教室','上课地点','地点','上课教室')]))
            matched=True
            yield [str(sn)+' '+str(i),full,col(*credits),col('上课班号','班号','上课班级代码','教学班号','教学班编号','上课班级','教学班'),col('任课教师','教师','主讲教师姓名','授课教师','主讲教师'),when,col('校区','开课校区','上课校区','授课校区'),kinds,col('合班信息','行政班级','选课对象','面向专业','适用对象','限选范围','开课对象')]
    if not seen_header:raise ValueError('课表缺少课程和学分或时间表头。若为选课时间安排，请按通知查询。')
    if skipped and not matched:raise ValueError(f'没有与 {semester} 学期匹配的课表记录，未沿用其他学期')

"""Local readers. No HTTP, accounts, cookies or saved browser profiles."""
from pathlib import Path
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
def sheets(path):
    p=Path(path)
    if p.suffix.lower()=='.xls':
        try: import xlrd
        except ImportError:raise ValueError('旧版 .xls 请用 Excel 另存为 .xlsx 或在本地安装 xlrd。内置 262 课表已有索引。')
        b=xlrd.open_workbook(str(p))
        for sh in b.sheets():yield sh.name,[sh.row_values(i) for i in range(sh.nrows)]
    elif p.suffix.lower()=='.xlsx':
        with zipfile.ZipFile(p) as z:
            def xml(n):return ET.fromstring(z.read(n))
            def full(e):return ''.join(v.text or '' for v in e.findall('.//{*}t'))
            strings=[full(s) for s in xml('xl/sharedStrings.xml')] if 'xl/sharedStrings.xml' in z.namelist() else []
            rel={e.get('Id'):posixpath.normpath(posixpath.join('xl',e.get('Target'))).lstrip('/') for e in xml('xl/_rels/workbook.xml.rels')}
            for sh in xml('xl/workbook.xml').findall('.//{*}sheet'):
                target=rel[next(v for k,v in sh.attrib.items() if k.endswith('}id'))]
                data=[]
                for row in xml(target).findall('.//{*}sheetData/{*}row'):
                    vals=[]
                    for c in row.findall('{*}c'):
                        col=0
                        for l in re.findall('[A-Z]',c.get('r','')):col=26*col+ord(l)-64
                        if col>512:continue
                        vals.extend(['']*(col-len(vals)-1))
                        v=c.findtext('{*}v','')
                        vals.append(strings[int(v)] if c.get('t')=='s' else full(c) if c.get('t')=='inlineStr' else v)
                    idx=int(row.get('r',len(data)+1))
                    if idx>100000:raise ValueError('请先移除超长空行')
                    data.extend([[]]*(idx-len(data)-1));data.append(vals)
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
def term(t):
    t=re.sub(r'\s+','',unicodedata.normalize('NFKC',plain(t))).replace('–','-')
    if re.fullmatch(r'\d\d[12sS](?:\.0)?',t):return re.sub(r'\.0$','',t).upper()
    m=re.search(r'20(\d\d)[-~—/]\d{4}学年(第一学期|第二学期|第二阶段|短学期)',t)
    if m:return m[1]+{'第一学期':'1','第二学期':'2'}.get(m[2],'S')
    return t
def amount(x):
    x=unicodedata.normalize('NFKC',plain(x))
    if not re.fullmatch(r'\d+(?:\.\d+)?',x):raise ValueError('学分缺失或非数字 '+x)
    v=float(x)
    if not math.isfinite(v):raise ValueError('学分不是有限数值')
    return v
def namekey(s):
    return re.sub(r'\s','',s).translate(str.maketrans('（）','()'))
def records(path,role,rejected=None):
    n=0
    for sheet,raw in sheets(path):
        h={};t='';split_header=False
        for i,row in enumerate(raw,1):
            row=list(map(plain,row))
            if not any(row):continue
            normalized=[re.sub(r'\s','',v) for v in row]
            if '学年学期' in row[0] and ('学年' in row[0][4:] or (len(row)>1 and '学年' in row[1] and '学分' not in row)):
                label=term(''.join(row[:2]))
                t=label if re.fullmatch(r'\d{2}[12S]',label) else ''
                continue
            if any(v in normalized for v in ('课程','课程名称','课程/环节','课程代码','课程编号','课程编码','毕业模块','模块','项目','环节','课程（环节）','课程名')) and any(v in normalized for v in ('学分','获得学分','应修','要求学分','课程学分','实得学分','模块')):
                h={v:j for j,v in enumerate(normalized) if v}
                split_header='外年级/专业' in h and '选课方式' in h and '选课状态' not in h
                continue
            if not h or row[0] in ('选课','状态','已选/免听','合计','总计','小计'):continue
            def col(*keys):
                for k in keys:
                    if k in h and h[k]<len(row) and row[h[k]]:return row[h[k]]
                return ''
            ref=f'{sheet} 第{i}行'
            credit=col('学分','课程学分','要求学分','应修')
            if role=='requirements':
                name=col('项目','模块','毕业模块')
                if name and name not in ('合计','总计','总学分'):
                    n+=1;yield name,amount(credit),ref
                continue
            name=col('课程','课程名称','课程/环节','环节','课程（环节）','课程名')
            code=col('课程代码','课程编号','课程编码','课号','代码')
            m=re.match(r'^[\[【]([A-Za-z0-9_-]+)[\]】]\s*(.*)',name)
            issue=''
            if m:
                if code and re.sub(r'\.0$','',code)!=m[1]:issue='分列代码与课名前代码不一致'
                else:code,name=m.groups()
            if not code and (not name or name in ('合计','小计','总计','课程')):continue
            code=re.sub(r'\.0$','',code)
            if not code or not name:issue='缺课程代码或名称'
            elif not re.fullmatch(r'[\w-]+',code):issue='代码格式异常'
            got=col('获得学分','实得学分','已获学分','取得学分')
            status=col('选课状态','状态','是否通过')
            if role=='selection' and split_header:
                status=(row[8] if len(row)>8 else '') or '状态字段缺失'
            if role=='selection' and ('选课状态' in h or '状态' in h) and not status:status='状态字段缺失'
            this_term=term(col('学年学期','学期','修读学期')) or t
            if got in ('—','-','--','未出','待定','暂无','未出分','待出分','缓考'):got=''
            if role!='grades':got=''
            if role=='grades' and not got and status in ('是','通过','合格','已通过'):got=credit
            if role=='grades' and not got and status in ('否','未通过','不合格','未通过考试'):got='0'
            n+=1
            try:
                face=amount(credit)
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
                study=col('修读状态','学习状态','上课状态'),time=col('上课时间','上课时间地点','上课时间/上课地点','上课时间及地点') or (row[-1] if '周' in row[-1] else ''),status=status,
                module=col('模块','毕业模块'),ref=ref)
    if not n:raise ValueError(f'{Path(path).name} 未找到 {role} 对应表头和数据，请按模板整理。')
def cohort_title(title,year):
    # Only explicitly named cohorts or an all-cohort title are usable.
    val=re.sub(r'\s+','',unicodedata.normalize('NFKC',title))
    if '各年级' in val or '所有年级' in val:return True
    ranges=re.findall(r'(20\d{2})级?[-~—–至](20\d{2})级',val)
    if ranges:return any(int(a)<=year<=int(b) for a,b in ranges)
    return str(year) in re.findall(r'(20\d\d)(?=级|、20\d\d级|,20\d\d级)',val)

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
            k=re.sub(r'\.0$','',k)
            if mod and n and re.fullmatch(r'[A-Za-z0-9_-]+',k) and c:
                result.setdefault(k,[]).append((mod,n,amount(c),f'{name} 第{i}行'))
    return result

def schedule(p):
    seen_header=False
    for sn,rs in sheets(p):
        h={}
        for i,raw in enumerate(rs,1):
            r=list(map(plain,raw))
            normalized=[re.sub(r'\s+','',v) for v in r]
            if '学分' in normalized and ('课程' in normalized or '课程名称' in normalized):
                h={k:j for j,k in enumerate(normalized) if k}
                seen_header=True
                continue
            if not h:continue
            def col(*fields):return next((r[h[k]] for k in fields if k in h and h[k]<len(r) and r[h[k]]),'')
            name=col('课程','课程名称')
            code=re.sub(r'\.0$','',col('课程代码','课程编号','课程编码'))
            if not name:continue
            full=name if name.startswith(('[','【')) else '['+code+']'+name
            kinds='/'.join(filter(None,(col('课程类别一'),col('课程类别二'),col('课程类别'),col('课程性质'),col('修读性质'))))
            yield [str(sn)+' '+str(i),full,col('学分'),col('上课班号','班号','上课班级代码','上课班级'),col('任课教师','教师','主讲教师姓名'),col('上课时间地点','上课时间','上课时间及地点','上课时间/上课地点'),col('校区','开课校区'),kinds,col('合班信息','行政班级')]
    if not seen_header:raise ValueError('课表缺少课程和学分表头，请先核实版本和列名')

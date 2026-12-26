"""One private run from local teaching records. No installation step or intermediate config."""
import argparse
from pathlib import Path
from plan import ROOT,build
from excel_export import export

def run(argv=None):
    p=argparse.ArgumentParser(description='一次读取现有资料，保存并核对一份个人 Excel')
    p.add_argument('--year',type=int)
    p.add_argument('--major')
    p.add_argument('--study-term',default='')
    p.add_argument('--next-term',default='')
    p.add_argument('--study-empty',action='store_true',help='已确认当前没有其他在学课程')
    p.add_argument('--next-empty',action='store_true',help='已确认下期尚未选课')
    p.add_argument('--snapshot-date',default='',help='本人提供的资料日期 YYYY-MM-DD')
    p.add_argument('--focus',choices=['audit','direction'],default='audit')
    for k in ('requirements','grades','selection','plan'):
        p.add_argument('--'+k,nargs='+',default=[])
    p.add_argument('--out',required=True,type=Path)
    opts=vars(p.parse_args(argv))
    out=opts.pop('out').resolve()
    if out.is_relative_to(ROOT) or out.suffix.lower()!='.xlsx' or out.exists():
        p.error('请选择技能目录外未使用过的个人 .xlsx 路径。')
    if not opts['selection'] and not opts['grades']:p.error('至少需要有效成绩或正选记录。')
    if not opts['requirements'] and not opts['selection'] and not opts['plan'] and opts['grades']:
        opts=dict(earned_only=True,grades=opts['grades'])
    else:
        if not opts['year'] or not opts['major']:p.error('核对模块需要本人入学年和专业。')
        if (opts['selection'] or opts['study_empty'] or opts['next_term']) and not opts['study_term']:p.error('请确认在读学期，区分在学和下期已选。')
        if opts['next_empty'] and not opts['next_term']:p.error('确认下期空选时请指明下学期。')
        opts['mode']='compare' if opts['next_term'] else 'check'
        if opts['next_term']:opts['term']=opts['next_term']
    try:
        d=build(opts,Path.cwd())
        totals=d['study']['totals']
        if (opts.get('study_empty') and any(r['status']=='本期修读' for r in d['rows'])) or (opts.get('next_empty') and totals['selectedNext']['codes']):
            raise ValueError('已确认空选的学期出现有效修读记录，请核对学期。')
        export(d,out)
    except (ValueError,OSError,KeyError) as err:p.error(str(err))
    for k in ('totals','counts','message'):
        if d['overview'][k]:print(d['overview'][k])
    if d.get('creditNotice'):print(d['creditNotice'])
    if d['study']['shared']:print(d['study']['shared']['note'],d['study']['shared']['basis'])
    if d.get('referenceNotice'):print(d['referenceNotice'])
    print('已验证双页 Excel',out)
    return d
if __name__=='__main__':run()

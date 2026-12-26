"""Look up one course offline. Never awards credit or modifies the catalog."""
import argparse
from pathlib import Path
from ingest import amount,catalog,term
from online import NOTICE,RULES,TERMS,catalog_match,describe,pair_suggestions,suggestions,discrepancy
from plan import REF,norm


def lookup(year,name,code='',credits=None,semester='',library=None):
    semester=term(semester)
    default=library is None
    if default:library=(REF/'course-library.json')
    bank=catalog(Path(library),year)
    hit=catalog_match(code,name,credits,bank,norm)
    source=RULES['catalog_date']+' 通识库' if default else Path(library).name
    lines=[f'{year} 级 · {source} · {semester or "学期待补"}']
    if hit:
        lines.append(f'课程库归属　{hit[0]} · 课面 {credits:g} 分 · {hit[1]}')
        diff=discrepancy(code,name,credits,bank)
        if diff:lines.append(diff['note'])
        if len(bank[code])>1:lines.append('此代码有多条记录，已同时核对课程名称。')
        lines.append('尚未核对个人教学计划、正选和成绩，本次不计算已获学分。')
        if code.startswith('16'):
            if semester in TERMS:
                limit=TERMS[semester]['external_cap']
                lines.append(f'附件 3 参考情景为外校网课共用 {limit:g} 分。请核实已占额度及分配，不能逐模块重复计入。')
            else:lines.append('外校网课上限和分配待核实，不套用其他学期。')
        elif code.startswith('15'):lines.append('校级慕课须核实对应课程，避免重复计分。')
        for item in pair_suggestions(code,semester,{},bank,norm,name,credits):
            lines.append(f"查重线索　{item['name']} [{item['code']}] {item['credit']:g} 分 · {item['source']}，{item['reason']}。")
    else:
        lines.append('未标记。'+describe(suggestions(code,name,credits,semester,bank,{},norm)))
        if not code or credits is None:lines.append('请从选课结果补齐课程代码和课面学分。')
    return '\n'.join(lines+[NOTICE])


if __name__=='__main__':
    p=argparse.ArgumentParser(description='按入学年查课程库，课名搜索只列候选。')
    p.add_argument('--year',type=int,required=True)
    p.add_argument('--name',required=True)
    p.add_argument('--code',default='')
    p.add_argument('--credits',type=amount)
    p.add_argument('--term',default='')
    p.add_argument('--library',type=Path)
    a=p.parse_args()
    print(lookup(a.year,a.name.strip(),a.code.strip(),a.credits,a.term,a.library))

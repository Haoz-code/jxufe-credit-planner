"""Shared time model. A missing segment must never turn a conflict into a free period."""
from functools import lru_cache
import re

DAYS='一二三四五六日'
PATTERN=re.compile(
    r'(?<![\d\-~至])(\d{1,2})(?:\s*[-~至]\s*(\d{1,2}))?\s*周\s*'
    r'(?:(?:\((单|双)(?:周)?\))|(?:(单|双)周?))?\s*(?:星期|周)?'
    r'([一二三四五六日天])\s*\[\s*(\d{1,2})(?:\s*[-~至]\s*(\d{1,2}))?\s*(?:节)?\s*\]'
)
@lru_cache(maxsize=8192)
def decode(text):
    s=str(text or '').translate(str.maketrans('（）【】［］—–－～','()[][]---~'))
    s=re.sub(r'([一二三四五六日天])\s*第?\s*(\d{1,2}(?:\s*[-~至]\s*\d{1,2})?)节',r'\1[\2]',s)
    slots=set()
    blocks=[]
    matches=list(PATTERN.finditer(s))
    complete=bool(matches) and s.count('[')==len(matches)==s.count(']')
    tail=PATTERN.sub(' ',s)
    if re.search(r'\d\s*周|(?:单|双)周|待定|另行通知|周[一二三四五六日天]',tail):complete=False
    if re.search(r'\d\s*[,、]\s*\d+\s*(?:[-至~]\s*\d+)?周',s):
        # A list such as 1,3,5周 does not establish that all weeks were parsed.
        residue=re.sub(r'\d+\s*[,、]\s*\d+\s*(?:[-至~]\s*\d+)?周','?',tail)
        if re.search(r'\d+\s*[,、]\s*$',s[:matches[0].start()] if matches else s) or residue!=tail:complete=False
    for match in matches:
        a,b,p,q,day,left,right=match.groups()
        parity={'单':1,'双':2,None:0}[p or q]
        a,b,left,right=int(a),int(b or a),int(left),int(right or left)
        if not (1<=a<=b<=60 and 1<=left<=right<=40):
            complete=False
            continue
        if a==b and parity and a%2!=parity%2:
            complete=False
            continue
        day='日' if day=='天' else day
        blocks.append((a,b,day,left,right,parity))
        slots.update((w,day,period) for w in range(a,b+1) if not parity or w%2==parity%2 for period in range(left,right+1))
    return frozenset(slots),bool(complete and slots),tuple(blocks)

def times(text):return decode(text)[0]

def first_meeting(slots):
    w,day,p=min(slots,key=lambda x:(x[0],DAYS.index(x[1]),x[2]))
    return f'第 {w} 周，星期{day}第 {p} 节'

import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool';
const [input,output,preview]=process.argv.slice(2);
if(!input||!output)throw Error('node book.mjs audit.json 输出.xlsx [预览目录] [--full]');
const d=JSON.parse((await fs.readFile(input,'utf8')).replace(/^\uFEFF/,''));
const w=Workbook.create({defaultFont:'Helvetica Neue'});
const [front,detail]=['学分总览','课程明细'].map(n=>w.worksheets.add(n));
const st=d.study,seen=!!st?.seen,shown=!!st?.available;
const navy='#15344D',teal='#056960',ink='#1E3B51',grey='#49647B',pale='#F1F6F9',white='#FFFFFF';
const green=['#DFF4E9','#115F4D'],blue=['#E5F0FE','#1D548D'],amber=['#FFF0CF','#835008'],pink=['#FCE6DF','#933A1E'],gray=['#E8EEF4',grey];
const R=(t,a)=>t.getRange(a),txt=x=>typeof x==='string'&&x.startsWith('=')?"'"+x:x;
const put=(t,a,v)=>R(t,a).values=[[txt(v)]],fx=(t,a,v)=>R(t,a).formulas=[['='+v]],center=(t,a)=>R(t,a).format.horizontalAlignment='center';
const row=(t,i,A)=>t.getRangeByIndexes(i-1,1,1,A.length).values=[A.map(txt)];
const font=(color,bold,size=10)=>({name:'Helvetica Neue',color,bold,size});
function paint(t,a,bg,fg=ink,b=true,size=10){const r=R(t,a);if(bg)r.format.fill=bg;r.format.font=font(fg,b,size)}
function height(t,i,n){R(t,'B'+i).format.rowHeight=n}
function lines(s,width){return String(s??'').split('\n').reduce((h,v)=>h+Math.max(1,Math.ceil([...v].reduce((n,x)=>n+(x.charCodeAt(0)>255?15:8),0)/Math.max(width-18,24))),0)}
function bar(t,i,last,value,bg,fg,b=true,ht=24,size=10){
 const span='B'+i+':'+last+i;R(t,span).merge();put(t,'B'+i,value);paint(t,span,bg,fg,b,size);height(t,i,Math.max(ht,lines(value,t===front?1050:1150)*16+7));
}
function base(t,widths,n,title,subtitle,note,headers){
 const last=String.fromCharCode(65+widths.length),z=R(t,'A1:'+last+n);
 t.showGridLines=false;z.format.font=font(ink,false);z.format.verticalAlignment='center';z.format.wrapText=true;
 R(t,'A1').format.columnWidth=2;widths.forEach((v,i)=>t.getCell(0,i+1).format.columnWidthPx=v);height(t,1,6);
 bar(t,2,last,'  '+title,navy,white,true,33,15);height(t,3,23);
 put(t,'B3',t.name);paint(t,'B3',green[0],teal);center(t,'B3');
 const sub='C3:'+last+'3';R(t,sub).merge();put(t,'C3','  '+subtitle);paint(t,sub,pale,grey,false);
 height(t,4,6);bar(t,5,last,'  '+note,'#EAF7F3',teal,true,28);
 row(t,6,headers);paint(t,'B6:'+last+'6',navy,white);center(t,'B6:'+last+'6');height(t,6,27);
 t.freezePanes.freezeRows(6);
}
const raw=d.rows,missing=raw.filter(r=>r.module==='未标记');
const fw=!!d.rejected.length||d.unmarked.unresolved;
const order=d.summary.map((x,j)=>{
 const a=raw.filter(r=>r.module===x.module),hold=a.some(r=>r.hold&&(r.studied||r.selectedNext));
 const uncertain=a.some(r=>r.status==='状态待核')||d.rejected.length>0;
 const real=x.now>=x.target;
 const ok=real||x.studied>=x.target;
 const score=x.required?9:real?7:hold?2:ok?5:!seen||uncertain?3:shown&&!x.projectedGap?4:fw?1:!shown?3:0;
 const status=['需补选','先核归属','待认定','待补资料','下期已选够','本期已够','','已达标','','学校安排'][score];
 const bg=[pink,amber,amber,amber,blue,green,green,green,gray,gray][score];
 let note=x.tip||'';
 const desc=a=>a.slice(0,2).map(r=>r.name.replace(/[（(]尔雅网络课程[）)]/g,'')+' '+r.credit).join('、')+(a.length>2?' 等 '+a.length+' 门':'');
 const next=a.filter(r=>r.newNext>0),dup=a.filter(r=>r.selectedNext&&!r.newNext);
 if(score===4)note='现差 '+x.studyGap+' 分。'+desc(next)+(next.length>1&&next.every(r=>r.allow>=x.studyGap)?'，任一门通过并计入即可。':'，通过并计入后学分够。');
 else if(score===5)note=desc(a.filter(r=>r.studied&&!r.got))+'，还需核对成绩。';
 else if(score===2)note=desc(a.filter(r=>r.studied||r.selectedNext))+'，可计学分待核实。';
 else if(score===1)note=missing.length?'先确认未标记课程能否计入，再决定是否补选。':'部分记录待核实，先确认选课状态。';
 else if(score===3)note=!seen?'请补本学期正选和学期。':uncertain?'有未确认的课程记录，请核对学期、正选或成绩。':'未提供下学期正选，暂不推算。';
 else if(score===0)note='按现有记录预计还需选 '+x.projectedGap+' 分。可提供学期安排表查班次。';
 else if(score===7)note=desc(a.filter(r=>r.count))||'已达到本模块要求。';
 else if(score===9)note=(dup.length?desc(dup)+' 已修读，重复正选不加分。':'')+(a.some(r=>r.status==='计划未修')?'其他未完成项目按学校安排。':'按学校安排核对。');
 return {...x,j,score,bg,status,note,a,hold,uncertain,real,ok};
}).sort((a,b)=>a.score-b.score||a.j-b.j);
const rows=[...missing,...order.flatMap(x=>x.a)];assert.equal(rows.length,raw.length);
const last=6+rows.length,end=6+order.length,mp=new Map(order.map((x,j)=>[x.module,j+7]));
const range=(k)=>"'课程明细'!$"+k+"$7:$"+k+"$"+last;
const sum=(k,i)=>'SUMIF('+range('B')+',B'+i+','+range(k)+')';
const numformat=rows.some(r=>[r.credit,r.got].some(v=>v!=null&&Math.abs(v*10-Math.round(v*10))>1e-7))?'0.00':'0.0';
const num=(t,a,code=numformat)=>R(t,a).setNumberFormat(code);
const label=st.term?'本学期 '+st.term+(st.next?'   /   下学期 '+st.next:''):'本学期待确认';
const follow=order.filter(x=>x.score<4&&!x.required),done=order.filter(x=>x.real&&!x.required).length;
const plans=order.filter(x=>[4,5].includes(x.score)).length;
const note=d.rejected.length?'有 '+d.rejected.length+' 条记录缺少必要字段。以下只统计可核对的内容，请补原表。':!seen?'缺本学期正选信息。先按已有成绩核对，空缺项不表示学分不足。':
 '选修和限选共 '+order.filter(x=>!x.required).length+' 项     /     '+done+' 项已达标     ·     '+plans+' 项已安排     ·     '+follow.length+' 项还需处理'+(!shown?'     ·     下学期正选待补':'');
base(front,[157,65,68,97,90,110,470],end+11,'江西财经大学   /   学分与选课',d.year+' 级  '+d.major+'     ·     '+label+(st.date?'     ·     '+st.date:''),note,['毕业模块','要求','已学','下学期已选','预计还差','进度','课程与下一步']);
const heads=['所属模块','课程名称','学期','已学','下期已选','已获','已计入','占要求','课程代码','依据或待核原因'];
base(detail,[158,246,82,69,88,69,76,76,112,292],last,'课程明细   /   每个代码只计一次',label+'     ·     '+d.coverage,'未标记的课排在最前。已获看成绩，已计入看模块认定。占要求按单课已计入学分计算。',heads);
const table=detail.tables.add('B6:K'+last,true,'Evidence');table.showFilterButton=true;table.showBandedRows=false;row(detail,6,heads);paint(detail,'B6:K6',navy,white);
for(const [j,r] of rows.entries()){
 const i=j+7,m=mp.get(r.module),status=r.selectedNext&&!r.newNext?'重复正选，已去重':r.status;
 const why=(status==='已获分'?'':status+' · ')+(r.why||r.ref);
 const tm=r.history||r.term||'—';
 row(detail,i,[r.module,r.name,tm,r.studied,shown?r.selectedNext:'—',r.got??'—',r.count,null,r.id,why]);
 if(m)fx(detail,'I'+i,"H"+i+"/'学分总览'!$C$"+m);else put(detail,'I'+i,'—');
 if(j%2)R(detail,'B'+i+':K'+i).format.fill=pale;
 if(!m||r.hold)paint(detail,'B'+i,...amber);else if(r.selectedNext)paint(detail,'F'+i,...blue);
 height(detail,i,Math.max(27,Math.max(lines(r.name,246),lines(r.module,158),lines(why,292),lines(tm,82))*15+7));
}
num(detail,'E7:H'+last,'General');num(detail,'I7:I'+last,'0.0%');center(detail,'D7:J'+last);
for(const [j,x] of order.entries()){
 const i=7+j;
 row(front,i,[x.module,x.target,null,null,null,x.status,x.note]);
 fx(front,'D'+i,sum('E',i));
 if(shown)fx(front,'E'+i,sum('F',i));else put(front,'E'+i,'—');
 if(x.real)put(front,'F'+i,0);
 else if(x.hold||[1,2,3].includes(x.score))put(front,'F'+i,'待核');
 else if(!shown&&!x.ok)put(front,'F'+i,'—');
 else fx(front,'F'+i,'MAX(0,ROUND(C'+i+'-D'+i+(shown?'-E'+i+'+'+(x.selectedNext-x.newNext):'')+',6))');
 if(j%2)R(front,'B'+i+':H'+i).format.fill=pale;
 paint(front,'B'+i,null,navy);paint(front,'G'+i,...x.bg);
 if(x.score===0)paint(front,'F'+i,...pink);
 if(x.selectedNext)paint(front,'E'+i,...blue);
 if(x.required)R(front,'B'+i+':H'+i).format.borders={top:{style:'thin',color:'#84A7B9'}};
 height(front,i,Math.max(30,Math.max(lines(x.note,470),lines(x.module,157))*16+7));
}
center(front,'C7:G'+end);num(front,'C7:F'+end,'General');
for(const [j,x] of order.entries())if(!x.selectedNext&&shown)paint(front,'E'+(7+j),null,'#758B9A',false);
height(front,end+1,6);
let n=end+2;
if(missing.length)bar(front,n++,'H','  未标记 '+missing.length+' 门    '+missing.slice(0,2).map(x=>x.name+' '+x.credit+' 分').join('、')+(missing.length>2?' 等':'')+'。暂未分配到模块，原因见「课程明细」。',amber[0],amber[1],false,26);
const online=rows.filter(r=>r.hold&&r.id.startsWith('16')&&r.module!=='未标记'&&(r.studied||r.selectedNext));
if(online.length)bar(front,n++,'H','  外校网课    '+online.length+' 门已有模块依据。'+(d.limit!=null?'参考上限共 '+d.limit+' 分，':'')+'先核实学校如何分配，再决定是否补选。',amber[0],amber[1],false,25);
bar(front,n++,'H','  已学包含已学完和本学期修读。下学期已选只作前瞻，预计差额假设通过并计入。成绩与模块认定以学校记录为准。',pale,grey,false);
if(d.gradeSeen&&seen)bar(front,n++,'H','  已获 '+d.total+' 分    ·    已学 '+st.totals.studied.credits+' 分，含本学期修读'+(shown?'    ·    下学期已选 '+st.totals.selectedNext.credits+' 分，去重新增 '+st.totals.newNext.credits+' 分':''),pale,grey,false);
if(d.rejected.length)bar(front,n++,'H','  待补原表    '+d.rejected.slice(0,3).map(r=>r.ref+' '+r.reason).join('、'),pink[0],pink[1],false);
if(!d.gradeSeen)bar(front,n++,'H','  当前缺有效成绩，已计入列的零值只供计算，请补充获得学分列。',pale,grey,false);
function validate(b){
 const s=b.worksheets.getItemAt(0),t=b.worksheets.getItemAt(1);
 assert.equal(s.name,'学分总览');assert.equal(t.name,'课程明细');
 function check(ws,addr,x){const v=R(ws,addr).values[0][0];if(typeof x==='number')assert(typeof v==='number'&&Math.abs(x-v)<1e-6,addr+' expected '+x+' got '+v);else assert.equal(v,x)}
 for(const [j,x] of order.entries()){
  const i=j+7;check(s,'D'+i,x.studied);check(s,'E'+i,shown?x.selectedNext:'—');
  check(s,'F'+i,x.real?0:(x.hold||[1,2,3].includes(x.score))?'待核':!shown&&!x.ok?'—':x.projectedGap);
 }
 for(const [j,r] of rows.entries()){
  const m=order.find(x=>x.module===r.module);check(t,'H'+(7+j),r.count);check(t,'I'+(7+j),m?r.count/m.target:'—');
 }
 for(const [sheet,a] of [[s,'B1:H'+n],[t,'B1:K'+last]])assert(!R(sheet,a).values.flat().some(v=>typeof v==='string'&&/^#(REF!|N\/A|DIV\/0!|NAME\?|VALUE!|NULL!|NUM!)/.test(v)));
}
w.recalculate();validate(w);
await fs.mkdir(path.dirname(output),{recursive:true});
await (await SpreadsheetFile.exportXlsx(w)).save(output);
if(preview){
 await fs.mkdir(preview,{recursive:true});
 for(const [t,a,file] of [[front,'A1:H'+n,'overview'],[detail,'A1:K'+Math.min(last,21),'details']]){
  const img=await w.render({sheetName:t.name,range:a,scale:1,format:'png'});
  await fs.writeFile(path.join(preview,file+'.png'),new Uint8Array(await img.arrayBuffer()));
 }
}
const back=await SpreadsheetFile.importXlsx(await FileBlob.load(output));back.recalculate();validate(back);
console.log('Verified compact workbook',order.length,rows.length,output);

import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import {fromRuntime} from './runtime.mjs';
const {Workbook,SpreadsheetFile,FileBlob}=await import('@oai/artifact-tool').catch(fromRuntime);
const [input,output,preview]=process.argv.slice(2);
if(!input||!output)throw Error('node book.mjs audit.json 输出.xlsx [预览目录] [--full]');
const d=JSON.parse((await fs.readFile(input,'utf8')).replace(/^\uFEFF/,''));
const w=Workbook.create({defaultFont:'Helvetica Neue'});
const [front,detail]=['学分总览','课程明细'].map(n=>w.worksheets.add(n));
const st=d.study,seen=!!st?.seen,shown=!!st?.available;
const wine='#811832',accent='#9A1E3C',ink='#372530',grey='#6C5662',pale='#FBF5F2',white='#FFFFFF';
const green=['#DFF4E9','#115F4D'],blue=['#E5F0FE','#1D548D'],amber=['#FFF0CF','#835008'],pink=['#FCE6DF','#933A1E'],gray=['#F1E5E1',grey];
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
 bar(t,2,last,'  '+title,wine,white,true,33,15);height(t,3,23);
 put(t,'B3',t.name);paint(t,'B3','#FCEDEF',accent);center(t,'B3');
 const sub='C3:'+last+'3';R(t,sub).merge();put(t,'C3','  '+subtitle);paint(t,sub,pale,grey,false);
 height(t,4,6);bar(t,5,last,'  '+note,'#FCEDEF',accent,true,28);
 row(t,6,headers);paint(t,'B6:'+last+'6',wine,white);center(t,'B6:'+last+'6');height(t,6,27);
 t.freezePanes.freezeRows(6);
}
const checking=d.mode==='check',compare=!checking,forward=compare&&shown,baseOld=st.baseline;
const raw=d.rows,missing=raw.filter(r=>r.module==='未标记'),t=st.totalsByPeriod;
assert.equal(new Set(raw.map(r=>r.id)).size,raw.length,'重复课程代码');
const earlier=st.previousReport?'上次已学':baseOld?'上次已获':'此前已学',added=baseOld?'本次新增':'本期新增';
const priorities=['需补选','有差额','先核归属','待认定','待核记录','待查成绩','待出分','下期已选够','已达标','学校安排','仅统计'];
const colors=[pink,pink,amber,amber,amber,amber,blue,blue,green,gray,gray];
const desc=a=>a.slice(0,2).map(r=>r.name.replace(/[（(]尔雅网络课程[）)]/g,'')+' '+r.credit+' 分').join('、')+(a.length>2?' 等 '+a.length+' 门':'');
const order=d.summary.map((x,j)=>{
 const a=raw.filter(r=>r.module===x.module),score=priorities.indexOf(x.state),bg=colors[score];
 const next=a.filter(r=>r.netNext>0),wait=a.filter(r=>r.studied&&!r.got&&!r.hold),held=a.filter(r=>r.hold&&(r.studied||r.newNext));
 let note='';
 if(score===7)note='现差 '+x.leftStudy+' 分。'+desc(next)+(next.length>1&&next.every(r=>r.netNext>=x.leftStudy)?'，任选一门通过并计入即可。':'，通过并计入后够分。');
 else if(score===6)note=desc(wait)+'，通过并计入后够分。';
 else if(score===3)note=desc(held)+'，可计学分待核实。';
 else if(score===2)note=missing.length?(d.gradeSeen?'按已计成绩还差 '+x.gap+' 分。':'')+'先核实未标记课程的归属。':'部分记录待核，请先查原表。';
 else if(score===4)note='核对缺失学期、修读状态或成绩。';
 else if(score===5)note='仅有修读记录，请查有效成绩。';
 else if(score===0)note='假设通过并认定，仍差 '+x.leftNext+' 分。';
 else if(score===8)note=desc(a.filter(r=>r.count))||'已达到本模块要求。';
 else if(score===9){
  const remaining=a.filter(r=>r.status==='计划未修');
  note=remaining.length?remaining.slice(0,3).map(r=>r.name+' '+r.credit+' 分').join('、')+(remaining.length>3?' 等 '+remaining.length+' 项':''):'按学校计划核对。';
 }
 else if(score===1)note=wait.length?desc(wait)+'，通过并获认定后还差 '+x.leftStudy+' 分。':(desc(a.filter(r=>r.count))||'尚无可计入的通过记录。');
 if(x.noTarget)note=x.tip;
 else if(x.undated&&compare)note='有 '+x.undated+' 分学期待核，已保留在已学。';
 if(x.inStudy<x.studied&&!x.review&&score!==8)note+=' 按认定额度计算。';
 const label=x.displayState||x.state;
 if(label!==x.state && ['待查成绩','待核记录'].includes(label))
   note=label==='待查成绩'?'请补有效成绩。':(checking&&d.gradeSeen?'按已确认的课程还差 '+x.gap+' 分。':'')+'先核实课程归属、修读状态和学期。';
 const tint=label==='在学或待分'?amber:['待认定','待核记录','待查成绩','先核归属'].includes(label)?gray:bg;
 return {...x,j,score,bg:tint,note,a,label};
}).sort((a,b)=>a.score-b.score||a.j-b.j);
const rows=[...missing,...order.flatMap(x=>x.a)];assert.equal(rows.length,raw.length);
const last=6+rows.length,end=6+order.length,mp=new Map(order.map((x,j)=>[x.module,j+7]));
const range=(k)=>"'课程明细'!$"+k+"$7:$"+k+"$"+last;
const sum=(k,i)=>'SUMIF('+range('B')+',B'+i+','+range(k)+')';
const num=(t,a,code='General')=>R(t,a).setNumberFormat(code);
const label=(st.term?'截至 '+st.term+' 学期':'按所提供记录')+(forward?'   /   前瞻 '+st.next+' 学期':'');
const overview=d.overview;
const title=(overview?.title||'当前学分自查')+(checking?'':baseOld?'   /   两次记录对比':'   /   学分变化对比');
const done=order.filter(x=>x.state==='已达标').length,modules=order.filter(x=>!x.required&&!x.noTarget).length;
const S=st.totals,stamp=st.date?'     ·     '+st.date:'';
const known=d.gradeSeen?'成绩已获 '+d.total+' 分':'成绩待查';
const split=earlier+' '+t.before+' 分     +     '+added+' '+t.added+' 分'+(t.undated?'     +     学期待核 '+t.undated+' 分':'');
const lead=overview?[overview.totals,overview.counts].filter(Boolean).join('\n'):checking?known+'      /      已学 '+S.studied.credits+' 分'+(seen?'（含修读中）':'（按现有记录）')+(d.gradeSeen&&modules?'      /      选修及限选 '+modules+' 项中 '+done+' 项已达标':''):
 split+'     =     已学 '+S.studied.credits+' 分'+(forward?'      /      下期新增 '+S.newNext.credits+' 分':'');
const head=checking?['毕业模块','要求','已获计入',overview?'在学或待分':'已学','当前还差','进度','课程与说明']:['毕业模块','要求',earlier,added,'已学',...(forward?['下期新增']:[]),forward?'预计还差':'学完还差','进度','课程与说明'];
const widths=checking?[144,65,88,97,90,108,459]:[150,62,82,82,62,...(forward?[82]:[]),85,101,389];
const letter=i=>String.fromCharCode(65+i),z=letter(head.length),state=letter(head.length-1),gap=letter(head.length-2);
base(front,widths,end+12,'江财学分统计助手   /   '+title,d.earnedOnly?d.profile:d.year+' 级  '+d.major+'     ·     '+label+stamp,lead,head);
const heads=['所属模块','课程名称','学期',...(checking?['课面','已学']:[earlier,added]),'已获','实得计入','占要求','课程代码',...(forward?['下期新增']:[]),'状态与认定依据'];
const width=[148,232,86,87,86,72,98,80,116,...(forward?[90]:[]),missing.length?388:298],dz=letter(heads.length);
const detailNote='每门课只列一次。占要求按实得计入学分计算。横线表示暂无成绩或暂不适用，待核课程保留原始学分。';
base(detail,width,last,'课程明细   /   '+title,label+'     ·     '+known+'     ·     '+rows.length+' 条去重记录'+(rows.some(r=>r.status==='计划未修')?'（含计划项目）':''),detailNote,heads);
const table=detail.tables.add('B6:'+dz+last,true,'Evidence');table.showFilterButton=true;table.showBandedRows=false;row(detail,6,heads);paint(detail,'B6:'+dz+'6',wine,white);
for(const [j,r] of rows.entries()){
 const i=j+7,m=mp.get(r.module);
 const duplicate=r.selectedNext&&!r.newNext;
 const status=(r.converted?'上次在学，本次出分 · ':r.newlyEarned?'新获学分 · ':'')+(r.undated&&compare?'学期待核 '+r.undated+' 分 · ':'')+(duplicate?'同码已去重 · ':'')+(r.status==='已获分'?'':r.status+' · ');
 const why=status+(r.why||r.ref);
 const tm=r.status==='计划未修'?'—':r.displayTerm||r.term||'—';
 const counted=r.got==null?'—':r.hold&&r.got?'待核':r.count;
 row(detail,i,[r.module,r.name,tm,...(checking?[r.credit,r.studied]:[r.before,r.added]),r.got??'—',counted,null,r.id,...(forward?[r.newNext]:[]),why]);
 if(m&&!order[m-7].noTarget&&typeof counted==='number')fx(detail,'I'+i,"H"+i+"/'学分总览'!$C$"+m);else put(detail,'I'+i,'—');
 if(j%2)R(detail,'B'+i+':'+dz+i).format.fill=pale;
 if(!m||r.hold)paint(detail,'B'+i,...amber);
 if(forward&&r.newNext)paint(detail,'K'+i,...blue);
 if(compare&&r.added)paint(detail,'F'+i,...blue);
 if(r.newlyEarned)paint(detail,'G'+i,...green);
 height(detail,i,Math.min(409,Math.max(27,Math.max(lines(r.name,232),lines(r.module,148),lines(why,width.at(-1)),lines(tm,86))*15+7)));
}
num(detail,'E7:H'+last);num(detail,'I7:I'+last,'0.0%');center(detail,'D7:'+(forward?'K':'J')+last);
const gradeGap=x=>x.noTarget?'—':d.gradeSeen?x.gap:'待查';
const projected=x=>x.noTarget?'—':x.forecast??'待核';
for(const [j,x] of order.entries()){
 const i=7+j;
 row(front,i,[x.module,x.target??'—',...Array(head.length-4).fill(null),x.label,x.note]);
 if(checking){
  if(d.gradeSeen)fx(front,'D'+i,sum('H',i));else put(front,'D'+i,'待查');
  if(d.gradeSeen&&!x.noTarget)fx(front,'F'+i,'MAX(0,ROUND(C'+i+'-D'+i+',6))');else put(front,'F'+i,gradeGap(x));
  if(!overview)fx(front,'E'+i,sum('F',i));
  else if(x.pendingCredits==null)put(front,'E'+i,'—');
  else fx(front,'E'+i,'ROUND('+sum('F',i)+'-'+sum('G',i)+',6)');
 }else{
  fx(front,'D'+i,sum('E',i));fx(front,'E'+i,sum('F',i));
  fx(front,'F'+i,'ROUND(D'+i+'+E'+i+'+'+x.undated+',6)');
  if(forward)fx(front,'G'+i,sum('K',i));
  const excluded=Number((x.studied-x.inStudy+(forward?x.newNext-x.netNext:0)).toFixed(6));
  if(x.forecast==null)put(front,gap+i,projected(x));
  else fx(front,gap+i,'MAX(0,ROUND(C'+i+'-F'+i+(forward?'-G'+i:'')+'+'+excluded+',6))');
 }
 if(j%2)R(front,'B'+i+':'+z+i).format.fill=pale;
 paint(front,'B'+i,null,wine);paint(front,state+i,...x.bg);
 if(x.score<2&&x.bg===pink)paint(front,gap+i,...pink);
 if(forward&&x.newNext)paint(front,'G'+i,...blue);
 if(compare&&x.added)paint(front,'E'+i,...blue);
 if(x.required)R(front,'B'+i+':'+z+i).format.borders={top:{style:'thin',color:'#D59FA4'}};
 height(front,i,Math.max(30,Math.max(lines(x.note,widths.at(-1)),lines(x.module,widths[0]))*16+7));
}
if(order.length){center(front,'C7:'+state+end);num(front,'C7:'+gap+end)}
height(front,end+1,6);
let n=end+2;
const info=(s,c=[pale,grey])=>bar(front,n++,z,'  '+s,...c,false,25);
if(overview&&!d.statsOnly)info(overview.message,['#FCEDEF',accent]);
if(overview&&compare)info(split);
if(d.statsOnly)info('仅统计已有课程。未提供毕业学分要求，暂不判断达标或差额。请到「课程明细」逐门核对。',amber);
if(st.change)info(st.change.note,green);
if(missing.length){
 const units=k=>Number(missing.reduce((v,r)=>v+r[k],0).toFixed(6));
 const what=missing.length<=2?missing.map(x=>x.name+' '+x.credit+' 分').join('、'):'已学 '+units('studied')+' 分'+(forward?'，下期新增 '+units('newNext')+' 分':'');
 info('未标记 '+missing.length+' 门    '+what+'。已保留在总数中，暂未分配到模块。详见「课程明细」前 '+missing.length+' 行。',amber);
}
if(st.shared?.breakdown)info(st.shared.breakdown);
if(st.shared)info('外校网课    '+st.shared.note+(st.shared.basis?'  参考 '+st.shared.basis:''),amber);
if(d.referenceNotice)info(d.referenceNotice);
if(d.creditNotice)info(d.creditNotice,amber);
if(!d.gradeSeen)info('缺有效成绩，实得和实得差额待查。仅统计有修读依据的课程。',amber);
if(!seen&&d.enrollment.codes&&!baseOld)info('本学期修读信息不全。只汇总有依据的部分，空缺不能视为未修。',amber);
if(compare&&forward&&S.selectedNext.credits>S.newNext.credits)info('已去重    下期有 '+(S.selectedNext.codes-S.newNext.codes)+' 门课程已在「已学」中，保留原记录，新增学分只计算其余课程。');
if(d.earnedOnly)info('同一课程代码只计一次。请核对「课程明细」中的获得学分。');
else if(d.statsOnly)info(known+'。已学含修读中，下学期已选仅作前瞻。');
else if(checking)info('当前还差按已获且确认计入的学分计算。横线表示未提供或不适用。');
else info(known+'。已学含修读中。'+(forward?'下期新增只作前瞻。':'')+'差额按课程通过并获认定估算，待核项目请查「课程明细」。');
if(d.rejected.length)info('待补原表    '+d.rejected.slice(0,3).map(r=>r.ref+' '+r.reason).join('、'),pink);
function validate(b){
 const s=b.worksheets.getItemAt(0),t=b.worksheets.getItemAt(1);
 assert.equal(s.name,'学分总览');assert.equal(t.name,'课程明细');
 function check(ws,addr,x){const v=R(ws,addr).values[0][0];if(typeof x==='number')assert(typeof v==='number'&&Math.abs(x-v)<1e-6,addr+' expected '+x+' got '+v);else assert.equal(v,x)}
 for(const [j,x] of order.entries()){
  const i=j+7;
  const vals=checking?[d.gradeSeen?x.now:'待查',overview?(x.pendingCredits??'—'):x.studied,gradeGap(x)]:[x.before,x.added,x.studied,...(forward?[x.newNext]:[]),projected(x)];
  vals.forEach((v,k)=>check(s,letter(k+3)+i,v));check(s,state+i,x.label);
 }
 for(const [j,r] of rows.entries()){
  const m=order.find(x=>x.module===r.module);
  const counted=r.got==null?'—':r.hold&&r.got?'待核':r.count;
  check(t,'H'+(7+j),counted);check(t,'I'+(7+j),m&&!m.noTarget&&typeof counted==='number'?r.count/m.target:'—');
  check(t,'J'+(7+j),r.id);if(forward)check(t,'K'+(7+j),r.newNext);
 }
 for(const [sheet,a] of [[s,'B1:'+z+n],[t,'B1:'+dz+last]])assert(!R(sheet,a).values.flat().some(v=>typeof v==='string'&&/^#(REF!|N\/A|DIV\/0!|NAME\?|VALUE!|NULL!|NUM!)/.test(v)));
}

w.recalculate();validate(w);
await fs.mkdir(path.dirname(output),{recursive:true});
await (await SpreadsheetFile.exportXlsx(w)).save(output);
if(preview){
 await fs.mkdir(preview,{recursive:true});
 for(const [t,a,file] of [[front,'A1:'+z+n,'overview'],[detail,'A1:'+dz+Math.min(last,21),'details']]){
  const img=await w.render({sheetName:t.name,range:a,scale:1,format:'png'});
  await fs.writeFile(path.join(preview,file+'.png'),new Uint8Array(await img.arrayBuffer()));
 }
}
const back=await SpreadsheetFile.importXlsx(await FileBlob.load(output));back.recalculate();validate(back);
console.log('Verified compact workbook',order.length,rows.length,output);

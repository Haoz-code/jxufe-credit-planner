import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import {fromRuntime} from './runtime.mjs';
const {Workbook,SpreadsheetFile,FileBlob}=await import('@oai/artifact-tool').catch(fromRuntime);
const file=process.argv[2],target=process.argv[3],preview=process.argv[4];
if(!target)throw Error('node book.mjs audit.json 输出.xlsx [预览目录]');
const d=JSON.parse((await fs.readFile(file,'utf8')).replace(/^\uFEFF/,''));
const w=Workbook.create({defaultFont:'Helvetica Neue'});
const names=['实得与待核','逐课构成','待核与风险','选课安排','备选班次','冲突明细','修读记录','核对依据'];
names.splice(1,0,'模块明细');
names.unshift("选课总览","未标记","正选对照");
const [sel,un,ledger,s,parts,c,u,p,a,clash,h,e]=names.map(n=>w.worksheets.add(n));
const wine='#811832',accent='#9A1E3C',ice='#FBF5F2',blush='#FCEDEF',ink='#372530',grey='#6C5662',amber='#FFF2D5',rose='#FFE8DB',red='#9E3D15';
const font=(color=ink,bold=false,size=10)=>({name:'Helvetica Neue',size,color,bold});
const col=i=>String.fromCharCode(65+i),range=(ws,r)=>ws.getRange(r),safe=x=>typeof x==='string'&&x.startsWith('=')?"'"+x:x;
function row(t,n,arr){t.getRangeByIndexes(n-1,1,1,arr.length).values=[arr.map(safe)]}
const one=(t,addr,x)=>range(t,addr).values=[[safe(x)]],formula=(t,addr,x)=>range(t,addr).formulas=[['='+x]];
function paint(t,addr,bg,fg,b=true){const r=range(t,addr);r.format.fill=bg;r.format.font=font(fg,b)}
const precision=[...d.rows.flatMap(x=>[x.credit,x.allow,x.got||0]),...d.summary.map(x=>x.target)].some(v=>Math.abs(v*10-Math.round(v*10))>1e-7);
const numeric=precision?'0.0#####':'0.0';
function num(t,addr,code=numeric){let y=range(t,addr);y.setNumberFormat(code);y.format.horizontalAlignment='right'}
function init(t,widths,n,title,note,freeze=true){
 const l=col(widths.length);t.showGridLines=false;const z=range(t,'A1:'+l+n);
 z.format.font=font();z.format.verticalAlignment='center';z.format.rowHeight=22;
 range(t,'A1').format.columnWidth=2;widths.forEach((v,i)=>t.getCell(0,i+1).format.columnWidthPx=v);
 for(let m of [1,4])range(t,'B'+m).format.rowHeight=6;
 one(t,'B2',title);range(t,'B2').format.font=font(wine,true,14);range(t,'B2').format.rowHeight=29;
 range(t,'B2:'+l+'2').format.borders={bottom:{style:'thin',color:'#D59FA4'}};
 one(t,'B3',t.name);range(t,'B3').format.font=font(accent,true);one(t,'B5',note);range(t,'B5:'+l+'5').merge();range(t,'B5').format.wrapText=true;range(t,'B5').format.rowHeight=lineHeight(note,widths.reduce((a,b)=>a+b,0),22);
 range(t,'B5').format.font={...font(grey),italic:true};
 if(freeze)t.freezePanes.freezeRows(6);
}
function head(t,n,items){row(t,n,items);let pos='B'+n+':'+col(items.length)+n;
 paint(t,pos,wine,'#FFFFFF');let x=range(t,pos);x.format.horizontalAlignment='center';x.format.wrapText=true;x.format.rowHeight=31;x.format.borders={insideVertical:{style:'thin',color:'#FFFFFF'}}}
function band(t,n,l,title){one(t,'A'+n,'');one(t,'B'+n,title);paint(t,'B'+n+':'+l+n,blush,accent);range(t,'B'+(n+1)).format.rowHeight=6}
function stripe(t,st,en,l,height=30){if(st>en)return;let r=range(t,'B'+st+':'+l+en);r.format.rowHeight=height;r.format.wrapText=true;
 for(let i=st+1;i<=en;i+=2)range(t,'B'+i+':'+l+i).format.fill=ice}
function table(t,last,en,name,labels,ht){if(en>6){const b=t.tables.add('B6:'+last+en,true,name);b.showFilterButton=true;b.showBandedRows=false}
 head(t,6,labels);stripe(t,7,en,last,ht)}
function mark(t,addr,cond,bg,fg){range(t,addr).conditionalFormats.addCustom('='+cond,{fill:bg,font:{bold:true,color:fg}})}
function lineHeight(content,px,minHeight=28){
 const count=String(content??'').split('\n').reduce((n,x)=>n+Math.max(1,Math.ceil([...x].reduce((l,z)=>l+(z.charCodeAt(0)>255?15:8),0)/Math.max(30,px-21))),0);
 return Math.min(390,Math.max(minHeight,5+count*16));
}
function fit(t,first,arr,widths,minHeight){
 for(const [j,rec] of arr.entries()){
  const height=Math.max(minHeight,...rec.map((v,i)=>lineHeight(v,widths[i]||150,minHeight)));
  if(height>minHeight)range(t,'B'+(first+j)).format.rowHeight=height;
 }
}
function frame(t,arr,labels,widths,title,subtitle,ht,tn){
 const end=arr.length+6;init(t,widths,Math.max(end,8),title,subtitle);head(t,6,labels);
 if(arr.length){t.getRangeByIndexes(6,1,arr.length,labels.length).values=arr.map(r=>r.map(safe));table(t,col(labels.length),end,tn,labels,ht);fit(t,7,arr,widths,ht)}
 else one(t,'B7','暂无记录');
 return end
}
const unknown=d.rows.filter(x=>x.module==='未标记'),unresolved=d.unmarked.unresolved;
const unEnd=frame(un,unknown.map(x=>[x.id,x.name,x.term,x.credit,x.got??'—',x.why,'','',String(d.year),d.major]),
 ['课程代码','课程名称','学期','课面','实得','未标记原因','补充模块','依据或说明','入学年','专业方向'],
 [123,214,67,62,64,295,160,194,83,150],
 '未标记课程   '+unknown.length+' 门  ·  '+(d.gradeSeen?'实得 '+d.unmarked.earned+' 分':'实得学分待查'),
 '建议核实教务。课程保留在已选或实得总数，暂不计入任何模块。核实后填黄色栏，保存副本交给助手重算。',70,'Unmarked');
if(unknown.length){
 paint(un,'H7:I'+unEnd,amber,'#774304',false);
 num(un,'E7:F'+unEnd);range(un,'B7:B'+unEnd).setNumberFormat('@');
 const mods=d.summary.map(x=>x.module);
 if(!d.statsOnly&&mods.length&&mods.join(',').length<240&&mods.every(x=>!/[",;]/.test(x)))range(un,'H7:H'+unEnd).dataValidation={rule:{type:'list',values:mods}};
}
const nx=Math.max(9,unEnd+2);
band(un,nx,'K','怎样补充归属');
one(un,'B'+(nx+2),'1   先查培养方案中的理论课程或实践环节。旧课、新课或慕课没有对应记录时，向学院教务办核对修读当年的认定口径。');
one(un,'B'+(nx+3),'2   在 H 列填“选课总览”里的模块名，I 列可填依据或说明。不确定的行留空。填写后需要重新生成报告。');
one(un,'B'+(nx+4),'3   也可以直接回复“课程代码 ____，修读学期 ____，归入 ____，依据 ____”。部分学分或共享限额请另外说明。');
one(un,'B'+(nx+6),'本人补充只用于本份记录。未标记不代表该课程无效，单凭课程名称或其他年级的课表不做归类。');
if(d.questions.length){
 band(un,nx+8,'K','给学院教务办的咨询内容   ·   可复制下方文字，发送前请自行核对');
 const start=nx+10;
 for(const [j,msg] of d.questions.entries()){
  const i=start+j;
  const z=range(un,'B'+i+':K'+i);z.merge();z.format.wrapText=true;z.format.rowHeight=32;
  one(un,'B'+i,msg);
  if(msg.startsWith('我是 '))paint(un,'B'+i+':K'+i,ice,wine,true);
  else z.format.font=font(grey,false,10);
 }
}
const rejectStart=nx+(d.questions.length?11+d.questions.length:8);
if(d.rejected.length){
 band(un,rejectStart,'K','资料待补   ·   以下原始行缺关键字段或彼此冲突，暂未计入合计，请补原始表格');
 head(un,rejectStart+2,['代码','课程','学期','课面','实得','待补原因','来源','记录位置','入学年','专业']);
 stripe(un,rejectStart+3,rejectStart+2+d.rejected.length,'K',55);
 d.rejected.forEach((r,i)=>row(un,rejectStart+3+i,[r.id||'缺代码',r.name||'缺名称',r.term||'待核',r.credit||'—',r.got||'—',r.reason,({selection:'正选',grades:'成绩',plan:'计划'})[r.role],r.ref,String(d.year),d.major]));
}
const ce=d.rows.length+6, se=Math.max(7,d.summary.length+6), off=se+5,foot=off+d.official.length+2;
init(s,[199,69,83,77,77,87,94,80,111,335],off+d.official.length+10,d.profile+'   学分核对',d.gradeSeen?d.coverage+'。已计只包括已定位且获分的学分。此处差额按成绩计算，当前选课请看“选课总览”。':'缺少有效成绩。已计按零作为计算起点，差额是待核上限，不能据此判定未通过。',false);
head(s,6,['毕业模块','要求','已计','未获分正选','待核','实得差额','通过后差','完成度','判断','核对提示']);
stripe(s,7,se,'K',31);
if(!d.summary.length)one(s,'B7','毕业要求待补');
init(c,[171,260,73,78,108,88,91,77,80,76,90,101,85,126,395,174,160,90,94,105,127,97],ce,'每门课计了多少分','黄色栏可更新认定和上限。未标记课程请到“未标记”表补充归属。单门占比按实际计入的学分计算。');
const ch=['所属模块','课程名称','课面','实得','修读状态','认定','可计上限','已计','未获分正选','待核','占要求','占已计','学期','课程代码','归属依据','记录位置','选课学期','正选标记','历次正选','预计计入','对照分类','已获分标记'];
head(c,6,ch);
c.getRangeByIndexes(6,1,d.rows.length,ch.length).values=d.rows.map(x=>[x.module,x.name,x.credit,x.got??'—',x.status,x.module==='未标记'?'未标记':x.hold?'待核':'计入',x.allow,null,null,null,null,null,x.term,x.id,x.why,x.ref,x.history,x.repeat?1:0,null,null,x.ledger,null].map(safe));
table(c,'W',ce,'CourseParts',ch,43);
fit(c,7,d.rows.map(x=>[x.module,x.name,x.why,x.ref,x.history,x.term]),[171,260,395,174,160,101],43);
num(c,'T7:U'+ce);
paint(c,'G7:H'+ce,amber,'#774304',false);
range(c,'G7:G'+ce).dataValidation={rule:{type:'list',values:['计入','待核','排除','未标记']}};
c.dataValidations.add({range:'H7:H'+ce,rule:{type:'decimal',operator:'greaterThanOrEqual',formula1:0}});
for(const k of ['D','E','H','I','J','K'])num(c,k+'7:'+k+ce);
num(c,'L7:M'+ce,'0.0%');
for(let i=7;i<=ce;i++){
 formula(c,'T'+i,'S'+i+'*D'+i);
 formula(c,'U'+i,'IF(OR(B'+i+'="未标记",G'+i+'<>"计入",F'+i+'="未通过",F'+i+'="状态待核",COUNT(H'+i+')=0,H'+i+'<0,H'+i+'>D'+i+'),0,IF(F'+i+'="已获分",I'+i+',MIN(T'+i+',H'+i+')))');
 formula(c,'W'+i,'IF(AND(COUNT(E'+i+')=1,E'+i+'>0),1,0)');
 const active='AND(B'+i+'<>"未标记",G'+i+'="计入",COUNT(H'+i+')=1,H'+i+'>=0,H'+i+'<=D'+i+')';
 const denom=k=>"SUMIF('实得与待核'!$B$7:$B$"+se+",B"+i+",'实得与待核'!$"+k+"$7:$"+k+"$"+se+")";
 const ratio=k=>'IF('+denom(k)+'>0,I'+i+'/'+denom(k)+',"—")';
 range(c,'I'+i+':M'+i).formulas=[[
 '=IF(AND('+active+',F'+i+'="已获分",COUNT(E'+i+')=1),MIN(E'+i+',H'+i+'),0)',
 '=IF(AND('+active+',OR(F'+i+'="待出分",F'+i+'="本期修读",F'+i+'="结课待分",F'+i+'="下期已选")),H'+i+',0)',
 '=IF(AND(B'+i+'<>"未标记",G'+i+'="待核",F'+i+'<>"未通过",COUNT(H'+i+')=1),MAX(0,MIN(D'+i+',H'+i+',IF(F'+i+'="已获分",E'+i+',D'+i+'))),0)',
 '='+ratio('C'),'='+ratio('D')]];
}
mark(c,'B7:B'+ce,'B7="未标记"',rose,red);
mark(c,'H7:H'+ce,'OR(COUNT(H7)=0,H7<0,H7>D7)',rose,red);
mark(c,'I7:I'+ce,'I7>0',blush,accent);
mark(c,'G7:G'+ce,'G7="待核"',rose,red);
let sums=(letter,i)=>"SUMIF('逐课构成'!$B$7:$B$"+ce+",B"+i+",'逐课构成'!$"+letter+"$7:$"+letter+"$"+ce+")";
for(let [j,x] of d.summary.entries()){
 let i=j+7;row(s,i,[x.module,x.target]);one(s,'K'+i,x.tip);
 range(s,'D'+i+':J'+i).formulas=[['='+sums('I',i),'='+sums('J',i),'='+sums('K',i),
 '=IF(C'+i+'>0,MAX(0,ROUND(C'+i+'-D'+i+',6)),"—")',
 '=IF(C'+i+'>0,MAX(0,ROUND(C'+i+'-D'+i+'-E'+i+',6)),"—")',
 '=IF(C'+i+'>0,MIN(1,D'+i+'/C'+i+'),"—")',
 '=IF(OR(C'+i+'<=0,COUNT(C'+i+')=0),"缺要求",IF(G'+i+'=0,"已满足",IF(H'+i+'=0,"预计达标",IF(F'+i+'>0,"认定待核",'+(!d.gradeSeen?'"缺成绩"':x.required?'"学校安排"':unresolved?'"先核实"':'"有缺口"')+'))))']];
}
num(s,'C7:H'+se);num(s,'I7:I'+se,'0%');range(s,'J7:J'+se).format.horizontalAlignment='center';
for(const [val,bg,fg] of [['已满足',blush,accent],['有缺口',rose,red],['先核实',amber,'#835302'],['预计达标','#DFEDFF','#1B5597'],['认定待核',amber,'#80510D'],['缺要求',rose,red]])mark(s,'J7:J'+se,'J7="'+val+'"',bg,fg);
const paired=!!d.study?.term,checking=d.mode==='check';
const alert=d.rejected.length?'有 '+d.rejected.length+' 条资料待补，合计仅含已核对行。见“未标记”表。':!d.enrollment.codes?'没有有效正选，暂无法判断已选覆盖。':!d.gradeSeen?'未提供有效成绩，只能核对正选。':'本学期待核。此页汇总全部有效正选，不等于本学期在学。';
init(sel,[182,86,90,84,92,94,97,107,125,304],se+10,paired?d.year+'级 '+d.major+(checking?'   当前学分自查':'   学分变化对比'):d.profile+'   历次正选统计',paired?d.study.brief:d.scope+'　｜　'+alert,true);
if(d.rejected.length||!d.gradeSeen||!d.enrollment.codes)paint(sel,'B5:K5',amber,red);
const budgetLimit=d.limit!=null?("'实得与待核'!E"+(foot+1)+">'实得与待核'!C"+(foot+1)):'';
const affected=new Set(d.rows.filter(x=>x.id.startsWith('16')).map(x=>x.module));
const end=se+2,ux=se+1;
if(!paired){
head(sel,6,['模块','要求','已选门数','历次正选','已计实得','未获分正选','认定待核','账面差额','选课判断','核对提示']);
stripe(sel,7,se,'K',33);
for(const [j,x] of d.summary.entries()){
 const i=j+7;one(sel,'B'+i,x.module);
 if(!d.gradeSeen&&!x.required)one(s,'J'+i,'缺成绩');
 if(budgetLimit&&affected.has(x.module)&&d.gradeSeen){
  const prev=range(s,'J'+i).formulas[0][0].replace(/^=/,'');
  formula(s,'J'+i,'IF(E'+(foot+1)+'>C'+(foot+1)+',"额度超限",'+prev+')');
 }one(sel,'K'+i,x.tip);
 const link=k=>"='实得与待核'!"+k+i;
 const amt=k=>"=SUMIF('逐课构成'!$B$7:$B$"+ce+",B"+i+",'逐课构成'!$"+k+"$7:$"+k+"$"+ce+")";
 const gap=d.enrollment.codes?'=MAX(0,ROUND(C'+i+'-('+amt('U').slice(1)+'),6))':'="—"';
 let label=x.required?'="学校安排"':!d.enrollment.codes?'="缺正选记录"':'=IF(H'+i+'>0,"认定待核",IF(I'+i+'>0,"'+(unresolved?'先核实':'还需选课')+'","已选覆盖"))';
 if(budgetLimit&&affected.has(x.module))label='=IF('+budgetLimit+',"额度超限",'+label.slice(1)+')';
 if(!x.required)label='=IF(OR(COUNT(C'+i+')=0,C'+i+'<=0),"缺要求",'+label.slice(1)+')';
 range(sel,'C'+i+':J'+i).formulas=[[link('C'),amt('S'),amt('T'),d.gradeSeen?link('D'):'="待查"',link('E'),link('F'),x.required?'="—"':'=IF(H'+i+'>0,"待核",'+gap.slice(1)+')',label]];
}
mark(s,'J7:J'+se,'J7="额度超限"',rose,red);
fit(sel,7,d.summary.map(x=>[x.tip,x.module]),[304,182],33);
fit(s,7,d.summary.map(x=>[x.tip,x.module]),[335,199],31);
num(sel,'C7:C'+se);num(sel,'D7:D'+se,'0');num(sel,'E7:I'+se);range(sel,'J7:J'+se).format.horizontalAlignment='center';
for(const [v,b,f] of [['已选覆盖',blush,accent],['还需选课',rose,red],['额度超限',rose,red],['缺要求',rose,red],['先核实',amber,'#835302'],['认定待核',amber,'#835302'],['学校安排','#E5EEFD',wine]])mark(sel,'J7:J'+se,'J7="'+v+'"',b,f);

row(sel,ux,['未标记','—',d.unmarked.codes,d.unmarked.enrolled,0,'—','—','—',unknown.length?'建议核实教务':d.rejected.length?'有资料待补':'暂无',unknown.length?'见“未标记”表。保留总数，未分配到模块。':d.rejected.length?'另有字段缺失的行，见“未标记”表。':'有效记录中没有未标记的课程。']);
paint(sel,'B'+ux+':K'+ux,(unknown.length||d.rejected.length)?amber:ice,(unknown.length||d.rejected.length)?'#774304':grey);
range(sel,'B'+ux+':K'+ux).format.rowHeight=33;range(sel,'K'+ux).format.wrapText=true;num(sel,'E'+ux+':F'+ux);range(sel,'C'+ux+':J'+ux).format.horizontalAlignment='center';
one(sel,'B'+end,'正选去重合计');
formula(sel,'D'+end,"SUM('逐课构成'!S7:S"+ce+")");formula(sel,'E'+end,"SUM('逐课构成'!T7:T"+ce+")");
one(sel,'F'+end,'正选记录');one(sel,'G'+end,d.enrollment.records);one(sel,'H'+end,'实得合计');if(!d.gradeSeen)one(sel,'I'+end,'待查');else formula(sel,'I'+end,"SUM('逐课构成'!E7:E"+ce+")");paint(sel,'B'+end+':K'+end,blush,accent);range(sel,'D'+end+':I'+end).format.horizontalAlignment='center';
one(sel,'B'+(end+1),'已定位到模块');formula(sel,'D'+(end+1),'SUM(D7:D'+se+')');formula(sel,'E'+(end+1),'SUM(E7:E'+se+')');
one(sel,'F'+(end+1),'含认定待核的课程，已定位仅代表查到了对应模块。');paint(sel,'B'+(end+1)+':K'+(end+1),ice,grey,false);
range(sel,'D'+(end+1)+':E'+(end+1)).format.horizontalAlignment='center';
one(sel,'B'+(end+2),'账面差额按当前可定位课程估算，未标记及认定待核暂不抵扣。请先核实，再决定是否补选。');
one(sel,'B'+(end+3),'正选与实得的差异见“正选对照”。必修只统计。毕业审核属于历史资料，不参与补选判断。');
one(sel,'B'+(end+4),'逐门占比见“模块明细”。可在“未标记”表填写补充模块和依据，再交给助手生成新版。');
 }else{
 const sc=d.study, shown=sc.available;
 head(sel,6,['模块','要求','已学',checking?'待出分':'下期新增','已学差额',checking?'实得还差':'下期后差','成绩已计','进度','计分情况','课程与提示']);
 stripe(sel,7,se,'K',36);
 for(const [j,x] of d.summary.entries()){
   const i=j+7, mods=d.rows.filter(a=>a.module===x.module),hold=mods.some(a=>a.hold&&(a.studied||a.selectedNext));
   const txt=x.tip||mods.filter(z=>z.studied||z.selectedNext).slice(0,2).map(z=>z.name+' '+(z.studied||z.selectedNext)).join('、')+(mods.length>2?' 等，详见模块明细':'');
   row(sel,i,[x.module,x.target,x.studied,checking?Math.max(0,x.inStudy-x.now):shown?x.newNext:'—',null,null,null,null,null,txt]);
   one(sel,'F'+i,x.noTarget?'—':x.review?'待核':x.leftStudy);
   if(x.noTarget)one(sel,'G'+i,'—');
   else if(checking)one(sel,'G'+i,d.gradeSeen?x.gap:'待查');else if(shown)one(sel,'G'+i,x.forecast??'待核');
   else one(sel,'G'+i,'—');
   if(d.gradeSeen)formula(sel,'H'+i,"'实得与待核'!D"+i);else one(sel,'H'+i,'待查');
   const label=x.state;
   one(sel,'I'+i,label);
   one(sel,'J'+i,x.noTarget?'只统计':hold?'认定待核':x.now>=x.target?'成绩已达标':x.required?'按计划完成':!d.gradeSeen?'成绩待补':x.studyGap===0?'等成绩':x.newNext>0?'含下期前瞻':'待核对');
   if(budgetLimit&&affected.has(x.module))formula(sel,'J'+i,'IF('+budgetLimit+',"额度超限","'+(hold?'认定待核':'核对分配')+'")');
   paint(sel,'D'+i,blush,accent);paint(sel,'E'+i,'#E5EEFD',wine);
   const ok=['已达标','已学够'].includes(label);
   paint(sel,'I'+i,ok?blush:label==='下期已选够'?'#E5EEFD':x.required?ice:amber,ok?accent:label==='下期已选够'?wine:x.required?grey:'#835302');
   if(hold)paint(sel,'J'+i,amber,'#835302');
   range(sel,'B'+i).format.rowHeight=Math.max(35,lineHeight(txt,300,35),lineHeight(x.module,175,35));
 }
 row(sel,ux,['未标记','—',unknown.reduce((a,b)=>a+b.studied,0),shown?unknown.reduce((a,b)=>a+b.newNext,0):'—','—','—','—',unknown.length?'待核实':'暂无','不抵扣模块','详情见「未标记」']);
 paint(sel,'B'+ux+':K'+ux,unknown.length?amber:ice,wine);
 row(sel,end,['合计（含未标记）','—',null,null,'—','—','—','同码去重','—','同码仅统计一次。']);
 formula(sel,'D'+end,'SUM(D7:D'+ux+')'); if(shown||checking)formula(sel,'E'+end,'SUM(E7:E'+ux+')');else one(sel,'E'+end,'—');
 paint(sel,'B'+end+':K'+end,wine,'#FFFFFF');num(sel,'C7:H'+end);range(sel,'C7:J'+end).format.horizontalAlignment='center';
 let note=(n,msg,fg=grey,bg=ice)=>{const r='B'+n+':K'+n;range(sel,r).merge();paint(sel,r,bg,fg,false);one(sel,'B'+n,msg);range(sel,r).format.wrapText=true;range(sel,r).format.rowHeight=28};
 note(end+1,'已学含学完和本期修读，实得看成绩。每个代码只统计一次。具体贡献见「模块明细」。');
 note(end+2,d.study.shared?'外校网课　'+d.study.shared.note:d.coverage+'。实得看有效成绩，未标记不抵扣。');
 if(d.study.change)note(end+6,d.study.change.note);
 if(d.referenceNotice)note(end+7,d.referenceNotice);
 if(d.creditNotice)note(end+9,d.creditNotice);
 if(d.study.shared?.breakdown)note(end+8,d.study.shared.breakdown+'　'+d.study.shared.basis);
 const repeat=d.rows.filter(v=>v.selectedNext&&!v.newNext).map(v=>v.name);
 note(end+3,repeat.length?'下学期重复选课，不新增学分的有 '+repeat.slice(0,6).join('、'):'历次正选含退选处理记录，详见「修读记录」。');
 if(d.rejected.length||!sc.seen||(!shown&&!checking&&sc.next)||!d.gradeSeen)note(end+4,[d.rejected.length?'部分行资料待补':'',!sc.seen?'本学期正选待补':'',!shown&&!checking&&sc.next?'下学期正选待补':'',!d.gradeSeen?'实得待查':''].filter(Boolean).join('。')+'。仅按已有记录汇总。',red,amber);
}
if(budgetLimit){
 one(sel,'B'+(end+5),'外校网课参考上限');
 formula(sel,'D'+(end+5),"'实得与待核'!C"+(foot+1));
 one(sel,'E'+(end+5),'已分配');
 formula(sel,'F'+(end+5),"'实得与待核'!E"+(foot+1));
 formula(sel,'G'+(end+5),'IF('+budgetLimit+',"额度超限，相关模块请勿据此判断。核实后改回。","认定待核的学分尚未占用此额度。")');
 paint(sel,'B'+(end+5)+':K'+(end+5),ice,ink,false);
 mark(sel,'G'+(end+5),'F'+(end+5)+'>D'+(end+5),rose,red);
 range(sel,'D'+(end+5)+':F'+(end+5)).format.horizontalAlignment='center';
}
band(s,se+2,'K','历史参考  '+(d.asof||'未提供'));
if(d.official.length){
 head(s,off-1,['审核项目','应修','实修','记录','用途']);
 one(s,'G'+(off-1),'仅供参考，不参与当前学分和选课差额计算');paint(s,'G'+(off-1)+':K'+(off-1),wine,'#FFFFFF');
 for(const [j,[name,t,v,z]] of d.official.entries()){
  const i=off+j;row(s,i,[name,t,v,'历史','参考']);
  one(s,'G'+i,z);if(j%2)range(s,'B'+i+':K'+i).format.fill=ice
 }
 num(s,'C'+off+':D'+(off+d.official.length-1));
}else one(s,'B'+off,'未提供学校毕业审核，分项仅按现有材料估算。');

one(s,'B'+foot,'实得学分合计');formula(s,'C'+foot,"SUM('逐课构成'!E7:E"+ce+")");
one(s,'D'+foot,'已定位');formula(s,'E'+foot,'SUM(D7:D'+se+')');one(s,'F'+foot,'未分配');formula(s,'G'+foot,'C'+foot+'-E'+foot);
one(s,'H'+foot,'实得来自成绩单，未分配为尚未定位至模块的实得学分。');paint(s,'B'+foot+':K'+foot,blush,accent);num(s,'C'+foot);num(s,'E'+foot);num(s,'G'+foot);
if(d.limit!=null){
 one(s,'B'+(foot+1),'外校网课参考上限');one(s,'C'+(foot+1),d.limit);
 one(s,'D'+(foot+1),'已分配');formula(s,'E'+(foot+1),"SUMIF('逐课构成'!O7:O"+ce+",\"16*\",'逐课构成'!U7:U"+ce+")");
 formula(s,'F'+(foot+1),'IF(E'+(foot+1)+'>C'+(foot+1)+',"超限，请撤销多计并核实模块分配","待核项未计入上限，按所选学期指南复核。")');
 mark(s,'E'+(foot+1),'E'+(foot+1)+'>C'+(foot+1),rose,red);
}
one(s,'B'+(foot+3),'逐课构成可筛选模块。通过后差只扣除无需再核归属的正选课程。历史数据只作参考。');
const differences=d.rows.filter(x=>x.ledger!=='计划条目'&&(x.ledger!=='两表都有'||x.repeat>1||x.status!=='已获分'||x.credit!==x.got));
init(ledger,[155,265,128,117,119,110,94,164,222],18+differences.length,'正选与成绩如何对上','按唯一课程代码核对。两表的合计各算一次。只有成绩没有正选的项目可参与实得核算，未出分课程保留在正选。',false);
head(ledger,6,['记录来源','课程数','正选学分','实得学分','获分门数','核对说明','','','']);
stripe(ledger,7,9,'J',35);
const rr=k=>"'逐课构成'!$"+k+"$7:$"+k+"$"+ce;
range(ledger,'G6:J6').merge();
range(ledger,'C7:F10').format.horizontalAlignment='center';
const notes=['同一码同时见于正选和成绩，可能包含未通过的记录。','正选未见有效成绩记录。等待出分或补充成绩。','有效成绩独有的课程应单独核查原始正选范围。'];
for(const [j,x] of d.ledger.entries()){
 const i=7+j;one(ledger,'B'+i,x.label);formula(ledger,'C'+i,'COUNTIF('+rr('V')+',B'+i+')');
 for(const [dst,k] of [['D','T'],['E','E'],['F','W']])formula(ledger,dst+i,'SUMIF('+rr('V')+',B'+i+','+rr(k)+')');
 range(ledger,'G'+i+':J'+i).merge();one(ledger,'G'+i,notes[j]);range(ledger,'G'+i).format.wrapText=true;
}
one(ledger,'B10','分别合计');formula(ledger,'C10','SUM(C7:C8)');formula(ledger,'D10','SUM(D7:D8)');formula(ledger,'E10','SUM(E7:E9)');formula(ledger,'F10','SUM(F7:F9)');
one(ledger,'G10','课程数按正选去重，获分门数按有效成绩去重。');paint(ledger,'B10:J10',blush,accent);
num(ledger,'D7:E10');num(ledger,'C7:C10','0');num(ledger,'F7:F10','0');range(ledger,'C7:F10').format.horizontalAlignment='center';
one(ledger,'B11',!d.gradeSeen?'没有获得学分的有效记录，本页实得按零作核算起点。':!d.enrollment.codes?'缺少正选材料，本页正选总数不代表从未选课。':'下表列出只在一份表出现的课程、多次正选、学分差异及未通过课程。');
band(ledger,13,'J','需查看的课程   ·   原始行和处理结果见“修读记录”');
head(ledger,15,['所属情况','课程名称','课程代码','选课学期','成绩学期','历次正选','实得','状态','核查提示']);
const lookup=(k,i)=>"INDEX("+rr(k)+",MATCH(D"+i+","+rr('O')+",0))";
if(!differences.length)one(ledger,'B16','暂无需要对照的课程');
stripe(ledger,16,15+differences.length,'J',39);
differences.forEach((x,j)=>{
 const i=j+16;
 row(ledger,i,[x.ledger,x.name,x.id,x.history||'—',x.gradeRef?x.term:'—',null,null,x.status,x.repeat>1?'正选 '+x.repeat+' 条，同码只计一次。':x.ledger==='只见成绩'?'已纳入成绩总量。':x.ledger==='只见正选'?'请核对成绩覆盖学期。':'请核对课面与实际获分。']);
 for(const [dst,k] of [['G','T'],['H','E']])formula(ledger,dst+i,lookup(k,i));
});
if(differences.length){fit(ledger,16,differences.map(x=>[x.name,x.history]),[229,117],39);num(ledger,'G16:H'+(15+differences.length))}
const ue=frame(u,d.issues,['课程或事项','核查原因','依据和处理建议'],[315,155,616],'需要先核实的事项','归属不明请在“未标记”表反馈。模块明确但认定待核，可在“逐课构成”核对认定和可计上限。',45,'ReviewItems');
if(ue>6)paint(u,'C7:C'+ue,amber,'#795113');
const timetable=[...new Set(d.current.map(r=>r.id))].map(id=>{
 const group=d.current.filter(r=>r.id===id),join=k=>[...new Set(group.map(r=>r[k]).filter(Boolean))].join('、');
 return {...group[0],section:join('section'),teacher:join('teacher'),time:join('time')};
});
const start=timetable.length+11;
init(p,[198,118,93,109,154,365],start+d.options.length+9,d.semester+' 学期已选和备选方案','必修课由学校安排，只做统计。选修、限选方案按模块独立筛选，跨模块搭配要另查冲突。');
head(p,6,['已选课程','课程代码','学分','班号','任课教师','上课时间及地点']);
if(!d.current.length)one(p,'B7','未读到目标学期正选记录');
stripe(p,7,6+timetable.length,'G',36);
timetable.forEach((x,j)=>row(p,7+j,[x.name,x.id,x.credit,x.section,x.teacher,x.time||x.timeCheck]));
fit(p,7,timetable.map(x=>[x.name,x.time]),[198,365],36);
band(p,start-3,'G','选修与限选备选方案');
head(p,start-1,['对应模块','方案','假设缺口','组合学分','适用条件','候选课程和时间']);
stripe(p,start,start+d.options.length-1,'G',62);
d.options.forEach(([m,s,g,v,str],j)=>row(p,start+j,[m,s,g,v,'核实后再选',str]));
fit(p,start,d.options.map(x=>[x[4]]),[365],62);
if(!d.options.length)one(p,'B'+start,'暂无可排的足额组合。请查看备选班次、冲突明细和待核事项。');
d.advice.forEach((z,j)=>one(p,'B'+(start+d.options.length+2+j),z));
const ae=frame(a,d.candidates.map(x=>[x.module,x.name,x.id,x.credit,x.section,x.teacher,x.time,x.state,x.campus,String(x.src),x.why]),['模块','课程','代码','学分','班号','教师','周次、节次和地点','时间检查','校区','课表行','模块依据'],[158,226,122,70,77,120,319,147,134,109,279],'可核实的补选班次','已排除必修班次、已选代码、同名课及可识别的上课冲突。请另查余量、选课资格、考试和未列入的个人安排。',44,'Offerings');
const xc=frame(clash,d.conflicts,['对应模块','未纳入的课程','课程代码','班号','学分','班次时间','与哪门已选课重叠','课表行'],[160,215,121,79,61,300,278,95],
 '与当期正选冲突的班次','仅列校区、模块和查重已符合的候选。每个冲突班次标出与已选课最早重叠的一节。',45,'Clashes');
const fp=Math.max(xc+2,9);
band(clash,fp,'I','课表筛选过程  ·  各行按先后顺序筛除，不重复计数');
if(!Object.keys(d.screening).length)one(clash,'B'+(fp+2),'本次未运行班次筛选。请核对校区、学期、个人正选和课程要求。');
for(const [j,[k,v]] of Object.entries(d.screening).entries())row(clash,fp+2+j,[k,v]);
const he=frame(h,d.rows.map(x=>[x.displayTerm||x.term,x.name,x.id,x.credit,x.got??'—',x.ledger,x.status||'—',x.kind,x.section,x.teacher,x.ref,x.stage]),['学期','课程','课程代码','学分','实得','来源','状态','原始类别','班级','教师','位置','处理结果'],[96,260,127,78,80,89,105,313,134,120,170,145],'去重修读记录','正选、成绩和多次修读按课程代码合并，每门课仅保留一行。',36,'Attempts');
if(!d.summary.length)one(sel,'B7','毕业要求待补');
const refs=d.summary.map(x=>[x.module,x.label,x.ref,'']).concat(d.sources.map(r=>[r[0],r[1],r[2],r[3]||'']));
frame(e,refs,['资料','位置或原始项目','适用范围及说明','公开链接'],[190,264,424,392],'来源与核查路径','个人材料只列页面和字段。教务系统请本人登录后查看。',43,'Evidence');
for(const [i,z] of refs.entries())if(/^https:\/\//.test(z[3]))range(e,'E'+(7+i)).format.font={...font('#145AA1'),underline:'single'};
const partEnd=8+d.summary.length*4+d.rows.length;
init(parts,[257,128,82,86,91,93,94,131,241],partEnd,'模块小计和逐门贡献','每个模块先列小计，再列课程。占要求以模块门槛为分母，占已计以本模块当前已计学分为分母。',false);
let cursor=6;
for(const [j,x] of d.summary.entries()){
 const top=cursor,src=j+7;one(parts,'A'+top,'');
 one(parts,'B'+top,x.module);one(parts,'C'+top,'要求');one(parts,'E'+top,'已计');one(parts,'G'+top,'实得差额');
 for(const [dst,key] of [['D','C'],['F','D'],['H','G'],['I','J']])formula(parts,dst+top,"'实得与待核'!"+key+src);
 one(parts,'J'+top,x.tip);paint(parts,'B'+top+':J'+top,blush,accent);range(parts,'B'+top+':J'+top).format.rowHeight=lineHeight(x.tip,241,33);range(parts,'J'+top).format.wrapText=true;range(parts,'C'+top+':I'+top).format.horizontalAlignment='center';
 head(parts,top+1,['课程名称','课程代码','课面','实得','已计','占要求','占已计','修读状态','认定情况']);
 let xs=d.rows.filter(r=>r.module===x.module);cursor+=2;
 if(!xs.length)one(parts,'B'+cursor++,unresolved?'暂无匹配，先核实未标记课程':'未匹配到课程');
 else{
  const stop=cursor+xs.length-1;
  stripe(parts,cursor,stop,'J',33);num(parts,'D'+cursor+':F'+stop);num(parts,'G'+cursor+':H'+stop,'0.0%');
  for(const r of xs){
   let i=cursor++;one(parts,'C'+i,r.id);range(parts,'B'+i).format.rowHeight=lineHeight(r.name,257,33);
   const link=k=>"INDEX('逐课构成'!$"+k+"$7:$"+k+"$"+ce+",MATCH(C"+i+",'逐课构成'!$O$7:$O$"+ce+",0))";
   for(const [dst,key] of [['B','C'],['D','D'],['E','E'],['F','I'],['G','L'],['H','M'],['I','F'],['J','G']])formula(parts,dst+i,link(key));
  }
  mark(parts,'J'+(top+2)+':J'+stop,'J'+(top+2)+'="待核"',amber,red);
 }
 range(parts,'B'+cursor++).format.rowHeight=8;
}
w.recalculate();
const compare=(t,cell,val)=>{
 const actual=range(t,cell).values[0][0];
 if(typeof val==='number'&&typeof actual==='number'&&Math.abs(actual-val)<1e-6)return;
 assert.equal(actual,val,t.name+cell+' unexpected value '+actual+' expected '+val);
};
function check(book){
 const sum=book.worksheets.getItem(s.name),det=book.worksheets.getItem(c.name);
 d.summary.forEach((x,j)=>[x.now,x.future,x.possible,x.gap,x.after].forEach((v,l)=>compare(sum,col(3+l)+(j+7),v??'—')));
 const cross=book.worksheets.getItem(ledger.name);
 const ss=book.worksheets.getItem('选课总览');
 d.ledger.forEach((x,j)=>['codes','enrolled','earned','passed'].forEach((k,l)=>compare(cross,col(l+2)+(j+7),x[k])));
 for(const [addr,val] of [['C10',d.enrollment.codes],['D10',d.enrollment.credits],['E10',d.total],['F10',d.valid]])compare(cross,addr,val);
 if(d.limit!=null)compare(sum,'E'+(foot+1),d.externalUsed);
 if(paired){
 compare(ss,'D'+end,d.study.totals.studied.credits);
 if(d.study.available)compare(ss,'E'+end,d.study.totals.newNext.credits);
 d.summary.forEach((x,j)=>{if(!x.review)compare(ss,'F'+(j+7),x.leftStudy??'—');if(d.study.available&&x.forecast!=null)compare(ss,'G'+(j+7),x.forecast)});
 }else{
 compare(ss,'E'+(end+1),d.enrollment.credits-d.unmarked.enrolled);compare(ss,'D'+(end+1),d.enrollment.codes-d.unmarked.codes);compare(ss,'E'+ux,d.unmarked.enrolled);compare(ss,'E'+end,d.enrollment.credits);compare(ss,'D'+end,d.enrollment.codes);
 d.summary.forEach((x,j)=>{
  compare(ss,'E'+(j+7),x.enrolled);
  if(!x.required&&d.enrollment.codes&&!x.possible)compare(ss,'I'+(j+7),x.planGap);
 });
 }
 d.rows.forEach((x,j)=>compare(det,'U'+(j+7),x.usable));
 d.rows.forEach((x,j)=>compare(det,'I'+(j+7),x.count));compare(sum,'C'+foot,d.total);
}
check(w);
const errors=await w.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:8}});
console.log(errors.ndjson.slice(0,280));
await fs.mkdir(path.dirname(target),{recursive:true});
await (await SpreadsheetFile.exportXlsx(w)).save(target);
if(preview){
 await fs.mkdir(preview,{recursive:true});
 for(const [i,n] of names.entries()){
  const img=await w.render({sheetName:n,range:['A1:K'+(end+5),'A1:K'+Math.min(40,rejectStart+2+d.rejected.length),'A1:J'+Math.min(32,Math.max(17,15+differences.length)),'A1:K'+(foot+3),'A1:J22','A1:W14','A1:D15','A1:G22','A1:L12','A1:I'+Math.min(38,fp+3+Object.keys(d.screening).length),'A1:M12','A1:E15'][i],scale:.82,format:'png'});
  await fs.writeFile(path.join(preview,'tab'+i+'.png'),new Uint8Array(await img.arrayBuffer()));
 }
 const info=await w.inspect({kind:'table',range:'实得与待核!B6:K'+se,include:'values,formulas',tableMaxRows:25,tableMaxCols:10});
 await fs.writeFile(path.join(preview,'inspect.ndjson'),info.ndjson)
}
const back=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
for(let i=0;i<names.length;i++){let t=back.worksheets.getItemAt(i);assert.equal(t.name,names[i]);compare(t,'B3',names[i])}
check(back);
const test=back.worksheets.getItem(c.name),front=back.worksheets.getItem(s.name);
const idx=d.rows.findIndex(x=>x.count>0);
if(idx>=0){
 const rec=d.rows[idx],i=idx+7,j=d.summary.findIndex(x=>x.module===rec.module),x=d.summary[j];
 if(j>=0){
  const before=x.now;for(const [g,limit,expect] of [['排除',rec.allow,0],['计入',null,0],['计入',0,0],['计入',rec.credit+1,0],['计入',rec.allow,rec.count]]){
   one(test,'G'+i,g);one(test,'H'+i,limit);back.recalculate();compare(test,'I'+i,expect);compare(front,'D'+(j+7),before-rec.count+expect);
  }
  console.log('verified',test.name,i,front.name,j+7,before);
 }
}
console.log('OK',names.length,d.rows.length,target);

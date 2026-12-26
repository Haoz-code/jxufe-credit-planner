// Pure transform for a visible KINGOSOFT accessibility report. No I/O, authentication or browser calls.
// In the CUA JS session define this function without "export", then pass the freshly read report section.
export function visibleTable(snapshot,mode,defaultTerm='',expected={}){
 const cols={grades:['学期','课程/环节','学分','获得学分'],plan:['课程','学分','课程类别'],practice:['课程','学分','课程类别'],requirements:['项目','学分'],selection:['学期','课程','学分','课程类别','任课教师','上课班级','状态','上课时间']};
 if(!cols[mode])throw Error('未知报表');
 let term=defaultTerm,records=[],cells=[],saved='',bad=0,requiredSum=null;
 const flush=()=>{
   if(!cells.length)return;
   let j=cells.findIndex(x=>/^[\[【][A-Za-z0-9_-]+[\]】]/.test(x));
   const number=s=>/^\d+(\.\d+)?$/.test(s??'');
   const totalRow=cells.slice(0,2).some(x=>/^(合计|总计|小计|汇总)$/.test(x.replace(/\s/g,'')));
   const numbered=/^\d+$/.test(cells[0]);
   if(mode==='requirements'){
     if(totalRow&&cells.some(x=>/^(合计|总计)$/.test(x.replace(/\s/g,'')))){
       const raw=cells[cells.length-1];
       if(number(raw))requiredSum=Number(raw);
     }else if(!totalRow&&numbered){
       if(cells[1]?.trim()&&number(cells[2]))records.push(cells.slice(1,3));
       else bad++;
     }
   }else if(j>=0){
     let a=cells.slice(j),r=[];
     if(!number(a[1])||!a[0].split(/[\]】]/).slice(1).join('').trim())bad++;
     else if(mode==='grades'){
        if(j===1&&numbered&&cells.length>=8&&number(cells[7])&&Number(cells[7])<=Number(a[1]))r=[term,a[0],a[1],cells[7]];
        else bad++;
     }else if(mode==='plan'||mode==='practice'){
        const stated=a[2]||'';
        if(mode==='practice'){
            const verified=expected.practiceRequired===true||(/必修/.test(stated)&&!/非必修/.test(stated));
            r=[a[0],a[1],verified?'实践环节/必修课':stated||'实践环节待核'];
        }else if(/课|实践|必修|选修|限选/.test(stated))r=[a[0],a[1],stated];
        else bad++;
     }else if(mode==='selection'){
        const status=a.slice(5).find(t=>/^(选中|已选|已选中|正选|已正选|已退选|退选|取消|已取消|被取消|未选中|候补|预选|选课成功|未中签)$/.test(t));
        if(status)r=[term,...a.slice(0,5),status,a.find(v=>/周.*[\[【［]/.test(v))||''];
        else bad++;
     }
     if(r.length)records.push(r);
   }else if(!totalRow){
     if(mode==='grades'&&cells.includes('获得学分')&&cells.indexOf('获得学分')!==7)bad++;
     else if(numbered||cells.some(x=>/^[\[【]/.test(x)))bad++;
   }
   cells=[]
 };
 for(let l of snapshot.split('\n')){
   l=l.trim();
   const t=l.match(/学年学期[：:]\s*(20\d\d[-~—]20\d\d学年(?:第[一二]学期|第二阶段|短学期))/);
   if(t){flush();term=t[1];continue}
   if(/data item \(行\)/.test(l)){flush();saved=l;continue}
   let m=l.match(/^\d+\s+data item \(项\)(?: \(selectable\))?(?: (.*))?$/);
   if(m&&saved)cells.push((m[1]||'').replace(/(?:^| )(?:Description:|ID:).*$/,'').trim());
 }
 flush();
 if(!records.length||bad)throw Error('无法完整解析 '+mode+'。有效 '+records.length+'，异常 '+bad+'。核对报表边界、列序、折叠项和分页。');
 const sum=i=>records.reduce((n,r)=>n+Number(r[i]),0);
 if(expected.rows!=null&&records.length!==expected.rows)throw Error('条数与当前报表不一致，请核对分页与重叠行');
 const target=expected.credits??requiredSum;
 if(target!=null&&Math.abs(sum(mode==='grades'?3:mode==='selection'?2:1)-target)>1e-6)throw Error('学分合计与报表不一致，请核对范围或遗漏行');
 return {title:mode,rows:[cols[mode],...records]};
}

// The full editable evidence workbook remains available when explicitly requested.
import {lstat} from 'node:fs/promises';
const full=process.argv.includes('--full');
process.argv=process.argv.filter(s=>s!=='--full');
const target=process.argv[3];
if(target){
  const present=await lstat(target).catch(err=>{if(err.code!=='ENOENT')throw err});
  if(present)throw Error('报告已存在，请换用新的文件名或空目录。');
}
await import(full?'./full.mjs':'./simple.mjs');

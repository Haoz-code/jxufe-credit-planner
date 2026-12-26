// Resolve the same package from the host runtime only when the direct import is absent.
// Never discover dependencies from the report directory or from student input.
import {realpath} from 'node:fs/promises';
import {createRequire} from 'node:module';
import os from 'node:os';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

export async function fromRuntime(error) {
  const name='@oai/artifact-tool';
  if (error.code!=='ERR_MODULE_NOT_FOUND' || !error.message.includes("package '"+name+"'")) throw error;
  const explicit=process.env.JXUFE_NODE_MODULES;
  const bin=path.dirname(process.execPath);
  const candidates=explicit ? [explicit] : [path.join(bin,'node_modules')];
  if (!explicit && path.basename(bin)==='bin') {
    candidates.push(path.join(bin,'..','node_modules'));
  }
  if (!explicit && process.env.CODEX_APP_RUNTIME_CLI_PATH) {
    candidates.push(path.join(os.homedir(),'.cache','codex-runtimes','codex-primary-runtime','dependencies','node','node_modules'));
  }
  for (const dir of candidates) {
    if (!path.isAbsolute(dir) || path.basename(dir)!=='node_modules') continue;
    let entry;
    try {
      const root=await realpath(path.join(dir,name));
      const resolve=createRequire(path.join(path.dirname(dir),'jxufe-runtime.cjs')).resolve;
      entry=await realpath(resolve(name));
      const rel=path.relative(root,entry);
      if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) continue;
    } catch (e) {
      if (['ENOENT','ENOTDIR','EACCES','MODULE_NOT_FOUND'].includes(e.code)) continue;
      throw e;
    }
    return import(pathToFileURL(entry).href);
  }
  throw error;
}

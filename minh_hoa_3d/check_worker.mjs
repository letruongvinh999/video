// Node smoke test with the exact old Worker and same HTML sources.
// Usage: node minh_hoa_3d/check_worker.mjs BASE_WEB_DIR CANDIDATE_WEB_DIR
import {readFileSync,existsSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const [base,candidate]=process.argv.slice(2);
if(!base||!candidate)throw Error('Pass baseline and candidate web/src directories');
async function load(dir){
  const file=readFileSync(join(dir,'worker.js'),'utf8');
  const converted=file.replace(/^import (\w+) from '\.\/([^']+\.html)';[^\n]*$/gm,(_,name,html)=>{
    const p=join(dir,html),fallback=join(base,html);
    const content=existsSync(p)?readFileSync(p,'utf8'):existsSync(fallback)?readFileSync(fallback,'utf8'):'<!doctype html><html><style></style><body>'+html+'</body></html>';
    return 'const '+name+'='+JSON.stringify(content)+';';
  });
  return (await import('data:text/javascript;base64,'+Buffer.from(converted).toString('base64'))).default;
}
const a=await load(base),b=await load(candidate);
const req=path=>new Request('https://test.invalid'+path);
const paths=['/','/index.html','/phim-hay','/anime','/kich-tinh','/ke-chuyen','/ke-chuyen/mot-nguoi','/doc-truyen','/phim-hay/','/anime/','/kich-tinh/','/ke-chuyen/','/ke-chuyen/mot-nguoi/','/doc-truyen/','/manifest.webmanifest'];
for(const p of paths){
 const old=await a.fetch(req(p),{}),now=await b.fetch(req(p),{});
 assert.equal(now.status,old.status,p);assert.deepEqual([...now.headers],[...old.headers],p);assert.equal(await now.text(),await old.text(),p);
}
const hidden=await b.fetch(req('/minh-hoa-3d'),{});assert.equal(hidden.status,404);
const shown=await b.fetch(req('/minh-hoa-3d'),{MH3D_ENABLED:'1'});assert.equal(shown.status,200);assert.match(await shown.text(),/Tải job JSON/);
for(const p of paths.slice(0,-1)){
 const r=await b.fetch(req(p),{MH3D_ENABLED:'1'});const h=await r.text();assert.match(h,/href="\/minh-hoa-3d"/);assert.match(h,/href="\/doc-truyen"/);assert.match(h,/repeat\(7,1fr\)/);
}
const post=await b.fetch(new Request('https://test.invalid/minh-hoa-3d',{method:'POST'}),{MH3D_ENABLED:'1'});assert.equal(post.status,404);
console.log(`PASS exact old route responses (${paths.length}); feature flag on/off; menu visibility; no POST`);

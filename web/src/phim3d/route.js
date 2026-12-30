// Isolated Phim 3D module. No bindings, backend writes or legacy workflow calls.
import page from './index.html';
import expressionPage from './expression-v1/index.html';
import expressionContracts from './expression-v1/contracts.js.html';
import expressionStudio from './expression-v1/studio.js.html';
import expressionCast from './expression-v1/voice-cast.js.html';
import expressionReview from './expression-v1/review.js.html';
import expressionEngine from './expression-v1/motion-engine.js.html';
import expressionPerformance from './expression-v1/performance.js.html';
import contracts from './contracts.js.html';
import studio from './studio.js.html';
import voiceCast from './voice-cast.js.html';
import review from './review.js.html';
import oldContracts from './legacy-v3/contracts.js.html';
import oldStudio from './legacy-v3/studio.js.html';
import oldVoiceCast from './legacy-v3/voice-cast.js.html';
import qa from './asset/qa.html';
import motionEngine from './motion-engine.js.html';
import motionCatalog from './motions/catalog.html';
import cmuIndex from './motions/cmu-index.html';
import {motionAssets} from './motions/asset-map.js';
import three0 from './asset/three0.html';
import three1 from './asset/three1.html';
import three2 from './asset/three2.html';
import phone0 from './asset/phone0.html';
import phone1 from './asset/phone1.html';
import phone2 from './asset/phone2.html';
import phone3 from './asset/phone3.html';
import phone4 from './asset/phone4.html';
import phone5 from './asset/phone5.html';
import idle0 from './asset/idle0.html';
import idle1 from './asset/idle1.html';
import neutral0 from './asset/neutral0.html';
import chef0 from './asset/chef0.html';
const versions={
 'v66':{
  'three.js': [three0+three1+three2, 'application/javascript; charset=utf-8'],
  'phone.js': [phone0+phone1+phone2+phone3+phone4+phone5, 'application/javascript; charset=utf-8'],
  'idle.js': [idle0+idle1, 'application/javascript; charset=utf-8'],
  'neutral.js': [neutral0, 'application/javascript; charset=utf-8'],
  'chef.js': [chef0, 'application/javascript; charset=utf-8'],
 },
 'v1':{}
};
const headers={'cache-control':'no-store','x-content-type-options':'nosniff'};
export function handleRay3D(req,nav){
 const p=new URL(req.url).pathname;
 if(p!=='/phim-3d'&&!p.startsWith('/phim-3d/'))return null;
 if(req.method!=='GET'&&req.method!=='HEAD')return new Response('Method not allowed',{status:405});
 const head=req.method==='HEAD';
 if(p==='/phim-3d'||p==='/phim-3d/'||p==='/phim-3d/bieu-cam-thu'){
  // Only the shared visual shell and navigation, not its legacy project APIs.
  const shared=nav.slice(0,nav.indexOf('<script>')).replace('href="/phim-3d"','href="/phim-3d" aria-current="page"');
  return new Response(head?null:(p==='/phim-3d/bieu-cam-thu'?expressionPage:page).replace('</body>',()=>shared+'</body>'),{headers:{...headers,'content-type':'text/html; charset=utf-8'}});
 }
 const path=p.slice('/phim-3d/assets/'.length);
 if(!p.startsWith('/phim-3d/assets/'))return new Response('Not found',{status:404});
 const raw={'v5/contracts.js':expressionContracts,'v5/studio.js':expressionStudio,'v5/voice-cast.js':expressionCast,'v5/review.js':expressionReview,'v5/motion-engine.js':expressionEngine,'v5/performance.js':expressionPerformance,'v1/contracts.js':oldContracts,'v1/studio.js':oldStudio,'v3/voice-cast.js':oldVoiceCast,'v4/contracts.js':contracts,'v4/studio.js':studio,'v4/voice-cast.js':voiceCast,'v4/review.js':review,'v66/qa.json':qa,'v2/motion-engine.js':motionEngine,'v2/catalog.json':motionCatalog,'v2/cmu-index.json':cmuIndex};
 if(Object.hasOwn(raw,path))return new Response(head?null:raw[path],{headers:{...headers,'content-type':path.endsWith('.json')?'application/json; charset=utf-8':'application/javascript; charset=utf-8'}});
 if(path.startsWith('v2/motion/')&&path.endsWith('.bin')){
  const id=path.slice('v2/motion/'.length,-4);
  if(!Object.hasOwn(motionAssets,id))return new Response('Not found',{status:404});
  const bytes=Uint8Array.from(atob(motionAssets[id]),c=>c.charCodeAt(0));
  return new Response(head?null:new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip')),{headers:{'content-type':'application/octet-stream','cache-control':'public, max-age=31536000, immutable','x-content-type-options':'nosniff'}});
 }
 const [version,file,...rest]=path.split('/');
 const a=!rest.length&&Object.hasOwn(versions,version)&&Object.hasOwn(versions[version],file)?versions[version][file]:null;
 if(!a)return new Response('Not found',{status:404});
 const bytes=Uint8Array.from(atob(a[0]),c=>c.charCodeAt(0));
 const body=head?null:new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
 return new Response(body,{headers:{'content-type':a[1],'cache-control':'public, max-age=31536000, immutable','x-content-type-options':'nosniff'}});
}

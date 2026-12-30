import {validateVoicePolicy} from './voice-policy.js';
const WORKFLOW='phim3d-voice.yml';
const reply=(x,status=200)=>new Response(JSON.stringify(x),{status,headers:{'content-type':'application/json; charset=utf-8','cache-control':'no-store'}});
const err=(error,status=400)=>reply({error},status);
export async function handleRayVoice(req,env,gh){
 const p=new URL(req.url).pathname;
 if((p==='/api/phim3d/voice-jobs'||p==='/api/phim3d/voice-jobs/v4')&&req.method==='POST'){
  const origin=req.headers.get('origin');if(origin&&origin!==new URL(req.url).origin)return err('Nguồn yêu cầu không hợp lệ.',403);
  const raw=await req.text();if(raw.length>50000)return err('Tệp thoại quá lớn.');
  let data;try{data=JSON.parse(raw)}catch{return err('JSON không hợp lệ.')}
  const lines=data?.lines;
  if(!Array.isArray(lines)||lines.length<1||lines.length>20||new Set(lines.map(x=>x?.id)).size!==lines.length)return err('Tối đa 20 cảnh khác nhau mỗi lượt.');
  if(!lines.every(x=>x&&typeof x.id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x.id)&&typeof x.text==='string'&&x.text.trim().length>0&&x.text.length<=1000&&typeof x.voice==='string'&&x.voice.length>0&&x.voice.length<=180))return err('Lời thoại hoặc giọng không hợp lệ.');
  if(p.endsWith('/v4')){const error=validateVoicePolicy(data);if(error)return err(error);}
  const job=crypto.randomUUID(),res=await gh(env,'/actions/workflows/'+WORKFLOW+'/dispatches',{method:'POST',body:JSON.stringify({ref:'main',inputs:{job_id:job,job:JSON.stringify({lines:lines.map(({id,text,voice})=>({id,text,voice}))})}})});
  if(!res.ok)return err('Máy tạo giọng chưa nhận lệnh ('+res.status+').',502);
  return reply({job},202);
 }
 const m=p.match(/^\/api\/phim3d\/voice-jobs\/([0-9a-f-]{36})(\/audio)?$/);
 if(!m||req.method!=='GET')return err('Không tìm thấy.',404);
 const r=await gh(env,'/actions/workflows/'+WORKFLOW+'/runs?event=workflow_dispatch&per_page=100');
 if(!r.ok)return err('Không đọc được tiến trình.',502);
 const run=(await r.json()).workflow_runs?.find(x=>x.display_title==='ray3d voice '+m[1]);
 if(!run)return reply({state:'queued'});
 if(run.status!=='completed')return reply({state:run.status});
 if(run.conclusion!=='success')return reply({state:'failed',message:'Máy tạo giọng: '+run.conclusion});
 const ar=await gh(env,'/actions/runs/'+run.id+'/artifacts');
 if(!ar.ok)return err('Không đọc được audio.',502);
 const asset=(await ar.json()).artifacts?.find(x=>x.name==='ray3d-voice-'+m[1]&&!x.expired);
 if(!asset)return reply({state:'failed',message:'Không tìm thấy audio hoặc đã hết hạn.'});
 if(!m[2])return reply({state:'ready'});
 const z=await gh(env,'/actions/artifacts/'+asset.id+'/zip',{redirect:'manual'});
 const loc=z.headers.get('location');const src=loc?await fetch(loc):z;
 if(!src.ok)return err('Không tải được audio.',502);
 return new Response(src.body,{headers:{'content-type':'application/zip','cache-control':'no-store'}});
}

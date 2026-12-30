// Runner-only loopback transport. Use the exact Ray production page, casting policy,
// renderer and real VieNeu Python engine. No public auth changes, no mock WAV.
import http from 'node:http';
import {randomUUID} from 'node:crypto';
import {spawn} from 'node:child_process';
import {readFile,mkdir,cp} from 'node:fs/promises';
import {resolve} from 'node:path';
import {handleRay3D} from '../web/src/phim3d/route.js';
import {validateVoicePolicy} from '../web/src/phim3d/voice-policy.js';
const port=8765, jobs=new Map(), python=process.env.RAY_PYTHON||'python3';
const json=(res,body,status=200)=>{res.writeHead(status,{'content-type':'application/json'});res.end(JSON.stringify(body))};
function child(cmd,args,env=process.env){return new Promise((ok,fail)=>{const p=spawn(cmd,args,{env,stdio:'inherit'});p.on('error',fail);p.on('exit',code=>code===0?ok():fail(Error(cmd+' exit '+code)))})}
async function synth(job,lines){
 try{job.state='in_progress';await child(python,['phim3d_voice/synthesize.py'],{...process.env,RAY_SMOKE:'false',JOB:JSON.stringify({lines})});
  const manifest=JSON.parse(await readFile('ray3d_voice_out/manifest.json','utf8'));
  if(manifest.length!==lines.length||manifest.some(x=>x.error||!x.file))throw Error('VieNeu: '+JSON.stringify(manifest));
  await mkdir('pilot-output/audio',{recursive:true});await cp('ray3d_voice_out','pilot-output/audio',{recursive:true});
  await child(python,['-c','from pathlib import Path; import zipfile; d=Path("ray3d_voice_out"); z=zipfile.ZipFile("pilot-output/voice-batch.zip","w",zipfile.ZIP_DEFLATED); [z.write(p,p.name) for p in d.iterdir() if p.is_file()]; z.close()']);
  job.state='ready';console.log('REAL VIENEU READY',manifest.map(x=>[x.id,x.voice]));
 }catch(e){job.state='failed';job.message=String(e);console.error(e)}
}
http.createServer(async(req,res)=>{try{
 const u=new URL(req.url,'http://127.0.0.1:'+port),path=u.pathname;
 if(path==='/api/giong'){return json(res,{voices:[],clones:[]})}
 if(path==='/api/nghethu'){return json(res,{items:[]})}
 if(path==='/api/phim3d/voice-jobs/v4'&&req.method==='POST'){
  let raw='';for await(const b of req)raw+=b;if(raw.length>50000)return json(res,{error:'Payload too large'},400);
  const data=JSON.parse(raw),error=validateVoicePolicy(data);if(error)return json(res,{error},400);
  if(!data.lines?.length||data.lines.length>20||jobs.size)return json(res,{error:'Pilot accepts one batch'},400);
  const id=randomUUID(),job={state:'queued'};jobs.set(id,job);await mkdir('pilot-output',{recursive:true});json(res,{job:id},202);void synth(job,data.lines.map(({id,text,voice})=>({id,text,voice})));return;
 }
 const m=path.match(/^\/api\/phim3d\/voice-jobs\/([0-9a-f-]{36})(\/audio)?$/);
 if(m){const job=jobs.get(m[1]);if(!job)return json(res,{error:'Job missing'},404);if(m[2]){if(job.state!=='ready')return json(res,{error:job.state},409);res.writeHead(200,{'content-type':'application/zip'});res.end(await readFile('pilot-output/voice-batch.zip'));return}return json(res,job)}
 const response=handleRay3D(new Request(u,{method:req.method}),'<script></script>');
 if(!response){res.writeHead(404);res.end();return}
 res.writeHead(response.status,Object.fromEntries(response.headers));res.end(Buffer.from(await response.arrayBuffer()));
 }catch(e){console.error(e);json(res,{error:String(e)},500)}}).listen(port,'127.0.0.1',()=>console.log('RAY LOCAL RUNNER READY'));

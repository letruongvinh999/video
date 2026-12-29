"""Standalone story compositor. Real 3D, 2.5D parallax, 2D illustrated inserts."""
import argparse, io, json, math, os, shutil, subprocess, tempfile, zipfile
from pathlib import Path
from functools import lru_cache
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw
from scipy.io import wavfile
from minh_hoa_3d.scene import World, font, wrap
from .assets import *
from .art import W,H, layers, insert_art, INSERTS, PALETTES
from .story import SCENES,TITLE
FPS=12; OUT_FPS=24; SR=44100; RW,RH=360,640
def tint(h):
 return color(h.strip('#'))
@lru_cache(maxsize=32)
def world_base(loc,n,transparent=False):
 scale=132 if n>1 else 165
 w=World(RW,RH,[.65,3.4,9],[0,1.48,0],scale)
 if transparent:
  w.pix[:]=0;w.depth[:]=-1e8
 else:
  a,b,c,d=PALETTES[loc];floor=tint(d)
  Y=np.linspace(0,1,RH)[:,None,None]
  # Distinct scene palettes, floor fades into soft backdrop.
  w.pix[:]=floor*(.86+.14*Y)+tint(a)*(.14*(1-Y))
  draw_parts(w,set_parts(loc))
  # Soft contrasting path/rug gives a visible floor plane and grounds the cast.
  road=tint('c2b399' if loc in ('city','campus','park','bus','rain','village') else 'd0b99c')
  w._obj([0,.009,0],[2.8,.008,1.38],road,'box')
 return w,w.pix.copy(),w.depth.copy()
def actor_parts(actors,t,phase):
 p=[]
 for name,x,action,yaw in actors:
  dx=(phase-.5)*.55 if action=='walk' else 0
  p+=character(name,action,t,(x+dx,0,0),yaw)
 return p
def world_image(loc,actors,t,phase,transparent=False):
 w,pix,depth=world_base(loc,len(actors),transparent);w.pix[:]=pix;w.depth[:]=depth
 if not transparent:
  if loc in ('village','bus','city') and any(a[0]=='minh' for a in actors):
   draw_parts(w,transform(prop('suitcase'),(.75 if len(actors)==1 else .48,0,.50),0,.7))
  for name,x,action,yaw in actors:
   if action in ('sit','read','study','cry'):draw_parts(w,transform(prop('chair'),(x,0,-.24),yaw,.80))
   dx=(phase-.5)*.55 if action=='walk' else 0
   w._obj([x+dx,.017,0],[.47,.012,.30],tint('9c9384'),'sphere')
 draw_parts(w,actor_parts(actors,t,phase))
 a=np.uint8(np.clip(w.pix*255,0,255))
 if transparent:
  a=np.dstack((a,np.uint8((w.depth>-1e7)*255)))
 return Image.fromarray(a,'RGBA' if transparent else 'RGB').resize((W,H),Image.Resampling.BICUBIC).convert('RGBA')
def layered_scene(loc,actors,t,phase):
 ims=layers(loc);im=Image.new('RGBA',(W,H))
 def crop(i,dx):return i.crop((int(np.clip(50+dx,0,100)),0,int(np.clip(50+dx,0,100))+W,H))
 dx=(phase-.5)*2
 im.alpha_composite(crop(ims[0],dx*12));im.alpha_composite(crop(ims[1],dx*28))
 spr=world_image(loc,actors,t,phase,True)
 im.alpha_composite(spr,(0,38))
 im.alpha_composite(crop(ims[2],dx*47))
 if loc=='rain':
  d=ImageDraw.Draw(im,'RGBA')
  for i in range(60):
   x=(i*89+int(t*61))%(W+30);y=(i*137+int(t*220))%H
   d.line((x,y,x-8,y+23),fill=(229,243,246,140),width=2)
 return im
def flat_character(name):
 if name in BASES:size,style,skin,hair,shirt,pants=BASES[name]
 else:
  group,style,skin,hair,shirt,pants,acc=CAST[name];size=BASES[group][0]
 im=Image.new('RGBA',(320,420));D=ImageDraw.Draw(im);c=lambda x:'#'+x
 D.ellipse((58,354,262,379),fill='#c5b19d')
 D.rounded_rectangle((99,274,149,366),22,fill=c(pants));D.rounded_rectangle((171,274,221,366),22,fill=c(pants))
 D.rounded_rectangle((85,348,152,382),16,fill='#44535a');D.rounded_rectangle((168,348,235,382),16,fill='#44535a')
 D.rounded_rectangle((105,206,215,296),35,fill=c(shirt))
 for x in (80,215):D.rounded_rectangle((x,215,x+28,294),14,fill=c(skin))
 D.ellipse((55,25,265,232 if style in ('long','bob') else 195),fill=c(hair))
 D.ellipse((65,38,255,222),fill=c(skin))
 for x in (117,183):
  D.ellipse((x-20,112,x+20,156),fill='#fff9ee');D.ellipse((x-10,120,x+10,151),fill='#493a38');D.ellipse((x-6,122,x,128),fill='white')
  D.ellipse((x-19,161,x+7,173),fill='#e9a09a')
 D.arc((146,165,177,189),0,180,fill='#a05c58',width=4)
 for x,y in [(55,34),(105,22),(155,25),(205,37)]:D.ellipse((x,y,x+69,y+75),fill=c(hair))
 if style=='bun':D.ellipse((128,0,192,65),fill=c(hair))
 return im
def captions(im,shot,t,speech_len,first=False,last=False):
 d=ImageDraw.Draw(im);words=shot[4].split();chunks=[]
 # Allocate rough phrase timing proportionally to word count; no claim of word-level alignment.
 while words:
  n=min(12,len(words))
  for i in range(n-1,6,-1):
   if words[i].endswith(('.',',',':','!','?')):n=i+1;break
  chunks.append(' '.join(words[:n]));words=words[n:]
 counts=[len(x.split()) for x in chunks];pos=min(sum(counts)-.01,max(0,(t-.1)/max(.1,speech_len)*sum(counts)))
 i=int(np.searchsorted(np.cumsum(counts),pos,side='right'))
 text=chunks[min(i,len(chunks)-1)];F=font(23,False);ls=wrap(d,text,F,444)
 if len(ls)>3:raise ValueError('Caption overflow: '+text)
 # Stable safe area, readable without obscuring faces.
 d.rounded_rectangle((25,786,515,933),22,fill='#34494b')
 for j,line in enumerate(ls):d.text((270,859+(j-(len(ls)-1)/2)*31),line,font=F,fill='#fff8e9',anchor='mm')
 if first:
  d.rounded_rectangle((40,42,500,162),22,fill='#fff4dc')
  d.text((270,83),TITLE,font=font(30),fill='#4b635c',anchor='mm')
  d.text((270,125),'Một câu chuyện nhỏ về trưởng thành',font=font(17,False),fill='#7d7869',anchor='mm')
 if last:d.text((270,75),'Hành trình chỉ mới bắt đầu…',font=font(25),fill='#526d61',anchor='mm')
 return im.convert('RGB')
def frame(i,t,duration,speech_len):
 shot=SCENES[i];mode,loc,actors,key,_=shot;phase=min(1,t/max(.1,duration))
 if mode=='3d':im=world_image(loc,actors,t,phase)
 elif mode=='2.5d':im=layered_scene(loc,actors,t,phase)
 else:
  im=insert_art(key,phase)
  if key=='call':
   icon=flat_character('mother').resize((80,105),Image.Resampling.LANCZOS);im.alpha_composite(icon,(230,236))
 return captions(im,shot,t,speech_len,i==0 and t<4,i==len(SCENES)-1 and phase>.62)
def pack_assets(out):
 root=out/'assets';root.mkdir(parents=True,exist_ok=True)
 for name in list(BASES)+list(CAST):
  export_glb(character(name),root/'3d'/'characters'/f'{name}.glb')
  p=root/'2d'/'characters'/f'{name}.png';p.parent.mkdir(parents=True,exist_ok=True);flat_character(name).save(p)
 for name in PROPS:
  export_glb(prop(name),root/'3d'/'props'/f'{name}.glb')
  parts=prop(name);lo=np.min([c-s for _,_,c,s,_,_ in parts],axis=0);hi=np.max([c+s for _,_,c,s,_,_ in parts],axis=0);center=(lo+hi)/2;extent=max(hi-lo);w=World(320,320,center+[3,2,8],center, min(680,340/max(.2,extent)));w.pix[:]=0;w.depth[:]=-1e8
  draw_parts(w,parts)
  a=np.dstack((np.uint8(np.clip(w.pix*255,0,255)),np.uint8((w.depth>-1e7)*255)))
  sprite=Image.fromarray(a,'RGBA');sprite=sprite.crop(sprite.getbbox())
  p=root/'2.5d'/'props'/f'{name}.png';p.parent.mkdir(parents=True,exist_ok=True);sprite.save(p)
  # Flat palette version for 2D collages.
  rgb=sprite.convert('RGB').quantize(colors=8).convert('RGBA');rgb.putalpha(sprite.getchannel('A'))
  p=root/'2d'/'props'/f'{name}.png';p.parent.mkdir(parents=True,exist_ok=True);rgb.save(p)
 for loc in LOCATIONS:
  export_glb(set_parts(loc),root/'3d'/'backgrounds'/f'{loc}.glb')
  p=root/'2.5d'/loc;p.mkdir(parents=True,exist_ok=True)
  for n,im in zip(('far','middle','foreground'),layers(loc)):im.save(p/f'{n}.png')
  im=Image.new('RGBA',(640,960))
  for layer in layers(loc):im.alpha_composite(layer)
  p=root/'2d'/'backgrounds'/f'{loc}.png';p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
 for key in INSERTS:
  p=root/'2d'/'inserts'/f'{key}.png';p.parent.mkdir(parents=True,exist_ok=True);insert_art(key).save(p)
 # Render reusable transparent 2.5D character sprites at several viewpoints.
 for name in list(BASES)+list(CAST):
  for yaw,label in [(0,'front'),(.55,'threequarter'),(1.3,'side')]:
   p=root/'2.5d'/'characters'/name/f'{label}.png';p.parent.mkdir(parents=True,exist_ok=True)
   im=world_image('room',[(name,0,'idle',yaw)],0,0,True);im.crop(im.getbbox()).save(p)
 (root/'manifest.json').write_text(json.dumps({'title':TITLE,'base_groups':BASES,'cast':CAST,'props':PROPS,'locations':LOCATIONS,'scenes':SCENES,'license':'Original generated procedural assets; reusable, no external art.','rig':'Named static GLB nodes; procedural pose functions, not a skinned rig.'},ensure_ascii=False,indent=2))
 (root/'README.txt').write_text('3D: GLB glTF 2.0, modular named static geometry. Repose with assets.py, not a skeletal rig.\n2.5D: three transparent depth layers and character sprites.\n2D: original flat drawings, backgrounds, inserts.\n',encoding='utf8')
 with zipfile.ZipFile(out/'chibi_assets.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in root.rglob('*'):
   if p.is_file():z.write(p,p.relative_to(root))
  for p in Path(__file__).parent.glob('*.py'):z.write(p,'source/chibi_story/'+p.name)
  z.write('minh_hoa_3d/scene.py','source/minh_hoa_3d/scene.py')
 print('Asset bundle:',len(list(root.rglob('*.glb'))),'GLBs,',len(list(root.rglob('*.png'))),'PNGs',flush=True)
def ffmpeg(args):subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y']+args,check=True)
def encode(out,indices,durations,speech_lengths,audio=None):
 p=out/'silent.mp4'
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate',str(FPS),'-vcodec','mjpeg','-i','-','-vf','fps=24,format=yuv420p','-c:v','libx264','-preset','fast','-crf','20','-threads','3','-movflags','+faststart',str(p)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 try:
  for ix,frames,sp in zip(indices,durations,speech_lengths):
   print(f'Render scene {ix+1}/{len(SCENES)} {SCENES[ix][0]} {frames/FPS:.2f}s',flush=True)
   for j in range(frames):
    im=frame(ix,j/FPS,frames/FPS,sp);buf=io.BytesIO();im.save(buf,format='JPEG',quality=90);proc.stdin.write(buf.getvalue())
  proc.stdin.close()
  if proc.wait():raise RuntimeError('ffmpeg encode failed')
 except BaseException:
  proc.kill();proc.wait();raise
 target=out/('story.mp4' if audio else 'preview.mp4')
 if audio:ffmpeg(['-i',str(p),'-i',str(audio),'-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(target)]);p.unlink()
 else:p.rename(target)
 return target
def full(out):
 if os.environ.get('FAKE_TTS'):raise ValueError('Real speech required')
 from ke_chuyen.dung_phim import doc_giong
 work=out/'speech';work.mkdir(exist_ok=True)
 tracks,reviews=doc_giong([{'loi':s[4],'giong':'Thiện Minh'} for s in SCENES],str(work))
 if len(tracks)!=len(SCENES) or any(not len(x) or np.max(np.abs(x))<.003 for x in tracks):raise RuntimeError('Missing real narration')
 lengths=[len(x)/SR for x in tracks]
 # Fit whole utterances into five minutes; preserve natural speed and do not truncate.
 durations=[math.ceil((s+.38)*FPS) for s in lengths]
 target=300*FPS;remaining=target-sum(durations)
 if remaining>0:
  for i in range(remaining):durations[i%len(durations)]+=1
 # If voice is naturally longer, keep it whole and report the result.
 tracks2=[];samples=0
 for n,x in zip(durations,tracks):
  samples+=n;end=round(samples*SR/FPS);prior=sum(len(z) for z in tracks2);length=end-prior
  y=np.zeros(length,np.float32);start=min(round(.13*SR),length-len(x));y[start:start+len(x)]=x;tracks2.append(y)
 audio=out/'narration.wav';wavfile.write(audio,SR,np.int16(np.clip(np.concatenate(tracks2),-1,1)*32767))
 report={'title':TITLE,'scene_count':len(SCENES),'modes':dict(Counter(s[0] for s in SCENES)),'duration_seconds':sum(durations)/FPS,'target_seconds':300,'source_animation_fps':FPS,'output_fps':OUT_FPS,'voice':'Thiện Minh / existing repo VieNeu','actual_voice_seconds':sum(lengths),'speech_review':reviews,'needs_listening_review':[i+1 for i,p in enumerate(reviews) if p['diem']<.8 or p['chua_kiem'] or p['mat_tieng']],'timeline':[{'scene':i+1,'mode':s[0],'setting':s[1],'start':sum(durations[:i])/FPS,'duration':durations[i]/FPS,'speech_seconds':lengths[i],'narration':s[4]} for i,s in enumerate(SCENES)]}
 (out/'story_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 target=encode(out,range(len(SCENES)),durations,lengths,audio);shutil.rmtree(work);audio.unlink()
 return target,report
def verify(path,expect_audio=False):
 p=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]));v=next(s for s in p['streams'] if s['codec_type']=='video')
 assert (v['width'],v['height'])==(W,H) and v['avg_frame_rate']=='24/1'
 if expect_audio:assert any(s['codec_type']=='audio' for s in p['streams'])
 ffmpeg(['-v','error','-i',str(path),'-f','null','-'])
 print('Decoded MP4:',path,p['format']['duration'],flush=True)
 return p
def main():
 a=argparse.ArgumentParser();a.add_argument('--out',default='output_chibi');a.add_argument('--preview',action='store_true');a.add_argument('--assets-only',action='store_true');args=a.parse_args()
 out=Path(args.out);out.mkdir(parents=True,exist_ok=True);pack_assets(out)
 # Contact sheet for every shot; checks caption layout and visual mode before encoding.
 sheet=Image.new('RGB',(6*180,4*320))
 for i in range(len(SCENES)):
  im=frame(i,2.0,12,10);im.resize((180,320)).save(out/f'_scene{i+1:02d}.jpg');sheet.paste(im.resize((180,320)),((i%6)*180,(i//6)*320))
 sheet.save(out/'contact_sheet.jpg',quality=93)
 for p in out.glob('_scene*.jpg'):p.unlink()
 if args.assets_only:return
 if args.preview:target=encode(out,[0,2,7,11,12,16,21],[36]*7,[3]*7);verify(target)
 else:
  target,report=full(out);p=verify(target,True)
  report['ffprobe_duration']=float(p['format']['duration']);assert abs(report['ffprobe_duration']-report['duration_seconds'])<.15
  (out/'story_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

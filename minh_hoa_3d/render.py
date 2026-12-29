"""Render original procedural scenes to MP4 with deterministic frame timestamps."""
import argparse, copy, io, json, math, os, subprocess, tempfile
from pathlib import Path
from scene import frame
ROOT=Path(__file__).resolve().parent
KINDS={'intro','ramp','pendulum'}

def validate(j):
    if not isinstance(j,dict) or not {'title','width','height','fps','shots'}<=set(j) or set(j)-{'title','width','height','fps','shots','voice'}: raise ValueError('Invalid job schema')
    def string(v,maxlen): return isinstance(v,str) and 0<len(v.strip())<=maxlen and not any(ord(c)<32 for c in v)
    if 'voice' in j:
        from narration import VOICES
        if j['voice'] not in VOICES: raise ValueError('Unknown repository voice')
    if not string(j['title'],100): raise ValueError('Invalid project title')
    if (type(j['width']) is not int or type(j['height']) is not int or (j['width'],j['height']) not in [(540,960),(720,1280),(1080,1920)]): raise ValueError('Use 9:16 supported resolution')
    if type(j['fps']) is not int or j['fps'] not in [24,30]: raise ValueError('Invalid fps')
    if not isinstance(j['shots'],list) or not 1<=len(j['shots'])<=20: raise ValueError('1–20 shots required')
    for s in j['shots']:
        if not isinstance(s,dict) or not {'kind','duration','title','caption'}<=set(s) or set(s)-{'kind','duration','title','caption','narration'} or s['kind'] not in KINDS: raise ValueError('Unknown shot schema or kind')
        if type(s['duration']) not in (float,int) or not math.isfinite(s['duration']) or not 1<=s['duration']<=30 or abs(s['duration']*j['fps']-round(s['duration']*j['fps']))>1e-6: raise ValueError('Shot duration must be frame-aligned, 1–30 seconds')
        if not string(s['title'],65) or not string(s['caption'],115): raise ValueError('Shot text exceeds limits')
        if 'narration' in s and ('voice' not in j or not string(s['narration'],200)): raise ValueError('Narration requires a selected voice and at most 200 characters')
    if sum(s['duration'] for s in j['shots'])>180: raise ValueError('Maximum 180 seconds')
    return j

def render(job,output,stage='full',voiceover=None):
    validate(job)
    if 'voice' in job:
        if voiceover: raise ValueError('Choose repository voice or external voiceover, not both')
        from narration import synthesize
        # A narrated preview shows one complete spoken scene, never clips the sentence.
        if stage=='preview':
            job=copy.deepcopy(job);job['shots']=job['shots'][:1]
        with tempfile.TemporaryDirectory(prefix='mh3d-voice-') as work:
            aligned, audio, meta=synthesize(job,work)
            validate(aligned)
            return render_media(aligned,output,stage,audio,meta)
    return render_media(job,output,stage,voiceover)

def render_media(job,output,stage='full',voiceover=None,narration=None):
    output=Path(output).resolve();output.parent.mkdir(parents=True,exist_ok=True)
    fps=job['fps'];total=sum(round(s['duration']*fps) for s in job['shots'])
    if stage=='preview' and narration is None: total=min(total,2*fps)
    sample_indices=set([0,total-1])
    start=0
    for s in job['shots']:
        n=round(s['duration']*fps)
        sample_indices.update(start+int((n-1)*q) for q in (0,.25,.5,.75,1));start+=n
    qa={'frames':total,'fps':fps,'duration':total/fps,'samples':[],'stage':stage,'audio':bool(voiceover)}
    if narration is not None: qa['narration']=narration
    sample_dir=output.parent/(output.stem+'_frames');sample_dir.mkdir(exist_ok=True)
    temp=output.with_suffix('.rendering.mp4')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate',str(fps),'-vcodec','mjpeg','-i','-']
    if voiceover: cmd+=['-i',str(Path(voiceover).resolve()),'-map','0:v:0','-map','1:a:0','-af','apad','-c:a','aac','-b:a','128k','-t',str(total/fps)]
    else: cmd+=['-an']
    cmd+=['-c:v','libx264','-threads','3','-preset','fast','-crf','18','-vf','scale=in_range=pc:out_range=tv,format=yuv420p','-color_range','tv','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
    proc=None
    try:
        # Validate layout with the actual font and canvas before opening encoder.
        t=0
        for shot in job['shots']:
            _,m=frame(job,t)
            if m['titleLines']>2 or m['captionLines']>3 or not m['titleFits'] or not m['captionFits']: raise ValueError(f'Text does not fit shot {m["shot"]+1}')
            t+=shot['duration']
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for i in range(total):
            im,m=frame(job,i/fps)
            buf=io.BytesIO();im.save(buf,format='JPEG',quality=95,subsampling=0)
            jpg=buf.getvalue();proc.stdin.write(jpg)
            if i in sample_indices:
                name=f'{i:05d}.jpg';(sample_dir/name).write_bytes(jpg);m['sample']=name;qa['samples'].append(m)
            if i%fps==0: print(f'frame {i}/{total}',flush=True)
        proc.stdin.close()
        if proc.wait()!=0: raise RuntimeError('FFmpeg failed')
        os.replace(temp,output)
        qa['probe']=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]))
        output.with_suffix('.qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2))
        return qa
    except BaseException:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        temp.unlink(missing_ok=True);raise

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('job');p.add_argument('--out',required=True);p.add_argument('--stage',choices=['preview','full'],default='full');p.add_argument('--voiceover',help='Optional local voiceover audio file; aligned externally to shots');p.add_argument('--voice',help='Repository VieNeu voice, overrides job voice');a=p.parse_args()
    job=json.loads(Path(a.job).read_text());
    if a.voice: job['voice']=a.voice
    render(job,a.out,a.stage,a.voiceover)
if __name__=='__main__':main()

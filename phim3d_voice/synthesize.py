"""Generate Ray3D audio only. Reuse the existing VieNeu voice engine and pronunciation."""
import json, os, pathlib, re, subprocess, sys, unicodedata, wave
root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'engine'))
from lam_video import clean_say
def strict_voice(items, wanted):
    def clean(s):
        return unicodedata.normalize('NFC', str(s)).strip().lstrip('⭐').strip().split('—')[0].strip()
    pairs = [(str(x[0]),str(x[1])) if isinstance(x,(list,tuple)) and len(x)>1 else (str(x),str(x)) for x in items]
    matches = {vid for label,vid in pairs if wanted == vid or wanted == label or clean(wanted) == clean(label)}
    if len(matches) != 1: raise ValueError('Selected preset unavailable or ambiguous')
    return matches.pop()

def main():
    smoke=os.environ.get('RAY_SMOKE')=='true'
    job = {'lines':[{'id':'smoke-'+region,'voice':voice,'text':'Xin chào, đây là bản kiểm thử giọng nói.'} for region,voice in [('bac','Hải Đăng'),('trung','Ngọc Trân'),('nam','Thùy Dung')]]} if smoke else json.loads(os.environ['JOB'])
    rows = job['lines']
    if not isinstance(rows, list) or not 1 <= len(rows) <= 20:
        raise ValueError('Invalid number of lines')
    from vieneu import Vieneu
    try: tts = Vieneu(precision='fp32')
    except TypeError: tts = Vieneu()
    labels = list(tts.list_preset_voices())
    known = {str(x[1] if isinstance(x,(list,tuple)) and len(x)>1 else x) for x in labels}
    out = pathlib.Path('ray3d_voice_out'); out.mkdir(exist_ok=True)
    manifest = []
    for r in rows:
        idx, voice, text = r['id'], r['voice'], r['text']
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',idx) or not 1 <= len(voice) <= 180 or not 1 <= len(text) <= 1000:
            raise ValueError('Invalid line')
        try:
            if voice.startswith('clone:'):
                name=voice[6:]
                if pathlib.Path(name).name!=name or not re.fullmatch(r'[A-Za-z0-9_.-]+\.(wav|mp3|m4a|aac|ogg|webm|mp4)',name,re.I):
                    raise ValueError('Invalid reference')
                ref=root/'engine'/'assets'/'giong'/name
                if not ref.is_file(): raise ValueError('Missing reference')
                wav=out/f'ref-{idx}.wav'
                subprocess.run(['ffmpeg','-v','error','-y','-i',str(ref),'-ac','1','-ar','24000','-t','15',str(wav)],check=True)
                kw={'ref_audio':str(wav)}
            else:
                vid=strict_voice(labels,voice)
                if vid not in known: raise ValueError('Selected voice is not installed')
                kw={'voice':vid}
            wav=out/f'{idx}.wav'; text=clean_say(text)
            if not text.strip(): raise ValueError('Empty spoken text')
            tts.save(tts.infer(text,**kw),str(wav))
            if not wav.is_file() or wav.stat().st_size<100: raise ValueError('Empty audio')
            if smoke:
                with wave.open(str(wav),'rb') as f:
                    duration=f.getnframes()/f.getframerate()
                    if duration<0.3 or duration>30: raise ValueError('Invalid smoke duration')
                    data=f.readframes(f.getnframes())
                    if not any(data): raise ValueError('Silent smoke audio')
                    print('Smoke',idx,'seconds',round(duration,3),flush=True)
            manifest.append({'id':idx,'voice':voice,'file':wav.name})
            print('OK line',idx,flush=True)
        except Exception as e:
            manifest.append({'id':idx,'voice':voice,'error':str(e)[:200]})
            print('FAILED line',idx, type(e).__name__,flush=True)
        finally:
            (out/f'ref-{idx}.wav').unlink(missing_ok=True)
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False),encoding='utf-8')
    if smoke and any('error' in row for row in manifest): raise RuntimeError('Voice smoke test failed')
if __name__=='__main__': main()

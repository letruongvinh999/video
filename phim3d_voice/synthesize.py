"""Generate Ray3D audio only. Reuse the existing VieNeu voice engine and pronunciation."""
import json, os, pathlib, re, subprocess, sys
root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'engine'))
from vieneu_worker import resolve_voice
from lam_video import clean_say
def main():
    job = json.loads(os.environ['JOB'])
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
                vid=resolve_voice(tts,voice)
                if vid not in known: raise ValueError('Selected voice is not installed')
                kw={'voice':vid}
            wav=out/f'{idx}.wav'; text=clean_say(text)
            if not text.strip(): raise ValueError('Empty spoken text')
            tts.save(tts.infer(text,**kw),str(wav))
            if not wav.is_file() or wav.stat().st_size<100: raise ValueError('Empty audio')
            manifest.append({'id':idx,'voice':voice,'file':wav.name})
            print('OK line',idx,flush=True)
        except Exception as e:
            manifest.append({'id':idx,'voice':voice,'error':str(e)[:200]})
            print('FAILED line',idx, type(e).__name__,flush=True)
        finally:
            (out/f'ref-{idx}.wav').unlink(missing_ok=True)
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False),encoding='utf-8')
if __name__=='__main__': main()

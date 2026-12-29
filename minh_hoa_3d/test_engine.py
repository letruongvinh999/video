import copy,json,math,subprocess,unittest
from pathlib import Path
import numpy as np
from render import validate
from scene import frame
from narration import VOICES, SR, schedule
ROOT=Path(__file__).resolve().parent
DEMO=json.loads((ROOT/'demos/mat_doc.json').read_text())
PEND=json.loads((ROOT/'demos/con_lac.json').read_text())

class EngineTests(unittest.TestCase):
    def test_valid(self):
        for j in (DEMO,PEND):self.assertIs(validate(j),j)
    def test_invalid(self):
        for path,value in [(('fps',),0),(('width',),9999),(('shots',0,'duration'),float('nan')),(('shots',0,'duration'),1.123),(('shots',0,'kind'),'arbitrary_script'),(('shots',0,'caption'),'a'*116)]:
            j=copy.deepcopy(DEMO);d=j
            for k in path[:-1]:d=d[k]
            d[path[-1]]=value
            with self.subTest(path=path,value=value),self.assertRaises(ValueError):validate(j)
    def test_determinism_and_boundary(self):
        a,ma=frame(DEMO,2.95);b,mb=frame(DEMO,3)
        self.assertEqual(ma['kind'],'intro');self.assertEqual(mb['kind'],'ramp')
        c,mc=frame(DEMO,3)
        self.assertEqual(mb,mc);self.assertEqual(b.tobytes(),c.tobytes())
        self.assertNotEqual(a.tobytes(),b.tobytes())
    def test_ramp_physics(self):
        metrics=[frame(DEMO,t)[1] for t in [3,5,6,7,8,9,9.96]]
        for m in metrics:
            a,b,p=map(np.array,[m['rampTop'],m['rampBottom'],m['ballCenter']]);delta=b-a
            v=(p-a)-delta*np.dot(p-a,delta)/np.dot(delta,delta)
            self.assertAlmostEqual(np.linalg.norm(v),m['radius']+.08,places=6)
        distances=[m['progress'] for m in metrics]
        self.assertTrue(all(a<=b for a,b in zip(distances,distances[1:])))
        self.assertGreater(distances[-1],.95)
        self.assertGreater(distances[-2]-distances[-3],distances[2]-distances[1])
    def test_pendulum_length(self):
        for t in [0,.65,1.3,1.95,2.6]:
            _,m=frame(PEND,t)
            self.assertAlmostEqual(math.dist(m['pivot'],m['ballCenter']),m['length'],places=6)
        self.assertLess(frame(PEND,1.3)[1]['angle'],0)
    def test_voice_schema(self):
        j=json.loads((ROOT/'demos/mat_doc_voice.json').read_text());self.assertIs(validate(j),j);self.assertEqual(j['voice'], 'Thiện Minh');self.assertEqual(len(VOICES),15)
        j['voice']='unknown voice'
        with self.assertRaises(ValueError):validate(j)
    def test_voice_alignment(self):
        j=json.loads((ROOT/'demos/mat_doc_voice.json').read_text())
        tracks=[np.full(int(SR*4.1),.05,np.float32),np.full(int(SR*6.4),.05,np.float32)]
        reviews=[{'diem':.95,'nghe':'test','chua_kiem':False}, {'diem':.98,'nghe':'test','chua_kiem':False}]
        out,pcm,meta=schedule(j,tracks,reviews)
        self.assertGreater(out['shots'][0]['duration'],j['shots'][0]['duration'])
        self.assertEqual(out['shots'][1]['duration'],7)
        self.assertEqual(len(pcm),round(sum(s['duration'] for s in out['shots'])*SR))
        for scene in meta['scenes']:
            self.assertLess(scene['voice_end'],scene['scene_end'])
            self.assertLess(scene['scene_start'],scene['voice_start'])
            self.assertGreater(float(np.abs(pcm[round(scene['voice_start']*SR):round(scene['voice_end']*SR)]).max()),.03)
        self.assertFalse(meta['needs_listening_review'])
        with self.assertRaises(RuntimeError):schedule(j,[np.zeros(SR),tracks[1]],reviews)
    def test_text_fits(self):
        for j in (DEMO,PEND):
            t=0
            for shot in j['shots']:
                im,m=frame(j,t);self.assertEqual(im.size,(j['width'],j['height']))
                self.assertLessEqual(m['titleLines'],2);self.assertLessEqual(m['captionLines'],3);t+=shot['duration']

def check_mp4(p):
    p=Path(p);qa=json.loads(p.with_suffix('.qa.json').read_text());info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(p)]))
    v=next(x for x in info['streams'] if x['codec_type']=='video')
    assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
    assert int(v['nb_read_frames'])==qa['frames']
    assert abs(float(info['format']['duration'])-qa['duration'])<=1/qa['fps']+.02
    assert (v['width'],v['height']) in [(540,960),(720,1280),(1080,1920)]
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
    # Confirm encoded video actually changes frames, not only metadata.
    hashes=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:v','-f','framemd5','-']).decode()
    frames=[line.split(',')[-1].strip() for line in hashes.splitlines() if line and not line.startswith('#')]
    assert len(set(frames))>1 and len(frames)==qa['frames']
    streams=[x for x in info['streams'] if x['codec_type']=='audio']
    if qa.get('audio'):
        assert len(streams)==1 and streams[0]['codec_name']=='aac'
        assert abs(float(streams[0]['duration'])-qa['duration'])<=.10
    else: assert not streams
    if qa.get('narration'):
        n=qa['narration'];sr=n['sample_rate']
        pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-ac','1','-ar',str(sr),'-f','f32le','-']),dtype=np.float32)
        assert n['engine'].endswith('(VieNeu)')
        for scene in n['scenes']:
            assert scene['scene_start']<=scene['voice_start']<scene['voice_end']<=scene['scene_end']
            a,b=round(scene['voice_start']*sr),round(scene['voice_end']*sr)
            assert b<=len(pcm)+round(sr*.03) and b>a
            sound=pcm[a:b]
            assert len(sound)>sr*.15 and float(np.sqrt(np.mean(sound*sound)))>.002
            print(f"PASS voice {p.name} scene {scene['scene']}: {scene['speech_seconds']:.2f}s, Whisper score {scene['whisper_score']}, heard {scene['whisper_text']}")
    print(f'PASS {p.name}: {v["width"]}x{v["height"]}, {len(frames)} decoded frames, {qa["duration"]}s, {len(set(frames))} unique frames')

if __name__=='__main__':
    import sys
    if len(sys.argv)>1:
        for p in sys.argv[1:]:check_mp4(p)
    else:unittest.main()

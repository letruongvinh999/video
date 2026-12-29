import copy,json,math,subprocess,unittest
from pathlib import Path
import numpy as np
from render import validate
from scene import frame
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
    print(f'PASS {p.name}: {v["width"]}x{v["height"]}, {len(frames)} decoded frames, {qa["duration"]}s, {len(set(frames))} unique frames')

if __name__=='__main__':
    import sys
    if len(sys.argv)>1:
        for p in sys.argv[1:]:check_mp4(p)
    else:unittest.main()

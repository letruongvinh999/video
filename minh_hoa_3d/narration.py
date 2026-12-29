"""Adapter to the repository's existing VieNeu/Whisper voice engine; no second TTS."""
import copy, math, os, sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

# Import the shared speech implementation unchanged.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from ke_chuyen import dung_phim as shared

VOICES = tuple(shared.GIONG_BAC)
SR = shared.SR
LEAD = .15
TAIL = .25


def schedule(job, tracks, reviews):
    """Align each complete spoken line to its own visual scene, extending as needed."""
    out = copy.deepcopy(job)
    if len(tracks) != len(out['shots']) or len(reviews) != len(tracks):
        raise ValueError('Missing voice result or review for a scene')
    fps = out['fps']
    frame_cursor = 0
    pieces, meta = [], []
    for i, (shot, audio, review) in enumerate(zip(out['shots'], tracks, reviews)):
        x = np.asarray(audio, dtype=np.float32)
        if x.ndim != 1 or len(x) < SR*.15 or not np.isfinite(x).all() or np.abs(x).max() < .003 or float(np.sqrt(np.mean(x*x))) < .002:
            raise RuntimeError(f'Giọng cảnh {i+1} không có tiếng hợp lệ')
        if review.get('mat_tieng'):
            raise RuntimeError(f'Bộ giọng chung báo mất tiếng cảnh {i+1}')
        dur = max(shot['duration'], math.ceil((LEAD + len(x)/SR + TAIL)*fps - 1e-9)/fps)
        if dur > 30:
            raise ValueError(f'Lời cảnh {i+1} quá dài; tối đa 30 giây/cảnh')
        frames = round(dur*fps)
        a, b = round(frame_cursor*SR/fps), round((frame_cursor+frames)*SR/fps)
        lead = round(LEAD*SR)
        if lead+len(x)>b-a:
            raise RuntimeError(f'Voice overflow in scene {i+1}')
        pcm = np.zeros(b-a, np.float32)
        pcm[lead:lead+len(x)] = x
        pieces.append(pcm)
        shot['duration'] = frames/fps
        meta.append({
            'scene': i+1, 'text': shot.get('narration') or shot['caption'],
            'scene_start': frame_cursor/fps, 'scene_end': (frame_cursor+frames)/fps,
            'voice_start': (a+lead)/SR, 'voice_end': (a+lead+len(x))/SR,
            'speech_seconds': len(x)/SR, 'rms': float(np.sqrt(np.mean(x*x))),
            'whisper_text': review.get('nghe', ''), 'whisper_score': review.get('diem'),
            'whisper_reviewed': not review.get('chua_kiem', True)
        })
        frame_cursor += frames
    if frame_cursor/fps > 180:
        raise ValueError('Video vượt 180 giây sau khi căn giọng đọc')
    return out, np.concatenate(pieces), {
        'engine': 'ke_chuyen.dung_phim.doc_giong (VieNeu)', 'voice': out['voice'],
        'sample_rate': SR, 'scenes': meta,
        'needs_listening_review': any(not s['whisper_reviewed'] or s['whisper_score'] is None or s['whisper_score'] < .8 for s in meta)
    }


def synthesize(job, work):
    if os.environ.get('FAKE_TTS'):
        raise RuntimeError('Minh họa 3D yêu cầu VieNeu thật, không chấp nhận FAKE_TTS')
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    lines = [{'loi': s.get('narration') or s['caption'], 'giong': job['voice']} for s in job['shots']]
    tracks, reviews = shared.doc_giong(lines, str(work))
    aligned, pcm, meta = schedule(job, tracks, reviews)
    voice_path = work/'narration.wav'
    wavfile.write(voice_path, SR, np.int16(np.clip(pcm, -1, 1)*32767))
    for s in meta['scenes']:
        print(f"Giọng cảnh {s['scene']}: {s['speech_seconds']:.2f}s, ảnh {s['scene_end']-s['scene_start']:.2f}s, Whisper {s['whisper_score']}", flush=True)
    return aligned, voice_path, meta

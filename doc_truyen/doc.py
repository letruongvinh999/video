#!/usr/bin/env python3
# Đọc truyện dài: dán truyện chữ -> video ngang 1920x1080, nền tối không ảnh,
# một giọng đọc liền mạch + phụ đề cháy + thanh tiến trình. Dựng trên GitHub Actions.
# Dùng: python doc_truyen/doc.py job.json out
# job = {id, title, script, giong} hoặc {id, title, script_path, giong} (truyện dài cất trong kho)
import json, math, os, re, shutil, subprocess, sys, time, unicodedata, wave

T0 = time.time()
GIONG_BAC = ['Hải Đăng', 'Quốc Tuấn', 'Phạm Tuyên', 'Xuân Vĩnh', 'Thiện Minh', 'Thanh Bình',
             'Minh Đức', 'Thiền Tâm Đức', 'Adam bựa', 'Đoan Trang', 'Ngọc Huyền', 'Trúc Ly',
             'Ngọc Linh', 'Quỳnh Anh', 'Mai Anh']
WORDS_PER_SEC = 4.0          # ~240 chữ/phút (đo thật: 90 chữ -> 21 giây), ước lượng + thay khoảng lặng
PAUSE_CHUNK = 0.25
PAUSE_PARA = 0.6


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        tail = '\n'.join((r.stderr or r.stdout or '').strip().splitlines()[-8:])
        raise RuntimeError(f"{cmd[0]} lỗi {r.returncode}: {tail}")
    return r


def slug(s):
    s = unicodedata.normalize('NFD', str(s or '')).replace('đ', 'd').replace('Đ', 'D')
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')[:60] or 'doc_truyen'


# ---------- chia truyện thành đoạn đọc 30-45 chữ ----------
def split_long(sentence, cap=45):
    """Câu quá dài: cắt theo dấu phẩy/chấm phẩy, vẫn dài nữa thì cắt theo chữ."""
    parts, cur = [], ''
    for piece in re.split(r'(?<=[,;:])\s+', sentence):
        if cur and len((cur + ' ' + piece).split()) > cap:
            parts.append(cur); cur = piece
        else:
            cur = (cur + ' ' + piece).strip()
    if cur:
        parts.append(cur)
    out = []
    for p in parts:
        w = p.split()
        while len(w) > cap:
            out.append(' '.join(w[:cap])); w = w[cap:]
        if w:
            out.append(' '.join(w))
    return out


def chunk_script(script):
    """Trả [(text, pause_after)]: gộp câu cho đủ ~30 chữ, không quá 45; hết đoạn nghỉ lâu hơn."""
    paras = [p.strip() for p in re.split(r'\n\s*\n', script.replace('\r', '')) if p.strip()]
    chunks = []
    for para in paras:
        para = re.sub(r'\s+', ' ', para)
        sentences = [s.strip() for s in re.split(r'(?<=[.!?…])\s+', para) if s.strip()]
        units = []
        for s in sentences:
            units.extend(split_long(s) if len(s.split()) > 45 else [s])
        cur = ''
        for u in units:
            if cur and len(cur.split()) >= 30:
                chunks.append([cur, PAUSE_CHUNK]); cur = u
            elif cur and len((cur + ' ' + u).split()) > 45:
                chunks.append([cur, PAUSE_CHUNK]); cur = u
            else:
                cur = (cur + ' ' + u).strip()
        if cur:
            # đoạn cuối ngắn thì gộp vào đoạn trước nếu còn chỗ, tránh đoạn cụt
            if chunks and len(cur.split()) < 8 and len((chunks[-1][0] + ' ' + cur).split()) <= 45:
                chunks[-1][0] += ' ' + cur
            else:
                chunks.append([cur, PAUSE_CHUNK])
        if chunks:
            chunks[-1][1] = PAUSE_PARA
    if chunks:
        chunks[-1][1] = 0.0
    return [(t, p) for t, p in chunks if t.strip()]


# ---------- làm sạch chữ cho máy đọc (phụ đề giữ nguyên văn) ----------
def load_phat_am():
    for path in ('engine/phat_am.json', os.path.join(os.path.dirname(__file__), '..', 'engine', 'phat_am.json')):
        try:
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
            if isinstance(d, dict):
                return {str(k): str(v) for k, v in d.items() if isinstance(v, str) and k and v}
        except Exception:
            pass
    return {}


PHAT_AM = load_phat_am()


def clean_for_tts(text):
    t = text
    t = re.sub(r'https?://\S+', ' ', t)
    t = t.replace('%', ' phần trăm ').replace('&', ' và ')
    t = re.sub(r'[*_#>`~|\\]', ' ', t)
    t = re.sub(r'\s*[-–—]{2,}\s*', ', ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    for k in sorted(PHAT_AM, key=len, reverse=True):
        t = re.sub(r'(?<!\w)' + re.escape(k) + r'(?!\w)', PHAT_AM[k], t)
    return t or text


# ---------- đo file tiếng ----------
def wav_info(path):
    """(giây, RMS 0..1) đọc bằng wave; không đọc được thì dùng ffprobe, RMS coi như có tiếng."""
    try:
        with wave.open(path, 'rb') as w:
            n, rate, width, ch = w.getnframes(), w.getframerate(), w.getsampwidth(), w.getnchannels()
            raw = w.readframes(n)
        dur = n / rate if rate else 0
        if width == 2 and raw:
            import array
            a = array.array('h'); a.frombytes(raw[:len(raw) // 2 * 2])
            step = max(1, len(a) // 200000)
            vals = a[::step]
            rms = math.sqrt(sum(v * v for v in vals) / max(1, len(vals))) / 32768.0
        elif width == 1 and raw:
            vals = raw[::max(1, len(raw) // 200000)]
            rms = math.sqrt(sum((v - 128) ** 2 for v in vals) / max(1, len(vals))) / 128.0
        else:
            rms = 0.1
        return dur, rms
    except Exception:
        try:
            out = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                       '-of', 'csv=p=0', path]).stdout.strip()
            return float(out or 0), 0.1
        except Exception:
            return 0.0, 0.0


def make_silence(path, seconds):
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi',
         '-i', 'anullsrc=r=44100:cl=mono', '-t', f'{seconds:.3f}',
         '-c:a', 'pcm_s16le', path])


def standardize(src, dst):
    """Mọi đoạn về cùng một dạng wav 44100 mono để nối thẳng, không lệch mẫu."""
    run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-vn',
         '-af', 'aresample=44100,pan=mono|c0=c0', '-c:a', 'pcm_s16le', dst])


# ---------- giọng đọc ----------
class Reader:
    def __init__(self, giong):
        self.fake = os.environ.get('FAKE_TTS') == '1'
        self.voice = giong if giong in GIONG_BAC else 'Thiện Minh'
        self.tts = None
        if not self.fake:
            from vieneu import Vieneu
            try:
                self.tts = Vieneu(precision='fp32')
            except Exception:
                self.tts = Vieneu()
            try:
                names = []
                for v in self.tts.list_preset_voices() or []:
                    names.append(v if isinstance(v, str) else
                                 (v.get('name') or v.get('voice') or str(v[0])) if isinstance(v, (dict, list, tuple)) else str(v))
                if names and self.voice not in names:
                    self.voice = 'Thiện Minh' if 'Thiện Minh' in names else names[0]
                log('Giọng dùng:', self.voice, '| máy có', len(names), 'giọng')
            except Exception as e:
                log('Không liệt kê được giọng, cứ dùng', self.voice, ':', e)

    def read_once(self, text, path):
        if self.fake:
            dur = max(0.6, len(text.split()) / WORDS_PER_SEC)
            run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi',
                 '-i', f'sine=frequency=220:sample_rate=44100', '-t', f'{dur:.3f}',
                 '-af', 'volume=0.2', '-c:a', 'pcm_s16le', path])
            return
        self.tts.save(self.tts.infer(text, voice=self.voice), path)


# ---------- phụ đề ASS ----------
def ass_time(sec):
    sec = max(0.0, sec)
    h, m = int(sec // 3600), int(sec % 3600 // 60)
    s = sec % 60
    return f'{h}:{m:02d}:{s:05.2f}'


def wrap_lines(text, width=44, max_lines=3):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:      # gộp phần thừa vào dòng cuối
        lines = lines[:max_lines - 1] + [' '.join(lines[max_lines - 1:])]
    return r'\N'.join(lines)


def write_ass(path, segments):
    """segments: [(start, end, text)] — chia nhỏ theo ~12 chữ để phụ đề dễ đọc."""
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Doc,Noto Sans CJK JP,56,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,120,120,84,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [head]
    for start, end, text in segments:
        words = text.split()
        groups = [' '.join(words[i:i + 12]) for i in range(0, len(words), 12)] or [text]
        total = max(1, sum(len(g.split()) for g in groups))
        t = start
        for g in groups:
            dur = (end - start) * len(g.split()) / total
            txt = wrap_lines(g).replace('{', '(').replace('}', ')')
            lines.append(f'Dialogue: 0,{ass_time(t)},{ass_time(min(end, t + dur))},Doc,,0,0,0,,{txt}')
            t += dur
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def find_font():
    import glob
    for pat in ('/usr/share/fonts/**/NotoSansCJK-Bold.ttc', '/usr/share/fonts/**/NotoSansCJK-Regular.ttc',
                '/usr/share/fonts/**/NotoSansCJK*.ttc', '/usr/share/fonts/**/DejaVuSans-Bold.ttf',
                '/usr/share/fonts/**/DejaVuSans.ttf', '/usr/share/fonts/**/LiberationSans-Bold.ttf'):
        hits = sorted(glob.glob(pat, recursive=True))
        if hits:
            return hits[0]
    return None


def main():
    job_path, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    with open(job_path, encoding='utf-8') as f:
        job = json.load(f)
    title = str(job.get('title') or 'Đọc truyện').strip()[:120] or 'Đọc truyện'
    script = str(job.get('script') or '').strip()
    if not script and job.get('script_path'):
        rel = str(job['script_path'])
        here = os.path.dirname(os.path.abspath(__file__))
        for cand in (os.path.join(os.getcwd(), rel), os.path.join(os.path.dirname(here), rel), rel):
            if os.path.isfile(cand):
                with open(cand, encoding='utf-8') as f:
                    script = f.read().strip()
                log(f'Đọc kịch bản từ {rel}: {len(script)} ký tự')
                break
        else:
            raise ValueError(f'Không thấy file kịch bản {rel} trong kho.')
    if len(script) < 50:
        raise ValueError('Truyện quá ngắn.')
    chunks = chunk_script(script)
    words = len(script.split())
    log(f'Truyện "{title}": {words} chữ, {len(chunks)} đoạn đọc, ước lượng {words / WORDS_PER_SEC / 60:.1f} phút')

    work = os.path.join(out_dir, '_work')
    os.makedirs(work, exist_ok=True)
    reader = Reader(str(job.get('giong') or ''))

    seg_files, segments, mat_tieng = [], [], []
    cursor = 0.0
    sil = {}
    for p in (PAUSE_CHUNK, PAUSE_PARA):
        sil[p] = os.path.join(work, f'sil_{p}.wav')
        make_silence(sil[p], p)

    for i, (text, pause) in enumerate(chunks):
        raw = os.path.join(work, f'c{i:04d}_raw.wav')
        seg = os.path.join(work, f'c{i:04d}.wav')
        ok = False
        for attempt in range(2):
            try:
                reader.read_once(clean_for_tts(text), raw)
                standardize(raw, seg)
                dur, rms = wav_info(seg)
                if dur >= 0.3 and rms > 0.002:
                    ok = True
                    break
                log(f'Đoạn {i + 1} {"câm" if dur >= 0.3 else "quá ngắn"} ({dur:.2f}s, rms {rms:.4f}), đọc lại lần {attempt + 1}')
            except Exception as e:
                log(f'Đoạn {i + 1} lỗi đọc lần {attempt + 1}: {e}')
        if not ok:
            dur = max(1.0, len(text.split()) / WORDS_PER_SEC)
            make_silence(seg, dur)
            mat_tieng.append(text[:120])
            log(f'Đoạn {i + 1} mất tiếng, thay khoảng lặng {dur:.1f}s, không dừng cả tập')
        else:
            dur, _ = wav_info(seg)
        seg_files.append(seg)
        segments.append((cursor, cursor + dur, text))
        cursor += dur
        if pause:
            seg_files.append(sil[pause])
            cursor += pause
        if (i + 1) % 20 == 0 or i + 1 == len(chunks):
            el = time.time() - T0
            eta = el / (i + 1) * (len(chunks) - i - 1)
            log(f'Đã đọc {i + 1}/{len(chunks)} đoạn, tiếng dài {cursor / 60:.1f} phút, '
                f'đã chạy {el / 60:.1f} phút, còn khoảng {eta / 60:.1f} phút')

    total = cursor
    # nối tiếng
    list_path = os.path.join(work, 'concat.txt')
    with open(list_path, 'w', encoding='utf-8') as f:
        for p in seg_files:
            f.write(f"file '{os.path.abspath(p)}'\n")
    voice_path = os.path.join(work, 'voice.wav')
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', list_path,
         '-c:a', 'pcm_s16le', voice_path])

    ass_path = os.path.join(work, 'phu_de.ass')
    write_ass(ass_path, segments)

    # tiêu đề: tự xuống dòng, ghi ra file để khỏi lo ký tự đặc biệt trong filter
    title_lines = wrap_lines(title, width=30, max_lines=3).replace(r'\N', '\n')
    title_path = os.path.join(work, 'tieu_de.txt')
    with open(title_path, 'w', encoding='utf-8') as f:
        f.write(title_lines)
    font = find_font()
    drawtext = (f"drawtext=textfile='{title_path}':fontsize=76:fontcolor=0xf5e9d0:"
                f"x=(w-text_w)/2:y=150:line_spacing=18"
                + (f":fontfile='{font}'" if font else ''))
    vf = (f"{drawtext},"
          f"subtitles='{ass_path}':fontsdir=/usr/share/fonts,"
          f"drawbox=x=0:y=1062:w='min(1920\\,max(2\\,1920*t/{total:.3f}))':h=18:color=0xf5b82e@0.95:t=fill")
    video_path = os.path.join(out_dir, 'video.mp4')
    log(f'Ghép video {total / 60:.1f} phút, 1920x1080, nền tối không ảnh…')
    run(['ffmpeg', '-y', '-v', 'error',
         '-f', 'lavfi', '-i', f'color=c=0x14100f:s=1920x1080:r=24:d={total:.3f}',
         '-i', voice_path,
         '-filter_complex', f'[0:v]{vf}[v];[1:a]loudnorm=I=-15:TP=-1.5:LRA=11[a]',
         '-map', '[v]', '-map', '[a]', '-t', f'{total:.3f}',
         '-c:v', 'libx264', '-preset', 'veryfast', '-tune', 'stillimage', '-crf', '23',
         '-g', '240', '-pix_fmt', 'yuv420p',
         '-c:a', 'aac', '-b:a', '160k', '-ar', '44100',
         '-movflags', '+faststart', video_path])

    dur, _ = wav_info(voice_path)
    info = {'ok': True, 'loai': 'doc_truyen', 'title': title,
            'seconds': round(total, 1), 'file': slug(title) + '.mp4',
            'words': words, 'chunks': len(chunks), 'cau_mat_tieng': mat_tieng}
    with open(os.path.join(out_dir, 'info.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    shutil.rmtree(work, ignore_errors=True)
    log(f'Xong: {total / 60:.1f} phút, {len(mat_tieng)} đoạn mất tiếng, '
        f'file {os.path.getsize(video_path) / 1e6:.1f} MB, tổng thời gian dựng {(time.time() - T0) / 60:.1f} phút')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        out_dir = sys.argv[2] if len(sys.argv) > 2 else 'out'
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, 'info.json'), 'w', encoding='utf-8') as f:
            json.dump({'ok': False, 'loai': 'doc_truyen', 'error': str(e)[:500]}, f, ensure_ascii=False)
        sys.exit(1)

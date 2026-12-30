"""Pilot only: automatic technical playback gates, no claim of human approval."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, os, shutil, subprocess
out=Path('pilot-output');out.mkdir(exist_ok=True)
with sync_playwright() as p:
    args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
    exe=os.environ.get('RAY_CHROME') or shutil.which('google-chrome')
    b=p.chromium.launch(headless=True,executable_path=exe or None,args=args)
    page=b.new_page(viewport={'width':1440,'height':1100},accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda e:(errors.append(str(e)),print('PAGE ERROR',e,flush=True)))
    page.on('dialog',lambda d:d.accept())
    try:
        page.goto('http://127.0.0.1:8765/phim-3d',wait_until='domcontentloaded',timeout=60000)
        page.wait_for_function("document.querySelector('#engineBadge').textContent.includes('sẵn sàng')",timeout=90000)
        L=lambda id:page.locator('#'+id)
        L('workspaceMode').select_option('trial')
        L('title').fill('Chiếc bánh dành cho bà – Pilot độc lập')
        L('script').fill(Path('phim3d_pilot/script.txt').read_text())
        L('split').click()
        pr=lambda:page.evaluate("JSON.parse(localStorage.getItem('ray.phim3d.v1.project.trial'))")
        cast={c['name']:c for c in pr()['cast']}
        assert set(cast)=={'Minh','Lan','Bà Hòa','Nam'},cast
        assert [cast[n]['resolvedVoice'] for n in ('Minh','Lan','Bà Hòa')]==['Hải Đăng','Ngọc Huyền','Ngọc Linh']
        assert cast['Nam']['region']=='nam' and cast['Nam']['resolvedVoice'] in ('Adam','Thái Sơn','Minh Triết','Đức Trí')
        assert len(set(c['resolvedVoice'] for c in cast.values()))==4
        print('CAST',[(c['name'],c['resolvedVoice'],c['region']) for c in cast.values()],flush=True)
        # Five manually specified director choices, from existing approved loop motions.
        motions=['ual1-idle-talking-loop','ual1-idle-talking-loop','ual1-sitting-talking-loop','ual1-idle-talking-loop','ual1-idle-talking-loop']
        angles=['medium','close','medium','close','medium']
        for i in range(5):
            page.locator('#scenes .scene-item').nth(i).click()
            L('motion').select_option(motions[i]);L('camera').select_option(angles[i])
        L('generateAll').click()
        page.wait_for_function("document.querySelector('#voiceJobStatus').textContent.includes('Đã tạo và gán 5/5') || document.querySelector('#voiceJobStatus').textContent.startsWith('Không tạo được thoại')",timeout=720000)
        msg=L('voiceJobStatus').inner_text();print('VOICE',msg,flush=True);assert '5/5' in msg
        # Technical-only pilot: let actual audio and each rendered clip play through;
        # record that these are machine test approvals, not director acceptance.
        for i in range(5):
            page.locator('#scenes .scene-item').nth(i).click()
            L('listenSceneAudio').click()
            page.wait_for_function("!document.querySelector('#approveAudio').disabled",timeout=45000)
            L('approveAudio').click()
            page.wait_for_function("!document.querySelector('#approveBlueprint').disabled",timeout=30000)
            L('approveBlueprint').click()
        print('LOCKED 5 REAL AUDIO DURATIONS + 5 BLUEPRINTS',flush=True)
        L('renderMissing').click()
        page.wait_for_function("document.querySelector('#status').textContent.includes('Đã kết xuất 5 cảnh riêng') || document.querySelector('#status').classList.contains('error')",timeout=900000)
        msg=L('status').inner_text();print('RENDER',msg,flush=True);assert '5 cảnh riêng' in msg
        for i in range(5):
            page.locator('#scenes .scene-item').nth(i).click();L('viewRendered').click()
            page.wait_for_function("!document.querySelector('#shotVideo').hidden",timeout=45000)
            with page.expect_download(timeout=30000) as d:L('downloadShot').click()
            d.value.save_as(out/f'shot-{i+1:02d}.webm')
            page.evaluate("document.querySelector('#shotVideo').play()")
            page.wait_for_function("!document.querySelector('#approveShot').disabled",timeout=45000)
            L('approveShot').click();print('TECHNICAL PLAYBACK PASS',i+1,flush=True)
        L('trialCut').click()
        page.wait_for_function("!document.querySelector('#downloadVideo').hidden",timeout=60000)
        with page.expect_download(timeout=30000) as d:L('downloadVideo').click()
        d.value.save_as(out/'Ray_pilot.webm')
        with page.expect_download(timeout=30000) as d:L('saveProject').click()
        d.value.save_as(out/'ray-project.json')
        # The application deliberately excludes the trial cut from the final-film manifest.
        # Verify the trial through actual packets and duration instead, and keep a separate report.
        js=json.loads((out/'ray-project.json').read_text())
        assert all(x['status']=='approved' for x in js['media_assets.json']['rendered_shots'])
        assert js['project_manifest.json']['pipeline_state']['post_finisher']=='pending'
        def video_packets(path):
            v=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=data_hash','-of','json',str(path)]))
            return [x['data_hash'] for x in v['packets']]
        merged=video_packets(out/'Ray_pilot.webm')
        original=sum([video_packets(out/f'shot-{i:02d}.webm') for i in range(1,6)],[])
        assert merged==original and len(merged)==sum(x['frame_count'] for x in js['production_blueprint.json']['shots'])
        meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,width,height','-of','json',str(out/'Ray_pilot.webm')]))
        expected=js['production_blueprint.json']['totalDuration']
        assert abs(float(meta['format']['duration'])-expected)<.075
        assert {x['codec_name'] for x in meta['streams']}=={'vp8','opus'}
        r={'status':'pilot_review_needed','reused_shots':5,'rerendered_frames':0,'frames':len(merged),'duration':expected,'qa_sync_passed':True,'final_approved':False,'technical_playback_automated':True}
        (out/'pilot-result.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
        print('TRIAL DRAFT',r,flush=True)
        (out/'README.txt').write_text('Ray pilot. TTS: actual VieNeu; rendering: Ray / Chromium WebGL and WebCodecs; no OpenAI service invoked. Technical gate playback was automated; final human approval is pending. Two existing character models and fixed bakery backdrop. Regional ages not all acoustically verified.\n',encoding='utf-8')
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(out/'Ray_pilot.webm'),'-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','20','-c:a','aac','-b:a','128k','-movflags','+faststart',str(out/'Ray_pilot.mp4')],check=True)
        with (out/'ffprobe.json').open('w') as f: subprocess.run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(out/'Ray_pilot.mp4')],stdout=f,check=True)
        print('PILOT OUTPUT READY',flush=True)
    finally:
        page.screenshot(path=str(out/'screen.png'),full_page=True)
        b.close()

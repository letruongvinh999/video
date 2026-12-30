# Ray Phim 3D — 0.4
Independent /phim-3d workflow, no changes to other Ray production pages or the approved V6.6 phone asset.

## Production gates
Based on the four core skills in [Cẩm nang xây dựng xưởng phim Agentic AI](https://docs.google.com/document/d/1k1-bA_412YilVTG-Q-X6O6Y_gVosOiDi/edit?usp=sharing). Manual approval gates are Ray's adaptation, not a verbatim checklist from the document.
1. Script/audio: load or generate actual audio, listen, lock duration and dialogue per shot.
2. Direction: approve shot specification (actor, staging, motion, camera, frame count).
3. Render separately: play the individual result, approve/reject; history, failure notes, and restore; changing a shot invalidates only relevant approvals. Cached encoded video packets in IndexedDB.
4. Post: optional approved first-minute pilot, assemble approved packet streams without rerendering video, encode synced final narration and export WebM/SRT after user watches and approves. Metadata for SFX cue only; music/SFX mixing not implemented.
Channel DNA and series bible, project mode (trial/production independent local records), JSON contracts master_script, production_blueprint, media_assets, export_result, project_manifest. Browser storage is local to this browser; JSON export is metadata, not the video/audio cache.

## Casting
25 existing VieNeu presets grouped by voice region and gender. Main voices reserved before support casting; support cannot reuse a lead, even on manual selection. Default project region shown in UI; explicit exceptions require a reason. Exact age label prioritized, no known-age mismatch auto-selected. An unclassified adult candidate requires audition; child/elder without matching classified voice requires manual selection/classification. Voice age labels from Kể chuyện are casting hints, not actual speaker age. New clones require user-confirmed profile. Server validates v4 cast/voice/region/gender policy; v3 endpoint kept for compatibility with previously loaded pages. Exact TTS name matching prevents fuzzy substitution.
Example:
    BỐI CẢNH: làng quê miền Bắc
    VAI: Lan = nữ, 25 tuổi, vai chính, giọng Ngọc Huyền
    VAI: Hà = nữ, 25 tuổi, vai phụ
    VAI: Mai = nữ, 30 tuổi, vai phụ, giọng miền Nam, từ miền Nam ra miền Bắc
    Lan: Xin chào.
    Hà: Chào chị.
    Mai: Chào mọi người.

## Motion library (unchanged)
Quaternius Universal Animation Library 1 and 2 Standard RM CC0; original glTF source tracks, 84 indexed clips, 20 bundled new originals plus V6.6 phone; CMU index search-only. Technical motion QA is not visual approval; preview-only actions cannot be exported. Only two existing character models, one actor per shot, and the existing bakery backdrop are supported. Region profiles affect casting, not automatic new 3D scenery or multi-character contact poses. Chrome/Edge with WebGL and WebCodecs recommended.

## Tests
Run `node web/src/phim3d/tools/test-voice-policy.mjs` for casting guard regressions; separate browser testing used real WebCodecs VP8/Opus and a WAV fixture. The Phim 3D voice-only Actions workflow includes a generic three-region synthesis smoke test, independent of legacy workflows.

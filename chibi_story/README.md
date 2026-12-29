# Tấm vé đến ngày mai — thử nghiệm 3D / 2.5D / 2D
This isolated module makes a Vietnamese narrated short story, targeting 300 seconds.
- 3D: analytic CPU renderer, orthographic camera, original modular chibi geometry, actual GLB exports.
- 2.5D: independent PNG depth layers, parallax, and transparent rendered characters.
- 2D: original flat art, character sprites and illustrated inserts.
- Existing `ke_chuyen.dung_phim.doc_giong` (VieNeu, Thiện Minh; Whisper reviews). No music, no lip sync.
- 12 actual rendered frames/s encoded at 24fps, 540×960, H.264/AAC. Narration preserved; if it exceeds five minutes, the film extends rather than clips speech.
- GLB files expose named parts but are not skeletal/skinned meshes; procedural posing is in assets.py.
- Run from repository root: `python -m chibi_story.render --preview --out output_chibi` (silent, 21 s) or omit --preview for real narration.
- `--assets-only` exports assets and contact sheet. No production routes or existing methods modified.

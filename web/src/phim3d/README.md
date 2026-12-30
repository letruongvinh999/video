# Ray Phim 3D — 0.1.0
Independent route `/phim-3d`; all data is local to the browser, no Cloudflare secrets, GitHub render jobs, external APIs, or legacy workspaces are used. Legacy routing remains unchanged; shared nav adds one link and fits seven mobile links. The new page loads only the shared visual shell, not legacy scripts.

## Supported prototype
- Locked original Ray V6.1 character rendered by the Ray-approved V6.6 engine, bakery setting and original source-based phone gesture. All five original JS resources are gzip-packed and split into text-imported assets for the existing Wrangler configuration. They decompress to byte-identical source.
- One approved character, one phone loop already in the raised position, three camera presets. No invented walk, pickup, put-down, handshake, multi-actor scene or lip-sync.
- Script lines become shots; each can use an uploaded real voice file. The file content hash is the voice ID; reupload the same file after refresh to reconnect it. Voice duration sets the shot duration. Voice files stay in memory; project metadata is saved locally under `ray.phim3d.v1.project`. No server storage.
- Live 3D preview and deterministic 960x540 WebM output with audio using WebCodecs VP8/Opus in compatible browsers (Chrome/Edge). Encoding speed depends on browser/device; keep the tab active. No cloud job; prototype limited to 50 shots, 10 minutes, 120 seconds per shot.
- Four separate JSON export contracts: master_script, production_blueprint, media_assets, export_result. Export JSON is a manifest, not an archive of the user voice files.

## Gate for new assets
Only allow a character-motion pair after it has its source license and versioned source data, geometry lock and retarget verification, visual review and user approval. Do not edit V6.6 assets in place or enable speculative poses. Test both hands, proportion locks, wrist orientation, object attachment, occlusion, foot contact and continuity as applicable. Existing phone QA is a sampled 90-frame head/phone clearance check with source right wrist/finger rotations; it is not a complete collision audit or universal motion guarantee. New movements require their own QA and approval before adding to the catalog.

## Credits
Quaternius UAL1/UAL2 CC0 1.0 (phone and idle motion). Three.js MIT; see included licenses.

## Future phases
Separate character/motion/background catalogs with audited rig mappings, a voice provider connected only to Phim 3D, multi-actor scene timeline, proper action transitions and server-side offline high-quality rendering. No reuse of old production queues without explicit design and testing.

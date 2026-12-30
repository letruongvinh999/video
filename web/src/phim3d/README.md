# Ray Phim 3D — 0.2.0

Independent `/phim-3d` workspace. Only files under `web/src/phim3d/` changed from V0.1. Legacy Worker routes, navigation, AI services and render jobs are not changed.

## Library
- Quaternius Universal Animation Library 1 and 2 Standard RM; 84 action clips excluding A-pose references (CC0 1.0), with 20 new original binary clips + approved original V6.6 phone.
- 12 new standalone action profiles marked technical-ready for both existing Ray chef and V6.1 customer. The approved phone is chef-only, unchanged. Eight more clips are direct 3D previews only. 63 raw source clips are indexed but not bundled. Nine selected CMU items and a separate 2,548-entry CMU source index are search-only; no claim of retarget or commercial raw redistribution.
- Source tracks preserved exactly as raw glTF Float32 data; deduplicated without numerical modification, gzip-packed with SHA-256. All 195 source transform channels decoded; direction mapping uses source skeleton and unchanged fixed Ray limb lengths. Carry preview layers source normal walking lower body & torso and original carry arm motion; box preview only, no invented hand poses. Chair prop is static during each sitting shot. Named source walking defaults CMU 07_12 and 82_08 are still in index pending BVH retarget / visual review.
- New technical QA sampled 30 fps, for each motion/character pair, checks source interpolant values, source channel counts, geometry length lock, finite positions and sampled wrist/forearm/head/torso distances. This does not prove full collision/contact or foot locking. New motions need Ray's final visual approval; preview-only motions cannot be exported by ordinary scene workflow.

## Production
- Choose one actor per shot; multiple named characters in a project with distinct voice recordings; no two-actor handshake or other contact pair yet.
- Select a source clip and five camera presets, preview on either character, assign a usable clip to selected scene. Actual source root travel for normal and formal walks; previews play in place.
- Voice recordings are stored only on the current browser's IndexedDB if available. Name/delete voices; voice length determines shot length. Project metadata in existing localStorage key. Nothing is uploaded.
- Deterministic 960x540 WebM rendering/Opus using WebCodecs, compatible Chrome/Edge. All four JSON manifest contracts preserved. No old Ray production API called.

Credits: Quaternius CC0 and Three.js MIT licenses included. CMU BVH metadata source: Carnegie Mellon Graphics Lab, conversion by Bruce Hahne (research/commercial use; do not resell raw data).

### Rebuilding and extending
Run `python tools/pack_source.py --quaternius-dir /path/to/licensed/Quaternius --cmu-index /path/to/CMU.csv --output /path/to/empty-staging`. This stages original source bytes and metadata, never overwrites QA or approves motions. Review each source motion, use `await RayMotion.audit(id, characterId)` in the 3D page, inspect multiple camera angles and motion continuity, then separately update the catalog QA status. Any change to an existing approved asset must use a new version; V6.6 phone poses were regression-tested pixel-identical after switching to a different character and motion.

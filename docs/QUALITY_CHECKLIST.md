# Quality checklist

Run at every preview and before delivering a final. Commands are given from the episode folder.

## Protected assets (every session that renders)
- [ ] `sha256sum characters/vela/vela_v3.blend characters/vela/backup/stage3_approved/vela_v3.blend` match. The same goes for `vela_base` against stage 1 and `vela_v2` against stage 2. Expected sha256 prefixes: `vela_base` `57c7a462…`, `vela_v2` `2b08e5cd…`, `vela_v3` `443f27b7…`.
- [ ] `git diff --stat <last-approved-commit> HEAD -- characters` is empty, unless a character change was approved.
- [ ] The original Archive 002 branch is unchanged: `git log -1 origin/claude/zen-mayer-1ts8am` → `1ab8321`.

## Shots (Blender)
- [ ] `python ../../production/qa/qa_shots.py . all`:
  - foot gap within about 1 cm in standing and walking shots (values like +0.2–0.7 m are ray artifacts, so check the minimum)
  - Index-to-lens distance ≥ 1.4 m
  - `face_outside_safe_samples` = 0
- [ ] Stills of each shot (start, middle and end):
  - no clipping (coat into legs or seat, Index into geometry)
  - no floating props
  - no stray outline strokes
  - no blown-out bloom
  - VELA's face and glasses readable
- [ ] Moons share a lighting direction. The palette stays on brand, with crimson only for danger.

## Performance
- [ ] Lip-sync shapes change on the words, with no flapping in pauses and a mouth that closes at sentence ends.
- [ ] Eyes look where intended (camera, object or sky). Blinks are irregular, with none mid-word on key emphasis.
- [ ] Gestures are restrained and don't repeat back to back. The head is stable while talking.
- [ ] No foot sliding (`bake_root_motion`). Walks resume from an idle loop boundary.

## Edit (Remotion)
- [ ] `FilmVelaSafeCheck` stills on about 14 frames: every caption, label, note and the chrome sit inside the dashed safe box.
- [ ] Captions never cover VELA's face or a labelled diagram.
- [ ] Labels are 34 px or larger, on pills, legible at phone size.
- [ ] Review every cut at ±0.15 s: no doubled labels during dissolves, no pops to rest pose, no empty frames.
- [ ] The medallion shows only while VELA is off-screen.

## Audio
- [ ] Speech-to-bed ratio under the voice is ≥ 10 dB (measure: narration RMS during speech vs bed RMS during speech). Archive 003 is 11.6 dB.
- [ ] Final mix peaks below −1 dBFS with no clipping (`volumedetect`). The narration is intelligible on a phone speaker.
- [ ] Every SFX lines up with its visual event (±2 frames); the music has no abrupt cuts at edits.
- [ ] Music and SFX are original or licensed; no commercial music.

## Science
- [ ] Every claim is checked and recorded in `RESEARCH.md` (history) or `INTEGRATION_PLAN.md` (science). Legends are labelled for their whole duration, maps say illustrative, and no brand artwork appears.
- [ ] Frame rate is consistent: `theme.ts` FPS = `EP_FPS` = plate JSON `fps` = `ffprobe r_frame_rate`.
- [ ] Mechanisms are drawn correctly, effects are shown at a modest scale, and "not to scale" appears where needed.

## Final encode
- [ ] `ffprobe` shows 1080×1920, `30/1` fps, H.264 `yuv420p` with `color_range=tv` (not `yuvj420p`), AAC audio, and the duration equals `EPISODE.durationS`.
- [ ] A full decode is clean: `ffmpeg -v error -i <final> -f null -` prints nothing.
- [ ] Frame count = duration × 30: `ffprobe -count_frames -select_streams v:0 -show_entries stream=nb_read_frames`.
- [ ] Audio sync: audio duration ≈ video duration (within 0.05 s). Spot-check a mid-film keyword against its caption reveal.
- [ ] No missing plate frames: each `public/blender/<shot>` count equals the shot's frame count, and no 0-byte placeholders exist (`find blender/frames -size 0`).
- [ ] Contact sheet of the final at about 1 fps, checked for artifacts. Caption readability checked at phone size, with full-resolution crops of the chrome and labels.
- [ ] Moving labels: step through each label that tracks an object at 5 fps; it must fade out before it crosses another note, label or caption.
- [ ] Loudness: `ffmpeg -i <final> -af volumedetect -vn -f null -` shows a peak below 0 dBFS.
- [ ] Record the settings and results in [EPISODE_REGISTRY.md](EPISODE_REGISTRY.md) and the handoff.

## Cover / thumbnail
- [ ] All type sits inside the safe area (x 60–910, y ≥ 210) **and** inside the 3:4 grid crop (y 240–1680).
- [ ] The title is legible at grid size (view the 3:4 crop at about 270 px wide). The subject reads in one glance.
- [ ] VELA's face is lit and visible (not the back of her head), with the Index clear of her face. She is on-model, in the episode's outfit.
- [ ] No compositing seams: no dark rings around glowing objects, and no sky gradient over geometry.

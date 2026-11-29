# The Library of Alexandria — vertical short

**Final video:** [`library-of-alexandria.mp4`](./library-of-alexandria.mp4) — 1080×1920, 30fps, h264/AAC, 51.5s.

Remotion project built with the motion-skills packs (map-animation, explainer, tiktok caption-animation, soundtrack).

## What's here

| Path | What |
|---|---|
| `src/Video.tsx` | Beat table (start times + title-box text), card layout, audio mix (music at −18 dB) |
| `src/TitleBox.tsx` | Top title box (hook text on frame 0) |
| `src/scenes/env.tsx` | Painted, animated environments: burning harbor, great hall (+ decayed), Serapeum at night, golden-hour Pharos, Hero's workshop, alternate-future Alexandria |
| `src/scenes/beats.tsx` | The 21 visual beats |
| `src/map/` | Vector Mediterranean map: camera, pins, routes, regions (12fps stutter on overlays) |
| `src/Captions.tsx` | Word-by-word burned-in captions |
| `src/Speaker.tsx` | Low-poly narrator, mouth driven by voice loudness |
| `src/data/words.json` | Word timings (whisper.cpp `medium.en`) |
| `src/data/amp.json` | Per-frame voice loudness for the lip motion |
| `music/score.py` | The code-composed score (D Hijaz drone, oud plucks, frame drum) → `public/music.mp3` |
| `public/` | Voiceover, music, fonts (OFL), grain/vignette textures |

## Re-render

```bash
npm install
```

```bash
node prep-assets.mjs
```

```bash
npx remotion render src/index.ts Alexandria out/library-of-alexandria.mp4 --crf=20
```

`remotion.config.ts` points at the headless Chromium of the cloud container; on your own machine, delete the `setBrowserExecutable` line.

Regenerate the music (needs `numpy scipy soundfile librosa`):

```bash
python3 music/score.py && ffmpeg -y -i music/score.wav -af "highpass=f=45,highpass=f=45" -b:a 192k public/music.mp3
```

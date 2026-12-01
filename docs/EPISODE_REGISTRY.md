# Episode registry

Every episode of **The Unknown Archive**, with its status, location and outputs. How to make one is in [EPISODE_TEMPLATE.md](EPISODE_TEMPLATE.md); the review gates are in [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md).

| # | Title | Host | Status | Location | Final output |
|---|---|---|---|---|---|
| — | Library of Alexandria (vertical short, before the series format) | none | Delivered (read-only) | branch `claude/zen-mayer-1ts8am`, `videos/library-of-alexandria/` | `library-of-alexandria.mp4` on that branch |
| 002 | The Second Moon (original, pre-VELA) | none | Work in progress, superseded by the VELA cut (read-only) | branch `claude/zen-mayer-1ts8am` @ `1ab8321`, `videos/archive-002-the-second-moon/` | previews only |
| 002 | **The Second Moon, with VELA** | VELA (The Observer) | **Final, delivered, frozen** (2026-11-30) | `videos/archive-002-vela/` | `videos/archive-002-vela/final/archive002_vela_1080x1920.mp4` |
| 003 | **Before He Was Santa** | VELA (winter Observer) | **Preview delivered, awaiting approval** | branch `claude/archive-003-before-santa`, `videos/archive-003-before-santa/` | — (preview: `previews/archive003_preview_540x960_24fps.mp4`, 24 fps) |

## Archive 002 · The Second Moon, with VELA
- **Plan, scenes, science review, polish notes:** [`videos/archive-002-vela/INTEGRATION_PLAN.md`](../videos/archive-002-vela/INTEGRATION_PLAN.md)
- **Cover / thumbnail:** `cover/archive002_cover_1080x1920.png` (9:16) and `cover/archive002_cover_1080x1440.png` (the 3:4 grid crop). VELA in the Observer coat stands in profile on the ridge, looking up at both moons, under the title "THE SECOND MOON" and the hook "What if Earth had two moons?". Rebuild with `RES=1080x1920 python cover/cover.py && python cover/compose.py`.
- **Approved preview:** `videos/archive-002-vela/previews/archive002_vela_preview_540x960.mp4` (polish pass, commit `ecd5c04`)
- **Narration:** the original ElevenLabs MP3 (55.95 s), unchanged. The episode runs 57.5 s (1,725 frames).
- **Final render settings:**

  | Stage | Settings |
  |---|---|
  | Blender plates | 1080×1920, 30 fps; Cycles CPU, 16 samples, adaptive sampling (threshold 0.02), OIDN denoising; Freestyle ink on VELA and the Index; a separate mist pass for depth haze |
  | Post | numpy/PIL depth haze (`m^1.45 × 0.6`, skipped for space shots) and gentle bloom (threshold 0.74) |
  | Assembly | Remotion `FilmVela`, scale 1 |
  | Encode | Remotion: H.264 (x264) CRF 17, preset slow; AAC 192 kb/s. Then ffmpeg converts the full-range output (`yuvj420p`) to limited-range BT.709 `yuv420p`: x264 CRF 16, preset slow, High@4.1, `+faststart`, audio copied (SSIM 0.998 against the Remotion output). |

  16 samples were chosen with evidence: against 32 samples, the mean pixel difference after denoising was 0.18/255.
- **Output:** `final/archive002_vela_1080x1920.mp4`, 36.2 MB, about 5.0 Mb/s video. The intermediate `out/archive002_vela_1080x1920.mp4` (39.9 MB, `yuvj420p`) is git-ignored.
- **Verification of the final** ([QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md) §Final encode, all passed):

  | Check | Result |
  |---|---|
  | Format | H.264 High, 1080×1920, `30/1`, `yuv420p`, limited (tv) range, BT.709; AAC-LC 48 kHz stereo, about 189 kb/s |
  | Frames | 1,725 decoded (57.5 s × 30); a full decode reports no errors |
  | Audio sync | Video 57.500 s, audio 57.515 s; both streams start at 0.000 |
  | Plates | Every shot's `public/blender/<shot>` count matches its cut (±1 frame of rounding at shot boundaries); 0 zero-byte placeholders |
  | Loudness | Mean −28.7 dB, peak −7.1 dBFS (no clipping) |
  | Visual | A 1-frame-per-2-s contact sheet plus full-resolution crops of the chrome, captions and diagram labels: no render artifacts, empty frames or pops; captions and labels readable |
  | Protected assets | `vela_{base,v2,v3}.blend` hashes match the backups; `claude/zen-mayer-1ts8am` still at `1ab8321` |

- **Render time:** about 7 h of Cycles CPU on 4 cores for 1,178 plate frames (about 16–20 s per frame in ground shots, faster in space shots). The container was reclaimed once mid-render; the run resumed from disk (handoff §9).
- **Post-final fix (approved by the user):** the crimson "MOON II · ESCAPING" label used to follow Moon II upward and cross the "NOT TO SCALE" note for about 6 frames (38.8–39.0 s). It now sits below the moon, is held at y ≥ 560 (new `minY` prop on `Label`), and fades out over 39.0–39.2 s (`src/vela/Labels.tsx`). Remotion-only; the plates are unchanged. The final was re-encoded with `SKIP_BLENDER=1 ./make_episode.sh final`.
- **Remaining limitations (accepted):**
  - The turtles (s08) are small; they read at 1080 but are not a hero element.
  - The city (s05) is simple low-poly boxes.
  - In s03 the "not to scale" note sits over her hair (not her face) for about 1.5 s.
  - The original coast opening ends on its upward tilt into empty sky for about 0.2 s before the cut.

## Archive 003 · Before He Was Santa
- **Topic and narration:** the historical and folkloric origins of Santa Claus. ElevenLabs narration ("Jessica – Playful Bright Warm"), 58.04 s, used as delivered.
- **Plan, storyboard, shot manifest, asset inventory:** [`videos/archive-003-before-santa/INTEGRATION_PLAN.md`](../videos/archive-003-before-santa/INTEGRATION_PLAN.md). **History:** [`RESEARCH.md`](../videos/archive-003-before-santa/RESEARCH.md). **Preview QA and render estimate:** [`QA_REPORT.md`](../videos/archive-003-before-santa/QA_REPORT.md).
- **Preview settings:** plates at 540×960, 10 samples (adaptive, denoised), 24 fps; Remotion at scale 0.5; H.264 CRF 20, then the limited-range conversion; AAC 192k.
- **Preview QA:** all automated checks pass (see QA_REPORT.md). The music uses recorded CC0 instruments (VSCO 2 CE + VCSL); ambience and SFX are still synthesised.
- **Final:** not started; waiting for the user's approval. Measured options: about 5 h cloud CPU at 8 samples (recommended) or about 8 h at 16; your GPU is unmeasured.


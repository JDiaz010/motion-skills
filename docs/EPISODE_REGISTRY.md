# Episode registry

Every episode of **The Unknown Archive**, with its status, location and outputs. How to make one is in [EPISODE_TEMPLATE.md](EPISODE_TEMPLATE.md); the review gates are in [QUALITY_CHECKLIST.md](QUALITY_CHECKLIST.md).

| # | Title | Host | Status | Location | Final output |
|---|---|---|---|---|---|
| — | Library of Alexandria (vertical short, before the series format) | none | Delivered (read-only) | branch `claude/zen-mayer-1ts8am`, `videos/library-of-alexandria/` | `library-of-alexandria.mp4` on that branch |
| 002 | The Second Moon (original, pre-VELA) | none | Work in progress, superseded by the VELA cut (read-only) | branch `claude/zen-mayer-1ts8am` @ `1ab8321`, `videos/archive-002-the-second-moon/` | previews only |
| 002 | **The Second Moon, with VELA** | VELA (The Observer) | **Preview approved; final render in progress** | `videos/archive-002-vela/` | `videos/archive-002-vela/final/archive002_vela_1080x1920.mp4` |
| 003 | — | VELA | **Waiting for the user's topic.** Don't start. | — | — |

## Archive 002 · The Second Moon, with VELA
- **Plan, scenes, science review, polish notes:** [`videos/archive-002-vela/INTEGRATION_PLAN.md`](../videos/archive-002-vela/INTEGRATION_PLAN.md)
- **Approved preview:** `videos/archive-002-vela/previews/archive002_vela_preview_540x960.mp4` (polish pass, commit `ecd5c04`)
- **Narration:** the original ElevenLabs MP3 (55.95 s), unchanged. The episode runs 57.5 s (1,725 frames).
- **Final render settings:**

  | Stage | Settings |
  |---|---|
  | Blender plates | 1080×1920, 30 fps; Cycles CPU, 16 samples, adaptive sampling (threshold 0.02), OIDN denoising; Freestyle ink on VELA and the Index; a separate mist pass for depth haze |
  | Post | numpy/PIL depth haze (`m^1.45 × 0.6`, skipped for space shots) and gentle bloom (threshold 0.74) |
  | Assembly | Remotion `FilmVela`, scale 1 |
  | Encode | H.264 (x264) CRF 17, preset slow, `yuv420p`; AAC 192 kb/s; MP4. Suitable for TikTok and YouTube Shorts. |

  16 samples were chosen with evidence: against 32 samples, the mean pixel difference after denoising was 0.18/255.
- **Verification of the final:** FINAL_VERIFICATION_PENDING
- **Remaining limitations (accepted):**
  - The turtles (s08) are small; they read at 1080 but are not a hero element.
  - The city (s05) is simple low-poly boxes.
  - In s03 the "not to scale" note sits over her hair (not her face) for about 1.5 s.
  - The original coast opening ends on its upward tilt into empty sky for about 0.2 s before the cut.

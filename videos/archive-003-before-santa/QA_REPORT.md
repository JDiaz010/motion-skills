# Archive 003 · Before He Was Santa — preview QA report

**Preview:** `out/preview_540x960.mp4`: 540×960, **24 fps**, 61.0 s (1,464 frames), H.264 limited-range yuv420p, AAC 48 kHz, 11.8 MB. Assembled with the recoverable chunked assembler.
**Contact sheet:** `out/contact_sheet.png` (1 frame per second).
**Status:** awaiting your approval. **The final 1080×1920 render has not been started.**

## Automated checks (`production/qa/qa_episode.py`)
| Check | Result | Detail |
|---|---|---|
| Plates complete (post-processed frames vs cut length) | PASS | 12 shots, all complete |
| No 0-byte or corrupt frames | PASS | none (every frame verified by the render manager) |
| Frame rate consistent (theme / plates / video) | PASS | 24 / 24 / 24 |
| Aspect ratio 9:16 | PASS | 540×960, h264 yuv420p, range=tv |
| Frame count = duration × fps | PASS | 1,464 frames, 61.000 s |
| Audio present and in sync | PASS | AAC 48 kHz, 61.000 s |
| Clean full decode | PASS | no errors |
| Mix peak below −1 dBFS | PASS | peak −8.3 dB, mean −27.2 dB |
| Narration ≥ 10 dB above the bed under speech | PASS | 12.2 dB |
| VELA's face inside the safe area | PASS | all frames (after the fixes below) |

## The checklist from the brief
| Issue | Result |
|---|---|
| Floating feet / ground contact | `ground_vela` measured and corrected each VELA shot. Walking shots use foot-locked root motion. No floating seen on the contact sheet or plates. |
| Clipping / intersections | None seen. The fur collar sits on the cape; the satchel and coat follow the rig. |
| Broken animation | None seen. Walk start/stop, inspect, look-up, Index-to-palm and Index react all play cleanly at 24 fps (actions are authored at 24 fps, so they play at their native speed). |
| Facial framing and lip sync | The face is visible in shots 2, 8, 10 (partial), 15 and the medallion. Lip sync is the approved audio-driven system, and the medallion uses the same cues at 24 fps. |
| Character proportions | Unchanged (locked rig). Only the winter materials and the collar were added, and the master files are untouched. |
| Index proximity | Kept at least 1.4 m from the lens in every shot. It drew close in shot 10 at first; the camera was pulled back. |
| Text overlap and caption safe areas | Captions use face-aware bands. Graphics segments and shot 1 have forced bands. Labels sit inside the TikTok/Shorts safe area. The map note was moved off the caption band. |
| Historical accuracy | See RESEARCH.md: the legend is labelled throughout, the map is illustrative, Myra has no snow, the 1823 poem is named without its disputed author, no brand artwork appears, and 1931 is shown as popularisation. |
| Unreadable labels | None. Kicker labels are 30 px and Garamond lines 38–42 px at 1080 (half that in this preview). |
| Lighting consistency | The moon key matches the visible moon in each set. Myra uses a raking off-screen moon, so the moon isn't shown there at all. |
| Excessive particles | Snow is 45–110 flakes on three depth layers and lighter in interiors; there's none in Myra. |
| Missing assets or frames | None (manifests + QA). |
| Audio clipping and intelligibility | Peak −8.3 dB; the voice is 12.2 dB over the bed; the score sections sit within 5.4 dB of each other. |
| Abrupt transitions | Cuts fall in narration pauses. Dissolves are 0.3–0.8 s; there's an Index iris into Myra and a pouch→gift match dissolve. |
| Aspect ratio | 9:16 PASS |

## Problems found and fixed before delivery
1. **VELA drifted out of frame** in the Myra walk (11 frames) and the canal walk (3 frames). Both were re-framed from the exported face data and re-rendered (150 frames).
2. **The Nast-style drawing ran off the page** at 38–39 s. The ink drawings are now laid out inside the visible, safe part of the page.
3. **The moon collided with the channel title** in shot 1. It was moved to sit behind the chapel spire and re-rendered, and the sleigh now crosses its disc.
4. Earlier, in look development: an opaque moonbeam veil, a hidden window in the sill shots, overexposed windows and page, map polygon edges and clipped labels.

## Remaining limitations (known, minor)
- **Shot 14 (gift):** one tree bulb sits so close to the lens that it reads as a large hexagon for about 1 s.
- **Shot 3 (Myra wide):** the cliff reads a little flat at 540 px; the tomb façades are clearer at 1080.
- **Shot 1:** the sleigh and reindeer are a small silhouette, readable but not detailed.
- **Ambience and SFX** (wind, footsteps, fire, distant bells, sleigh bells) are still synthesised. The **music now uses recorded CC0 instruments** (strings, harp, flute, horn, piano, glockenspiel, chimes, frame drum; VSCO 2 CE + VCSL). Recorded SFX need Freesound access or the Sonniss bundle (docs/INFRASTRUCTURE.md).
- **The narration has no spoken sign-off**, so the end card carries "The Unknown Archive · Archive 003".

## Final render: cost and time estimate
These are measured, not estimated. Representative frames were rendered at 1080×1920 on the cloud's 4-core CPU (`production/render/benchmark.py`; raw data in [`docs/benchmarks/2026-12-01_cloud-cpu-4core_a003.csv`](../../docs/benchmarks/2026-12-01_cloud-cpu-4core_a003.csv)):

| Setting | s/frame (Myra walk · finale · page) | vs 64-sample reference |
|---|---|---|
| 16 samples + adaptive + OIDN (Archive 002 final setting) | 27.2 · 25.8 · 20.2 | PSNR 46–54 dB, mean error ≤ 0.44/255 |
| **8 samples + adaptive + OIDN** | **15.0 · 14.7 · 10.8** | PSNR 43–52 dB, mean error ≤ 0.66/255 (visually identical) |

| Final option | Frames | Cloud CPU time (render + mist + post + assembly) | Cost |
|---|---|---|---|
| 24 fps, 16 samples | 1,133 plate frames | ≈ 7.5 h + ≈ 0.6 h ≈ **8 h** | $0 (session time) |
| **24 fps, 8 samples (recommended)** | 1,133 | ≈ 4.4 h + 0.6 h ≈ **5 h** | $0 |
| 30 fps, 8 samples | ≈ 1,416 | ≈ 5.4 h + 0.7 h ≈ **6 h** (+ rebuild) | $0 |
| Your PC, RX 7700 XT (HIP RT) | 1,133 | **Unmeasured.** Run `tools/windows/archive.ps1 bench`; GPU Cycles is usually several times faster than this 4-core CPU | electricity only |

Renders are resumable per frame (render manager) and assembly per chunk, so a cloud interruption only delays the work.

## Questions for your approval
1. Approve the preview as is, or list changes by shot number (see the storyboard in INTEGRATION_PLAN.md).
2. **Final frame rate:** keep **24 fps** (this preview, cinematic, about 20% fewer frames to render) or use the series' **30 fps** (matches Archive 002; needs a rebuild of every shot)?
3. **Where to render the final:** in the cloud (CPU), or on your PC with the GPU once `setup.ps1` has run?
4. Keep the synthesised ambience for now, or wait for recorded SFX (Freesound account or Sonniss bundle)?

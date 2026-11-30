# VELA × Archive 002 — cinematic proof-of-concept (vertical 9:16)

A 14.7-second test of VELA as the host of **Archive 002 · The Second Moon**, using the episode's **real narration** (opening lines, 0–14.4 s) and its visual direction. The Archive 002 episode files are **not modified or rebuilt**. They live on their own branch and were only read: the narration, word timings, fonts, grain and the caption component were copied here.

> *"Imagine looking up tonight and seeing not one, but two moons. It would be beautiful, but our planet might never be the same. The moon's gravity already influences Earth's oceans, creating tides."*

| Beat | Narration | Picture |
|---|---|---|
| 0–5.2 s | Imagine … two moons | VELA (Observer coat) walks toward a low tracking camera while narrating (curious). On "two moons" she glances up and the camera tilts to two moons in the night sky |
| 5.2–9.8 s | It would be beautiful … never be the same | She stops and turns toward the planetary simulation (cautious delivery). The camera arcs to an over-the-shoulder |
| 9.8–14.7 s | The moon's gravity … creating tides | She presents (analytical). The Index flies to the simulation, scans Earth, lights her insignia, and projects the tide visualization (tidal bulge and gravity lines toward the Moon). The camera pushes in slowly |

## Pipeline
- **Blender** (`build_poc.py`):
  - Opens `characters/vela/vela_v3.blend` read-only and builds:
    - the night environment and sky moons
    - the simulation: a faceted Earth with atmosphere and clouds, both moons on orbit rings, and a projection dais
    - the Index-bound tide hologram
    - lights and a cinematic camera
  - Performance: `vela_perform.perform()` builds lip sync from the **actual narration audio** plus word timings, with tone-based head, brow, eye and blink layers. The presenting arms are keyed to key words.
  - Root travel is foot-locked, and the coat, cape and satchel secondary motion is baked.
- **Atmosphere** (`post.py`): depth haze from a mist pass plus bloom.
- **Motion Skills / Remotion** (`overlay/`): Archive 002's caption system (gold keywords), diagram labels pinned to 3D positions exported from Blender (`labels.json`), channel chrome, grain, vignette and audio.
- Run everything with `./make_poc.sh`. The preview renders at 540×960, 24 fps.

## Status
**Approved** as the artistic direction for Archive 002 (with a cinematic polish pass, now applied in `videos/archive-002-vela/`). This proof-of-concept is kept as a reference. `videos/archive-002-vela/blender/shots.py` imports its environment builders from `build_poc.py`, so don't break `build_poc.py`'s functions.

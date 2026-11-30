# Archive 002 · The Second Moon — VELA integration plan

**Working copy:** `videos/archive-002-vela/` on branch `claude/magical-brahmagupta-r19qev`.
The original episode on `claude/zen-mayer-1ts8am` (`videos/archive-002-the-second-moon/`) is **not modified**. It was copied here, and its `Film` composition still renders unchanged. The new cut is a separate composition, `FilmVela`.

**Preserved unchanged:**
- the script and the ElevenLabs narration (`public/narration.mp3`, 55.95 s), and the word timings (`src/data/words.json`)
- branding: the Cinzel and Montserrat type, the midnight-blue and antique-gold palette (crimson reserved for danger), the gold hairline frame, grain and vignette
- the strongest existing visuals: the **Coast** opening reveal, the **Orbits** tide diagram, and the **Coast `bright`** and **`end`** modes, which were built but not yet used

## Timing
- **Final format:** **1080 × 1920 at 30 fps**, 57.5 s (1725 frames), the same as the original `theme.ts`.
- **Blender:** shots render at 30 fps. VELA's actions were authored at 24 fps, so they play through the NLA at ×1.25 length (`vela_motion.build_nla(time_scale=1.25)`), which keeps real-time speed. Root motion, secondary motion and lip sync are all computed per 30-fps frame.
- **Cuts and audio:** every cut is placed on narration seconds from `words.json`. Remotion reads the plates as frame sequences at the same 30 fps, so there's no resampling.
- **Preview:** 360 × 640 (Blender plates and `--scale=1/3`). The final render only changes `RES=1080x1920` and the scale.

## Scene by scene
| # | Time (s) | Narration | Treatment | Source | Shot type |
|---|---|---|---|---|---|
| 1 | 0.00–5.40 | Imagine looking up tonight and seeing not one, but **two moons**. | Original coast reveal: clouds part on "two". VELA narrates off-screen; her medallion identifies the voice | Remotion `Coast open` (original) | Wide |
| 2 | 5.40–9.84 | It would be beautiful, but our planet might never be the same. | **VELA introduced.** She walks toward camera, glances up at the two moons on "beautiful", then turns to camera (curious → cautious) | Blender `s02_beautiful` | Medium |
| 3 | 9.84–14.16 | The moon's gravity already influences Earth's oceans, creating **tides**. | Presenter frame: VELA faces camera with the planetary simulation floating above and behind her shoulder, glancing up at it as she explains. **The Index** flies up, scans, lights her insignia and projects the tidal bulges, labelled on both sides of Earth | Blender `s03_gravity` + Remotion labels | Medium / B-roll |
| 4 | 14.16–21.00 | Add a **second moon**, and those gravitational forces could sometimes **align**, producing even **higher tides**. | Original top-down tide diagram: Moon II arrives and the forces align. VELA off-screen | Remotion `Orbits` (original) | Scientific B-roll |
| 5 | 21.00–25.32 | Coastal cities could face greater **flooding**, depending on the new moon's **size** and **orbit**. | Night city on the coast: the sea rises into the streets. VELA watches from a bluff in the foreground | Blender `s05_flood` | Wide |
| 6 | 25.32–26.96 | Nights could become **brighter**. | Original coast in `bright` mode: a lateral move across the moonlit sea | Remotion `Coast bright` (original) | Wide |
| 7 | 26.96–29.33 | **Eclipses** might become more frequent. | Moon II slides across the Sun and the corona flares | Blender `s07_eclipse` | Cinematic B-roll |
| 8 | 29.33–32.28 | Even the behavior of **nocturnal animals** could change. | Sea-turtle hatchlings crawl toward the moonlit sea. VELA crouches to observe while the Index rides low beside her | Blender `s08_turtles` | Wide / medium |
| 9 | 32.28–35.80 | But the biggest **danger** might lie in space itself. | VELA looks up, then to camera (cautious). Slow push to a **close-up**. The Index's holographic transition carries us into space | Blender `s09_danger` | Medium → close-up |
| 10 | 35.80–40.30 | If their orbits became **unstable**, one moon could be sent **escaping** into space, | Orbit rings wobble, and Moon II spirals out and escapes. Crimson labels | Blender `s10a_escape` + Remotion labels | Scientific B-roll |
| 10b | 40.30–42.52 | …or the two could **collide**. | Alternate outcome after a short dissolve: the moons converge and collide (crimson flash, debris) | Blender `s10b_collide` | Scientific B-roll |
| 11 | 42.52–46.92 | A **stable second moon** could give humanity an **extraordinary** night sky. | VELA walks a ridge under the two moons as the camera cranes up into the sky (expressive) | Blender `s11_stable` | Wide |
| 12 | 46.92–50.08 | An **unstable** one could spell **disaster**. | Crimson debris streaks across the sky; VELA looks up and recoils | Blender `s12_disaster` | Medium-wide |
| 13 | 50.08–52.40 | Would you want to live beneath **two moons**? | VELA asks the camera directly (expressive) | Blender `s13_question` | **Close-up** |
| 14 | 52.40–57.50 | The Unknown Archive, archive 002. | Original coast `end` pull-back plus the Archive end card | Remotion `Coast end` (original) + end card | Wide |

**Shot mix** (target 40 / 30 / 20 / 10):
- wide: about 24 s (≈42%)
- medium presenter: about 13 s (≈23%)
- scientific / cinematic B-roll: about 16 s (≈28%)
- close-up: about 4 s (≈7%)

VELA appears in 8 of 14 scenes. She walks, presents, observes, crouches, reacts, or stays off-screen while narrating (scenes 1, 4, 6, 7, 10 and 14). No stretch of VELA on camera runs longer than about 8 s, which follows the `talking-head-b-roll` guideline.

## Captions and safe areas
- I kept Archive 002's caption system: Montserrat 900, gold keywords and the word-synced reveal. Its position is now **per frame**: Blender exports VELA's face position for every frame (`src/data/plates/*.json`), and the caption moves from its central band (y 1190) to an upper or lower band whenever her face or a labelled visualisation would be covered.
- Title-safe areas follow `shot-composition`: top 12–14% and bottom 18–20% of the 9:16 frame.
- **VELA medallion:** the original top-left medallion showed a generic narrator bust. It now shows VELA, and only while she narrates off-screen, so the voice always has a face.

## Scientific accuracy review
| Claim / visual | Verdict | Notes / changes |
|---|---|---|
| "The moon's gravity already influences Earth's oceans, creating tides." | ✅ Accurate | Tides come from the *difference* in the Moon's pull across Earth (the tidal force falls off with distance³), which raises **two** bulges, one facing the Moon and one on the far side. Scene 3 now labels both bulges (the proof-of-concept labelled only the near one). The original diagram already shows both and notes "The Sun's gravity also raises tides". |
| "Add a second moon … forces could sometimes align, producing even higher tides." | ✅ Accurate | The same effect as spring tides when the Sun and Moon line up. The size of the extra tide depends on the second moon's mass and distance (∝ M/d³), which the next line acknowledges ("depending on the new moon's size and orbit"). |
| "Coastal cities could face greater flooding…" | ✅ Plausible | Hedged with "could" and "depending on…". The visual shows a moderate rise, not a tsunami. |
| "Nights could become brighter." | ✅ | More reflected sunlight, depending on the moon's size, albedo and phase. |
| "Eclipses might become more frequent." | ✅ | More bodies to cross the Sun or enter Earth's shadow. Nuance: a smaller or more distant moon would give annular or partial eclipses rather than total ones. The visual stays illustrative and doesn't claim a total eclipse. |
| "Even the behavior of nocturnal animals could change." | ✅ | Many species key on moonlight: hatchling sea turtles head for the brightest horizon, and coral spawning and predator–prey activity track the lunar cycle. Turtles were chosen because the cue is well documented. |
| "One moon could be sent escaping into space, or the two could collide." | ✅ | Gravitational interactions between two massive moons can lead to ejection or collision (n-body instability). Both outcomes are shown as alternatives, separated by a dissolve. |
| Diagram scale | ⚠️ Labelled | Sizes and distances are not to scale. "ILLUSTRATIVE DIAGRAM · NOT TO SCALE" stays on every diagram. |
| Tidal bulge orientation | ℹ️ Simplified | In reality Earth's rotation carries the bulge slightly ahead of the Moon. Omitted for clarity, which is standard in introductory explainers. |

## Motion Skills: why they were unavailable, and what helps
- **Why:** this repository is the public **index** of the skill packs, and the packs themselves live in separate `iart-ai/*` repositories. Nothing had installed them into this cloud container (no `npx skills add …`), so this session never loaded them. The packs are reachable from here (`git ls-remote` works for all of them). Archive 002 itself was clearly built with them: `theme.ts` cites `motion-art-direction`.
- **Read for this pass, without replacing any working system:**
  - `motion-design-skills/shot-composition`: 9:16 safe areas, rule of thirds, one camera move per shot. Applied to all Blender cameras and to caption placement.
  - `motion-design-skills/beat-sync-editing`: premium pacing (long holds, hard cuts, occasional dissolves) and cutting on action. Applied in the edit table.
  - `tiktok-video-skills/caption-animation`: caption size, band and safe areas. Consistent with Archive 002's existing captions.
  - `b-roll-skills/talking-head-b-roll`: no host stretch longer than ~8 s, and graphic stretches of 3–8 s. Applied to the scene plan.
  - `youtube-video-skills/youtube-intro-outro`: the end card.
- **To install for future episodes** (optional): `npx skills add iart-ai/motion-design-skills iart-ai/tiktok-video-skills iart-ai/b-roll-skills`. A cloud environment setup script can do this so every session has them.

## Lip sync
The custom audio-driven lip sync (`characters/vela/vela_lipsync.py`) produces acceptable results on this narration, so it stays the production path. **Rhubarb Lip Sync is an optional future replacement**: its JSON output plugs in through `load_rhubarb_json()` without any other change. It couldn't run here because executing downloaded binaries is blocked in this environment.

## Render plan
1. Low-res preview (this pass): Blender plates at 360×640 (10 samples) plus Remotion `FilmVela` at scale 0.5 (540×960), with the full narration.
2. After approval: `RES=1080x1920 python blender/shots.py build all && … render all`, then a full-scale Remotion render (`--scale=1`). This changes only resolution and samples; timing is identical.

## Polish pass (applied in this preview)
- **Facial light:** a soft camera-side key tracks VELA's head (`Face_Soft`), so expressions and glasses read in the night scenes. Moonlight rims her from behind, and the Index adds a cyan rim (26 W).
- **The Index stays off the lens:** a `LIMIT_DISTANCE` constraint keeps it at least 1.4 m from the camera in every shot.
- **Depth and atmospheric perspective:** two jagged ridge rings at 140–260 m, plus haze from a depth pass that grows with distance.
- **Gentler bloom:** it starts at 74% luminance with lower strength, so the moons and holograms glow without washing out detail.
- **Ink lines:** only on VELA and the Index. The environment stays flat-shaded, like the original Archive 002 three.js scenes.
- **Performance layers:** narration layers (eyes, brows, head) now hold their last value past their final key, instead of releasing mid-shot.

## Cinematic polish pass 2 (after creative approval, commit `ecd5c04`)
- **Facial visibility:** the face key is ×1.35 brighter with a wider, softer spot, plus a cool back rim (`polish.add_rim`). The night palette is unchanged.
- **Depth:** mid-ground boulders and basalt shards, a near ridge ring at about 78 m, the play area flattened so her feet touch the ground, and a steeper haze curve so near subjects keep contrast.
- **Flooding (s05):** a seawall with a gold "TODAY'S HIGH TIDE" mark (labelled) and promenade lamps. The water starts below the mark, crosses it on "flooding" and tops the wall by about 15 cm into the streets. That's a modest rise, consistent with "could face greater flooding".
- **Moons:** maria and crater facets on every moon, and both sky moons lit from one sun direction, so their terminators match.
- **Mobile readability:** labels at 34–38 px on backing pills. The original tide diagram is used through `OrbitsVela` (a copy with ×1.35 labels).
- **Safe areas:** captions, chrome, labels and notes all sit inside TikTok ∩ YouTube Shorts (top 210, bottom 440, left 60, right 170), verified with the `FilmVelaSafeCheck` stills.
- **QA:** `production/qa/qa_shots.py` measured the grounding gap (now ≤ 1 cm in standing shots), the Index-to-lens distance (≥ 1.5 m) and face safe-area samples (0 outside). I also reviewed every cut ±0.15 s, and removed the double labels during the scene 3 → tide-diagram dissolve.

## Status
**Final, delivered and frozen** (2026-11-30). The polished preview was approved, and the final is `final/archive002_vela_1080x1920.mp4` (1080×1920, 30 fps, 57.5 s, H.264 and AAC). The render settings, verification and accepted limitations are in [`../../docs/EPISODE_REGISTRY.md`](../../docs/EPISODE_REGISTRY.md).

# Archive 003 · Before He Was Santa — integration plan

Creative plan for the episode. The build instructions are in [README.md](README.md), the fact base in [RESEARCH.md](RESEARCH.md), and the series rules in [`docs/SERIES_BIBLE.md`](../../docs/SERIES_BIBLE.md).

- **Narration:** ElevenLabs ("Jessica – Playful Bright Warm", eleven v4), 58.04 s, used as delivered (no speed change, no regeneration). Word timings come from faster-whisper `medium.en` (`src/data/words.json`).
- **Format:** 1080×1920. The preview runs at **24 fps** (as requested); the final frame rate is decided at approval (see QA_REPORT.md).
- **Episode length:** 61.0 s (narration plus the end-card hold).
- **Host:** VELA in the **winter Observer** variation (see [`characters/vela/vela_wardrobe.py`](../../characters/vela/vela_wardrobe.py)).

## Narration structure and emotional progression
| Sentence (s) | Text | Beat | Tone (VELA) | Music |
|---|---|---|---|---|
| 0.00–3.86 | What if I told you that Santa Claus was once a real person? | Hook, wonder | curious | Archive motif in minor (F♮), pad, wind, sleigh bells |
| 4.46–8.80 | Before the flying reindeer, the red suit, and the North Pole, there was Nicholas. | Unmasking | curious | Motif rises; sparkle; bell on "Nicholas" |
| 9.54–16.90 | Nearly 1,700 years ago, in the ancient city of Myra, in what is now Turkey, lived a bishop known for his generosity. | History | respectful | Drone, plucked lyre (D phrygian/dorian), crickets |
| 17.56–24.94 | According to legend, he secretly delivered gold… He wanted nothing in return. | Legend, intimacy | (off-screen) | Low pad, footsteps, toss and coins; first F♯ on "nothing in return" |
| 25.70–31.06 | Centuries passed… The Dutch called him Sinterklaas. | Journey | curious | Dm–B♭–F–C ostinato; carillon |
| 31.60–39.86 | When these traditions reached America, poems and illustrations gave him… his familiar appearance. | Magic | analytical | Sleigh bells, rising D-major arpeggio, quill scratches, shimmer |
| 40.36–47.42 | And no, Coca-Cola didn't invent Santa Claus. Its advertisements simply helped popularize the image… | Myth-busting | (off-screen) | Light plucked staccato, stamp, ticks |
| 47.94–57.60 | Beneath centuries of folklore… the kindness of giving without expecting anything in return. | Emotional resolution | expressive | D–Bm–G–A, motif in D major, fire; motif resolves on D6 |

## Storyboard and shot manifest (timestamped)
Cuts fall in the narration's pauses. A **D** marks a dissolve (seconds, starting before t0). Blender plates are listed in `blender/shots.py`; Remotion overlays are in `src/a003/overlays.tsx`; the edit is `src/vela/edit.tsx`.

| # | t0–t1 (s) | Source | Shot type / camera | Content | VELA | Overlays |
|---|---|---|---|---|---|---|
| 1 | 0.00–4.20 | `s01_village` | Wide establishing; slow crane-down push, tilt up | A snowy village lane at night: warm windows, lanterns, a chapel spire before the moon. VELA walks up the lane, stops and looks up. | walk start → walk → stop → look up | Sleigh and eight reindeer silhouette crossing the moon; snowfall |
| 2 | 4.20–9.25 | `s02_unmask` | Medium; slow arc | VELA under a lantern; the Index rises to her palm and projects Santa. The reindeer fly off, the red drains away and the North Pole fades, each on its word. A scan resolves a faceless 4th-century bishop. | Index to palm, presents, looks at the hologram then at camera | Hologram; label "SAINT NICHOLAS OF MYRA · bishop · 4th century AD"; light snow |
| 3 | 9.25–13.20 | `s03_myra_wide` | Wide establishing reconstruction; drifting descent | Myra at night: the rock-cut tomb cliff, the theatre, a limestone town with terracotta roofs, cypresses and olives, lamplight | — (medallion) | **Index iris** transition from the hologram; label "MYRA · LYCIA · 4th century AD · ILLUSTRATIVE RECONSTRUCTION" |
| 4 | 13.20–17.25 | `s04_myra_walk` | Tracking, three-quarter rear; foreground olive parallax | VELA walks up the street toward the basilica, glancing up at the tombs | walk with walking gestures | Label "MYRA · today Demre, Türkiye" |
| 5 | 17.25–23.15 | `s05_legend` | Low over-the-shoulder push (D 0.5) | **Stylized reenactment**: a faceless cloaked figure crosses the moonlit alley and tosses a pouch of gold through an open window on "delivered gold", then leaves into the dark | — | Persistent tag "LEGEND · STYLIZED RECONSTRUCTION" |
| 6 | 23.15–25.45 | `s06_sill` | Close-up, slow push | Inside: the pouch on the sill, coins spilled, an oil-lamp glint, moonlit roofs beyond | — | Legend tag continues |
| 7 | 25.45–29.30 | Remotion `MapScene` 1 | Graphic; slow pan and zoom into the Low Countries (D 0.4) | Myra → Bari (relics, 1087) → arcs across Europe → Low Countries | — | "HIS FEAST SPREADS · Saint Nicholas' Day · 6 December"; "ILLUSTRATIVE MAP · NOT TO SCALE" |
| 8 | 29.30–31.50 | `s08_canal` | Side tracking across a canal (D 0.35) | 17th-century Dutch canal at night: stepped, bell and neck gables, warm windows, lanterns, light snow; VELA walks along the quay | walk | Label "NETHERLANDS · 1600s · Sinterklaas"; light snow |
| 9 | 31.50–33.50 | Remotion `MapScene` 2 | Graphic; pan west across the Atlantic and zoom to New York (D 0.35) | Netherlands → New York, "early 1800s" | — | — |
| 10 | 33.50–36.40 | `s10_book` | Over-the-shoulder (D 0.4) | VELA leans over an 1820s book by candlelight (inspect); ink reindeer and the sleigh lift off the page and fly up out of frame | inspect | Label "NEW YORK · 1820s · poems give him a sleigh and reindeer" |
| 11 | 36.40–40.20 | `s11_page` | Close, near top-down | The open page: the 1823 sleigh draws itself, then a Nast-style figure is drawn and takes on red | — | Labels "1823 · A Visit from St. Nicholas" → "1863 · THOMAS NAST · Harper's Weekly" |
| 12 | 40.20–47.68 | Remotion `TimelineScene` | Graphic (D 0.4) | Myth card "Coca-Cola invented Santa Claus" stamped **FALSE** on "didn't"; then the timeline c. 300s → 1087 → 1600s → 1821–23 → 1863 → c. 1900 → **1931** (highlighted on "popularize") | — | "popularized — not invented" |
| 13 | 47.68–50.90 | `s12_pouch` | Close-up, slow push (D 0.6) | The ancient pouch on the sill, centred (match-cut source) | — | — |
| 14 | 50.90–54.10 | `s13_gift` | Close-up, slow pull back (D 0.8, **match cut**) | A modern gift with a gold ribbon, in the same place and size as the pouch, by the lit tree and fire | — | — |
| 15 | 54.10–61.00 | `s14_finale` | Medium to wide; pull back and rise (D 0.5) | The warmer lane with its lit tree; VELA faces us, the Index reacts and lights her insignia; the archive closes | expressive, Index react, insignia | Warm snowfall; **end card** from 57.9 s ("THE UNKNOWN ARCHIVE · ARCHIVE 003 · BEFORE HE WAS SANTA") |

### Shot mix
| Kind | Shots | Time (s) | Share |
|---|---|---|---|
| Wide environmental | 1, 3, 8, 15 | 4.2 + 3.95 + 2.2 + 6.9 = 17.25 | 28% |
| Medium presenter / over-the-shoulder | 2, 4, 10 | 5.05 + 4.05 + 2.9 = 12.0 | 20% |
| Historical B-roll and graphics | 5, 7, 9, 11, 12 | 5.9 + 3.85 + 2.0 + 3.8 + 7.48 = 23.03 | 38% |
| Close-up (object) | 6, 13, 14 | 2.3 + 3.22 + 3.2 = 8.72 | 14% |

VELA is on screen in shots 1, 2, 4, 8, 10 and 15 (the longest run is shot 15, at 6.9 s, under the 8 s guideline). Graphics stretches run 2.0–7.5 s. The B-roll share is above the series guideline of 20%, a deliberate choice for a history episode, with 4 of its 5 segments built on Archive interfaces (map, timeline, page) rather than stock imagery.

### Transitions
- Hard cuts within a location (1→2, 3→4, 5→6, 10→11).
- Dissolves of 0.35–0.8 s for changes of time or place.
- An **Index iris** for the jump between worlds (village → ancient Myra).
- A **match dissolve** pouch → gift (12→13): same screen position, same scale.

## Environment and asset inventory
| Asset | Where | New / reused | Notes |
|---|---|---|---|
| VELA rig, actions, face, lip sync | `characters/vela/vela_v3.blend` + scripts | Reused (locked) | Not modified |
| **Winter Observer** variation | `characters/vela/vela_wardrobe.py` | **New, reusable** | Material copies (midnight coat, crimson lining, antique-gold trim) + a faceted fur collar; applied at build time; turnaround check in `characters/vela/previews/winter/` |
| World kit: sky, moon, ground, lights | `production/blender/worldkit.py` | **New, reusable** | `sky`, `moon`, `ground(snow|sand|paving|cobble|grass)`, `light_rig`, `sun`/`point`/`area`, `index_light` |
| Winter village (cottages, pines, lanterns, chapel, Christmas tree) | worldkit `house`, `pine`, `lantern`, `xmas_tree` + `village()` in shots.py | New | Shots 1, 2, 15 |
| Roman-Lycian Myra (rock-cut tomb cliff, theatre, basilica, limestone houses, cypress, olive) | worldkit `rock_tomb_cliff`, `theatre`, `basilica`, `med_house`, `cypress`, `olive_tree` + `myra()` | New | Shots 3–6, 13; no snow, per RESEARCH.md |
| Legend set (alley, window wall, faceless cloaked figure, pouch, coins) | worldkit `window_wall`, `cloaked_figure`, `pouch`, `coins` | New | Shots 5, 6, 13 |
| 17th-century Dutch canal (stepped, bell and neck gables, quays, brick bridge) | worldkit `canal_house`, `canal`, `arch_bridge` | New | Shot 8 |
| 1820s study (desk, open book, candle, bookcase, inkwell, quill) | worldkit `desk`, `open_book`, `candle` + `study()` | New | Shots 10, 11 |
| Modern living room (gift boxes, tree with lights, fire) | worldkit `gift_box`, `xmas_tree` | New | Shot 14 |
| Archive overlays: snow, sleigh crossing, Index hologram, iris, map, timeline, ink drawings, labels | `src/a003/overlays.tsx`, `shapes.tsx`, `mapdata.ts` | **New, reusable patterns** | All original drawings; no external artwork |
| Score, ambience, SFX | `production/audio/synth.py` (kit) + `audio/score.py` (cues) | **New, reusable** | Synthesised in code; no licensed or copyrighted audio |
| Narrator medallion (winter) | `production/blender/medallion.py` with `VELA_WARDROBE=winter_observer` | Kit extended | |

## Science and history review
See [RESEARCH.md](RESEARCH.md) for every claim, its verdict (documented / tradition / legend / myth) and sources. On screen:
- the legend is labelled throughout
- Myra is Mediterranean (no snow)
- the map is marked illustrative
- the poem is named without naming a disputed author
- no brand artwork appears
- the timeline places 1931 last, as a popularisation

## Polish notes (preview pass)
- Look development iterated each set before rendering. Fixed issues:
  - VELA off-frame in the tracking shots (narrow horizontal field of view at 9:16)
  - an opaque moonbeam veil
  - an interior plane blocking the sill shots
  - overexposed windows and pages
  - the moon colliding with the chrome title
  - the map's polygon edges and clipped labels
- Live renders are reviewed in [QA_REPORT.md](QA_REPORT.md).

## Status
**Preview delivered** (`previews/archive003_preview_540x960_24fps.mp4`, contact sheet, environment stills; QA in QA_REPORT.md). The score v2 uses recorded CC0 instruments. The final 1080×1920 render is **not started** and is waiting for the user's explicit approval.

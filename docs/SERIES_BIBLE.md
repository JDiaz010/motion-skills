# The Unknown Archive — series bible (creative)

The creative identity of the series. Technical how-to lives in [PRODUCTION_HANDOFF.md](PRODUCTION_HANDOFF.md) and [EPISODE_TEMPLATE.md](EPISODE_TEMPLATE.md). Reusable assets are catalogued in [ASSET_LIBRARY.md](ASSET_LIBRARY.md).

## The show
- **Premise:** short vertical explainers (about 45–75 s) about hypothetical scenarios, mysteries, history and science. Each opens a "file" in **The Unknown Archive**.
- **Promise to the viewer:** a striking "what if" hook, a clear scientific explanation, the consequences, a question for the viewer, then the sign-off "The Unknown Archive, archive 00N."
- **Tone:** curious, intelligent, calm, approachable. Never sensational. The science is accurate, and hedged where it's uncertain ("could", "might", "depending on…").

## Host: VELA (locked design)
- **Design:** low-poly 2.5D. The locked source is the reference sheets in [`characters/archivist/`](../characters/archivist/) (turnaround and performance). **Never redesign her.**
- **Design lock (summary of the sheets; the sheets win):**
  - Low-poly, flat-shaded 2.5D with an ink outline (`#1A1424`). About 1.79 m tall (5.4 heads).
  - Flat face plane, flat-card eyes with a highlight, wedge brows and nose, a card mouth, and **8-sided brass glasses**.
  - A chunky dark plum bob with blunt, twice-notched bangs, and a teal-cyan streak over her LEFT brow.
  - Palette: skin `#B87A58`, hair `#2B1F35`, streak `#38B7B0`, jacket teal `#1F5D66` / shadow `#163F47`, mustard `#E2A93B`, cream `#EFE3CC`, trousers `#2E3142`, boots `#7B4A2C`, leather `#8A5232`, brass `#C9A24B`.
- **Who she is:** the Archive's documentary host. She exists *inside* the worlds she explains: she walks through them, stops to explain, inspects objects, observes events, and sometimes narrates off-screen.
- **Personality by subject:** her identity stays constant; only the intensity shifts.

  | Subject | Tone |
  |---|---|
  | Discoveries | curious |
  | Scientific explanations | analytical |
  | Tragic history | respectful |
  | Mysteries | cautious |
  | Hypotheticals | expressive |

- **Outfits (both approved and locked):**
  - **The Archivist** (default): teal hip-length field jacket with a stand collar open to a cream V, brass buttons, mustard belt and cuffs, the cyan hexagon Archive pin, a diamond sigil on the back, and a leather strap and satchel.
  - **The Observer** (Archive 002): long charcoal coat (`#2B2D35`) below the knee with a deep-teal lining, gold trim and belt, a short shoulder cape, and a high collar that leaves the face visible. Cyan is restrained to the pin, the belt-clasp gem and the back-sigil gem. The satchel is worn higher.
  - Planned but not built: The Expedition, The Astral (spacesuit) and The Projection (holographic). Build them only when an episode needs one.
- **The Index:** her floating cyan octahedral companion and the Archive's interface. It follows her, scans, identifies, projects diagrams and holograms, guides scene transitions, triggers outfit changes, and lights her insignia when activated.

## Visual identity
- **Format:** 1080×1920 at 30 fps.
- **Style:** low-poly, flat-shaded and faceted. Ink outlines on VELA and the Index only; environments stay flat-shaded.
- **Palette:**

  | Name | Hex |
  |---|---|
  | night0 | `#04070f` |
  | night1 | `#0a1428` |
  | night2 | `#13274a` |
  | horizon | `#24406b` |
  | Antique gold (keywords, trims, diagram accents) | `#e3a947` |
  | Cream text | `#f3e7cc` |
  | Archive Cyan (Index, holograms, insignia) | `#4fe3d6` |
  | Ivory Moon | `#efe6cf` |
  | Blue-silver Moon II | `#a9bfdc` |
  | **Crimson, for danger only** | `#b8322a` / `#e0503c` |
  | Festive crimson (Christmas/winter episodes only, as a muted accent) | `#a3262c` |
  | Winter set (Archive 003) | frost `#bfe3f2` · snow `#f4f1e8` · hearth `#ffb35c` |

- **Type:** Cinzel for titles and the end card; Montserrat 900 for captions and 600 for labels; **EB Garamond italic** for historical place and date lines, quotes and legend notes.
- **History labels:** minimal, in the form of a gold Montserrat kicker ("MYRA · LYCIA") plus a Garamond line ("4th century AD"). Reconstructions say "ILLUSTRATIVE RECONSTRUCTION"; legends carry a persistent "LEGEND · STYLIZED RECONSTRUCTION" tag; maps say "ILLUSTRATIVE MAP · NOT TO SCALE".
- **Chrome:** grain, vignette, gold hairline frame, and the channel lockup top-left ("THE UNKNOWN ARCHIVE / ARCHIVE 00N · TITLE / HOST · VELA"). VELA's medallion appears only when she narrates off-screen.
- **Captions:** word-synced, uppercase, 1–4 words per page, keywords in gold. Never over her face or a labelled diagram.
- **Diagrams:** labels at 34 px or larger on dark pills. Always include "ILLUSTRATIVE DIAGRAM · NOT TO SCALE" where proportions are simplified. A label that follows a moving object fades out before it crosses other text.
- **Lighting:** night is the house mood: moonlight rim, a soft camera-side face key, and cyan rim light from the Index. Depth comes from layered ridges and atmospheric haze.

## Covers and thumbnails
- **Layout (9:16):** the kicker "THE UNKNOWN ARCHIVE · ARCHIVE 00N" (Montserrat 600, gold, tracked) above a small gold rule with a diamond; the title in Cinzel (cream, with the key word larger in gold); and a one-line hook question in EB Garamond italic (cream). The art follows below, with the gold hairline frame, vignette and grain.
- **Art:** VELA *in* the episode's world, in its outfit, reacting to the subject (Archive 002: looking up at the two moons). Her face is visible and lit; the subject is large and luminous; the sky is the night palette with sparse stars.
- **Must survive the 3:4 grid crop** (TikTok profile view), with type inside the safe area.

## Motion and editing language
- Calm and premium with no overshoot. Easing comes from `theme.ts` (`easeIO`, `easeOut`).
- One camera move per shot. Prefer hard cuts; use dissolves of 0.25–0.5 s for place or time changes, and the Index's holographic transition for jumps between worlds (for example the cyan **iris** from the Index point, used in Archive 003). Use **match cuts** between periods (Archive 003: the ancient pouch dissolves into a modern gift at the same screen position).
- **Shot mix guideline:** about 40% wide environmental, 30% medium presenter, 20% scientific or cinematic B-roll, 10% facial close-up. Don't keep VELA on screen for more than about 8 s in a row. Graphics stretches run 3–8 s.
- **Gestures and expression:** restrained, conversational and non-repetitive. Hold natural pauses. Lip sync stays modest, with full-open mouth shapes only on stressed, loud vowels.

## Music and sound
- Original or properly licensed only, never commercial music or clips. The default is the synthesised score kit.
- Restrained and instrumental. Narration always stays on top (≥ 10 dB under the voice).
- A recurring **archive motif** (A–D–E–F) whose colour follows the episode's emotional arc: minor (F♮) for mystery, major (F♯) for resolution.
- Sound effects support visible events only (sleigh bells under the sleigh, coins when gold lands, a stamp on "FALSE"), with ambience at low level.

## Narration
- Each episode uses its existing **ElevenLabs** narration with whisper word timings; the script is final once narrated.
- Cuts, reveals and gestures are timed to the narration seconds. Reveals lead the word they illustrate by about 6 frames.

## Science standards
- Verify every claim. Record the review in the episode's `INTEGRATION_PLAN.md`.
- Show mechanisms correctly. For example, tides form **two** bulges, on the near and far side of Earth.
- Show modest, hedged effects modestly. Flooding is a rise of tens of centimetres, not a tsunami.
- Mark simplifications on screen ("not to scale").
- **History:** distinguish documented history, tradition, legend and myth (each episode's `RESEARCH.md`). Show legends as labelled stylised reenactments with faceless figures. Never use generic stand-in settings (ancient Myra is not a snowy medieval village). Show no brand logos or advertising artwork.

## Safe areas (TikTok ∩ YouTube Shorts)
All text, faces, logos and diagram labels stay inside **top 210 · bottom 440 · left 60 · right 170 px** of 1080×1920. The component constant is `SAFE` in the episode's `src/vela/Labels.tsx`.

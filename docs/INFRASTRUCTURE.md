# Production infrastructure — hybrid cloud / local plan

The owner document for **how production runs**: where code, assets and frames live, how rendering is done and recovered, the tools we adopt, and the plan for the Windows render PC. Workflows that already exist are in [PRODUCTION_HANDOFF.md](PRODUCTION_HANDOFF.md) §7; asset provenance is in [ASSET_LIBRARY.md](ASSET_LIBRARY.md) and `assets/manifest.json`.

Written during Archive 003 (December 2026). **Nothing here changes Archive 003's approved direction.** Items marked *needs you* wait for your PC, a credential, a permission or a payment.

---

## 0. Decisions needed from you (in priority order)
1. **The GitHub repository is public.** `JDiaz010/motion-skills` currently has `visibility: public` (218 MB), so the narration MP3s, VELA's files and all episode work are publicly readable. The `master` branch hosts the public Motion Skills index, which may be why. Options:
   - (a) Make the repository private: GitHub → Settings → General → Danger Zone → Change visibility. This also hides the index.
   - (b) Recommended: create a new **private** repository for production (for example `JDiaz010/unknown-archive`), push the production branches there, and keep `motion-skills` as the public index.

   I haven't changed anything; this is your call.
2. **Allow asset hosts for the cloud environment** (optional; otherwise your PC downloads assets): `api.polyhaven.com`, `dl.polyhaven.org`, `ambientcg.com`, `kenney.nl`, `freesound.org`, `download.blender.org`. All are blocked today; only GitHub is reachable.
3. **A Freesound account and API app** (free) if you want recorded environmental SFX from Freesound. Original-quality downloads need an OAuth2 login.
4. **Optional backup storage**: a Cloudflare R2 bucket (10 GB free, no egress fees) or Backblaze B2 (10 GB free, $6.95/TB-month). Not required to start.
5. **Remotion licence check**: Remotion is free for individuals and teams of up to 3 people, commercial use included. A larger organisation needs a Company Licence ($25 per seat per month).

---

## 1. Limitations found in Archive 003 and how each is addressed
| # | Limitation | Root cause | Solution | Status |
|---|---|---|---|---|
| L1 | Long renders die when the cloud container is reclaimed while idle | The cloud session is ephemeral and renders were long animation jobs | **`production/render/render_manager.py`**: frame-by-frame, atomic writes, PNG verification, per-shot manifests, logs, retries, and resume from the first unfinished frame. `epkit.render` now uses it. Keep-alive watchers are no longer the recovery mechanism, just a convenience. | **Done, tested** (interrupt, corrupt-frame quarantine and resume) |
| L2 | CPU-only Cycles (about 20 s/frame at 1080×1920, about 7 h per final) | No GPU in the cloud | Render finals on **your RX 7700 XT with HIP + HIP RT** (Blender 5.1+ enables HIP RT by default on RDNA2+). Cloud keeps building scenes and low-res previews. | Scripts ready; *needs your PC* to benchmark |
| L3 | No EEVEE or compositor headless in the cloud | There's no GPU or EGL in the container | On the PC, EEVEE works (GPU) and may suit graphics-heavy shots; benchmark it per shot. The Freestyle look and the existing numpy post stay the default because they're proven. | *Needs your PC* |
| L4 | Volumetric light was too slow on CPU, and an emissive "beam" mesh failed | CPU path tracing of volumes is expensive | On GPU: Cycles volumes with `volume_step_rate` 2–4 on a few local domains, or EEVEE volumetrics. Cloud previews keep the post haze. | Benchmark on PC |
| L5 | Synthesised music sounded basic | No recorded instruments were available | **Recorded CC0 orchestra**: VSCO 2 CE + VCSL (Versilian Studios, CC0 1.0), fetched by git and recorded in the manifest. `synth.Sampler` adds looping and a synth fallback. The Archive 003 score v2 uses strings, harp, flute, horn, piano, glockenspiel, chimes, mark trees and frame drum. | **Done** (speech-to-bed 12.2 dB) |
| L6 | Synthesised wind, fire, footsteps and bells | Freesound, Sonniss and Wikimedia are unreachable from the cloud, and Freesound needs OAuth | `asset_tool.py fetch-freesound` (CC0/CC-BY only, refuses NC) once you create a Freesound app; or download the **Sonniss GDC bundle** (royalty-free, no attribution, no AI training) on your PC and register each file with `asset_tool.py add`. | *Needs credentials or your PC* |
| L7 | No asset provenance or licence tracking | Assets were all procedural until now | **`assets/manifest.json` + `production/assets/asset_tool.py`**: source, creator, licence, attribution, date and commit/sha256, plus a licence policy and a credits generator. | **Done** |
| L8 | Asset hosts are blocked in the cloud | The environment network policy | Allow the hosts (decision 2), or fetch on the PC. The tool works in both places. | *Needs permission* |
| L9 | The Remotion config was Linux-only (hard-coded Chromium path) | Built for the cloud only | Portable `remotion.config.ts` (Archive 003): the cloud uses its Chromium, the PC uses Remotion's own headless Chrome with GPU "angle". | **Done** (A003; A002 frozen, unchanged) |
| L10 | Final assembly was one long all-or-nothing render | A single `remotion render` call | **`production/render/assemble.py`**: verified chunks, audio rendered once as WAV, lossless concat, then the delivery encode; re-runs skip finished chunks. | **Done** (exercised on the A003 preview) |
| L11 | Post re-processed every frame | No up-to-date check | `post.py` skips frames whose output is newer than its inputs, and writes atomically. | **Done** |
| L12 | The repository is public | Repo settings | Decision 1 | *Needs you* |
| L13 | Large binaries in git (narration, finals) | Simplicity | Keep small deliverables in git (MP4 ≤ ~50 MB, narration). Frames and asset caches stay out of git: on the PC SSD, optionally backed up to R2/B2. | Policy, below |

---

## 2. Ranked open-source tools (evaluated; adopt only what fills a gap)
Verdicts: **Adopt** (now or on the PC) · **Trial** (benchmark first) · **Later** · **Skip** (duplicates what we have, or a licence/risk problem).

| Rank | Tool | What it does for us | Licence | Maintenance (as checked) | Security / dependencies | Verdict |
|---|---|---|---|---|---|---|
| 1 | [Blender 5.2.5 LTS](https://www.blender.org/download/) with Cycles **HIP / HIP RT** ([5.1 Cycles notes](https://developer.blender.org/docs/release_notes/5.1/cycles/)) | GPU rendering on the RX 7700 XT; HIP RT hardware ray tracing on by default since 5.1 for RDNA2+ | GPL-3 | Active (LTS) | Official binary, verified by SHA-256 in `setup.ps1`; needs a current AMD Adrenalin driver | **Adopt** |
| 2 | [Open Image Denoise](https://github.com/RenderKit/oidn) on GPU ([4.2 notes](https://developer.blender.org/docs/release_notes/4.2/cycles/): GPU denoising on AMD RX 6000/7000) | Fast denoising so 8–16 samples suffice | Apache-2.0 | Active | Bundled with Blender | **Adopt** (`denoising_use_gpu`) |
| 3 | `render_manager.py` / `assemble.py` (ours) | Crash-proof rendering and assembly | project | ours | No new dependencies | **Adopt** (done) |
| 4 | [Flamenco 3.9](https://flamenco.blender.org/download/) | Blender Studio's render manager (web UI, job queue, workers) | GPL-3+ | Active (3.9.2 stable) | Manager + Worker binaries; LAN service | **Later**: useful only with several machines; our per-frame manager covers one PC |
| 5 | [rclone](https://rclone.org/) | Sync frames and asset cache to R2/B2 (resumable, checksums) | MIT | Very active | Single binary; credentials stay in your local rclone config | **Adopt** when backup storage is chosen |
| 6 | [Cloudflare R2](https://developers.cloudflare.com/r2/pricing/) / [Backblaze B2](https://www.backblaze.com/cloud-storage/pricing) | Off-site storage for frames and caches | service | — | Keys in rclone only | **Optional** (10 GB free each) |
| 7 | [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) and [VCSL](https://github.com/sgossner/VCSL) | Recorded orchestral and percussion samples | CC0 1.0 (verified in the repos' LICENSE) | Stable | Data only, fetched by git | **Adopted** |
| 8 | [Freesound API](https://freesound.org/docs/api/overview.html) | Recorded SFX (filter CC0 / CC-BY) | per sound | Active | OAuth2 for originals; never use NC sounds | **Adopt** with your account |
| 9 | [Sonniss GDC bundles](https://sonniss.com/gameaudiogdc) | Professional SFX libraries (wind, footsteps, fire, ambiences) | Royalty-free, no attribution; **no AI training**, no resale | Yearly | Large zip (GBs) | **Adopt** on the PC |
| 10 | [Poly Haven](https://polyhaven.com/license) | HDRIs, textures and models | CC0 | Active | The API's own terms differ from the asset licence; we download assets directly and record each one | **Adopt** (for realistic HDRI/texture needs; our low-poly look uses few) |
| 11 | [ambientCG](https://ambientcg.com) | PBR materials | CC0 | Active | API v2 | **Adopt** as needed |
| 12 | [Kenney](https://kenney.nl/assets/holiday-kit) (e.g. **Holiday Kit**) | Low-poly props matching our style | CC0 | Active | Zip downloads | **Adopt** (props for winter/Christmas episodes) |
| 13 | [Quaternius](https://quaternius.itch.io/lowpoly-animated-animals) | Low-poly animated animals (incl. horse) | CC0 (per pack page) | Active | FBX/Blend | **Trial** (e.g. Sinterklaas's horse) |
| 14 | [Rhubarb Lip Sync 1.14](https://github.com/DanielSWolf/rhubarb-lip-sync/releases) | Phoneme lip sync from audio | MIT | Slow but alive | Native binary (blocked in the cloud; fine on the PC) | **Trial on the PC** against our `vela_lipsync`; adopt only if visibly better |
| 15 | Blender add-ons on [extensions.blender.org](https://extensions.blender.org) (Real Snow, Sapling Tree Gen, Camera Shakify…) | Snow, trees, camera shake | GPL (platform rule) | Varies | Must be reviewed before install | **Skip for now**: worldkit already generates our stylised snow/trees; camera moves are keyed |
| 16 | [pyloudnorm](https://github.com/csteinmetz1/pyloudnorm) / FFmpeg `loudnorm` | LUFS loudness measurement (−14 LUFS platform target) | MIT / LGPL | Active | pip / built in | **Adopt** FFmpeg `loudnorm` (no new dependency) |
| 17 | [Incompetech](https://incompetech.com/music/royalty-free/faq.html), [Pixabay music](https://pixabay.com/service/license-summary/) | Ready-made music | CC BY / Pixabay licence | — | **Content ID claims** are documented for both | **Skip** as the default (our recorded CC0 score avoids claims) |
| 18 | Natron / Blender compositor | Compositing | GPL | Natron slow; compositor fine on the PC | — | **Skip** (numpy post + Remotion cover our needs) |

"Asset Commons" couldn't be identified. Searches found no CC0 library by that name. Please send the URL if you meant a specific site.

---

## 2b. Benchmarks (measured, not estimated)
Cloud, 4-core CPU, 1080×1920, Archive 003 frames, against a 64-sample reference ([raw CSV](benchmarks/2026-12-01_cloud-cpu-4core_a003.csv)):

| Variant | Myra walk | Finale | Page (interior) | Quality vs reference |
|---|---|---|---|---|
| 64 samples (reference) | 99.8 s | 92.8 s | 74.2 s | — |
| 16 samples + adaptive + OIDN | 27.2 s | 25.8 s | 20.2 s | PSNR 46–54 dB, ≤ 0.44/255 mean error |
| **8 samples + adaptive + OIDN** | **15.0 s** | **14.7 s** | **10.8 s** | PSNR 43–52 dB, ≤ 0.66/255 (visually identical) |
| 16 samples, no Freestyle | 24.1 s | 23.1 s | 19.9 s | PSNR 36 dB: the ink outline disappears, so the **look changes** |

**Findings:**
- **8 samples with OIDN is the new recommended final setting.** It's about 45% faster at no visible cost; this is proposed and needs your approval before any final uses it.
- Freestyle costs only 5–10% and is part of the approved look, so it stays.
- HIP, HIP RT and EEVEE were correctly reported as unavailable in the cloud (no GPU or EGL). Measure them on your PC with `archive.ps1 bench`, which runs the same frames and variants for a like-for-like table.
- A hardening fix came out of this: EEVEE on a GPU-less Linux machine aborts Blender outright. The harness now detects that and writes results after every variant.

## 3. Proposed production architecture
```
   Claude mobile app ──► Cloud session (Claude Code)                     Your Windows PC (Ryzen 5 5600X, RX 7700 XT)
                         • writes code, environments, shots, edits        • Remote Control folder: C:\Archive\motion-skills
                         • builds scenes, 540×960 CPU previews            • builds the same scenes (deterministic)
                         • QA, docs, research, assets (when allowed)      • GPU renders (HIP RT) via render_manager
                         • can run PC commands through Remote Control     • post, assemble (Remotion + FFmpeg), QA
                                     │                                               │
                                     └────────► GitHub (PRIVATE) ◄───────────────────┘
                                           code, docs, plate JSON, manifests,
                                           narration, final MP4s/covers (small)
                                                      │ optional
                                             R2 / B2 bucket (rclone): frame backups, asset caches
```
- **Source of truth:** git (code, docs, plate JSON, manifests). Large binaries live outside git: frames on the PC SSD, sample/model caches rebuilt by `asset_tool.py`, and optional backups in R2/B2.
- **Determinism:** the same Blender (5.2.5) + the same scripts produce the same scenes. `archive.ps1 build` then shows `git status` on the plate JSON: unchanged means identical.
- **Mobile control:** from the Claude app, open the cloud session. With your PC's folder attached through Remote Control, the session can run `archive.ps1` on the PC (render, status, assemble) and read the results. When the PC is off, the cloud continues with code and previews.

---

## 4. Local Windows setup (beginner-friendly)
1. **Update the GPU driver:** install the current *AMD Software: Adrenalin Edition* (WHQL) and restart.
2. **Install winget** if `winget --version` fails: install "App Installer" from the Microsoft Store.
3. **Get the setup script:** open PowerShell, `cd $HOME\Downloads`, then download `tools/windows/setup.ps1` from the repository (GitHub → file → Raw → save) and review it.
4. **Run it:** `powershell -ExecutionPolicy Bypass -File .\setup.ps1`. It installs Git, Node 22 LTS, Python 3.12, FFmpeg and rclone. It downloads **Blender 5.2.5** and verifies its SHA-256, makes `C:\Archive\venv`, installs cmudict into Blender's Python, clones the repo (with a browser sign-in) and runs `npm ci`. It also fetches the CC0 instrument samples.
5. **Enable the GPU in Blender once** (also done by script at render time): Blender → Edit → Preferences → System → Cycles Render Devices → **HIP**, tick the RX 7700 XT, and tick **HIP RT**.
6. **Benchmark:** `C:\Archive\motion-skills\tools\windows\archive.ps1 bench archive-003-before-santa` produces a table of seconds/frame and quality for HIP, HIP RT, CPU and EEVEE.
7. **Connect to the Claude app:** in `C:\Archive\motion-skills`, run `claude remote-control`, or add the folder in Claude Desktop → Settings → Claude Code → Remote Control. The cloud session can then use it after you approve.
8. **Optional backup:** `rclone config` → new remote `archive` → Cloudflare R2 or Backblaze B2. You enter the keys locally; they never go into the repository.

The scripts were written and reviewed in the cloud, but PowerShell isn't available there, so **they haven't been run yet**. Expect the first run to surface small fixes, and tell me the output.

---

## 5. Cloud → local rendering workflow (per episode)
| Step | Where | Command | Recovery |
|---|---|---|---|
| 1. Write shots, edit, score; approve a 540×960 preview | Cloud | `./make_episode.sh preview` | Resumable frames and post |
| 2. Push | Cloud | `git push` (code, plate JSON, docs) | — |
| 3. Pull | PC | `archive.ps1 sync` | fast-forward only |
| 4. Build final scenes | PC | `archive.ps1 build <ep> all -Res 1080x1920` | Rebuild any time; check that the plate JSON is unchanged |
| 5. GPU render | PC | `archive.ps1 render <ep>` (HIP + HIP RT, beauty + mist) | Re-run: continues at the first unfinished frame; a crashed Blender restarts automatically (3 tries) |
| 6. Status | PC or phone | `archive.ps1 status <ep>` | Shows missing/bad frames and the next frame |
| 7. Post + assemble + QA | PC | `archive.ps1 post <ep>`, then `archive.ps1 assemble <ep>` | Chunks skip on re-run |
| 8. Deliver | PC → git | commit `final/*.mp4` (small), push; the cloud sends it to your phone | — |
| 9. Backup (optional) | PC | `archive.ps1 backup <ep>` | rclone copy is resumable |

---

## 6. Asset and licensing management
- **Manifest:** `assets/manifest.json` (tracked) records for every third-party asset: `id, name, kind, source_url, creator, license, license_url, attribution, download_date, version (commit or date), sha256, files, episodes, notes`.
- **Policy** (`asset_tool.py verify`):

  | Licence | Verdict |
  |---|---|
  | CC0, public domain, Kenney CC0 | OK |
  | CC BY 3.0/4.0 | OK, but attribution text is required and is written into the episode credits |
  | Pixabay | OK, with the Content ID caveat; keep the licence file |
  | Sonniss | OK, with no AI training |
  | NC / ND | **Refused** |
  | SA / GPL | **Review** |
  | Unknown | **Review** |
- **Rule:** licences are read **per asset** from the provider (API or page) at download time. A site-wide or repo-wide licence is never assumed.
- **Credits:** `asset_tool.py credits --episode a003` generates the attribution block for the video description.
- **Cache:** `assets/cache/` (git-ignored). Rebuild it with `fetch-samples`, `fetch-polyhaven`, `fetch-ambientcg` and `fetch-freesound`.
- **Archive 003 asset plan:**
  - **Music:** recorded CC0 instruments. Done: 15 instrument sets, 631 MB, all verified CC0.
  - **Still to source, all as CC0 or Sonniss royalty-free, on the PC or once hosts are allowed:**
    - snow footsteps
    - winter wind
    - fireplace
    - distant church bells
    - horse hooves on cobbles (for a possible Sinterklaas horse beat)
    - a quiet village ambience
  - **Magical transitions:** VCSL mark trees and bell tree are in use; the synthesised whooshes stay.
  - **Kenney Holiday Kit:** optional prop dressing for the finale village.

---

## 7. Costs, dependencies, remaining limitations
| Item | Cost |
|---|---|
| Blender, rclone, Node, Python, FFmpeg, Git, VSCO/VCSL, Poly Haven, ambientCG, Kenney, Quaternius | $0 |
| Remotion | $0 for individuals or teams of up to 3 people (commercial use included) |
| GitHub private repository | $0 (free private repos; Git LFS isn't needed under this plan) |
| Storage (optional) | R2: 10 GB free, then $0.015/GB-month, egress free. B2: 10 GB free, then $6.95/TB-month |
| Freesound | $0 (account + API app) |
| Electricity for GPU renders | Small (the RX 7700 XT draws about 245 W under load) |

**Pinned versions:** Blender/bpy 5.2.5, numpy 2.5.5, Pillow 13.0.0, cmudict 1.1.3, fonttools 4.69.1, brotli 1.2.1, Node 22 LTS, Remotion 4.0.547 (`package-lock.json`), faster-whisper 1.2.1, VSCO 2 CE @ `440300901dfe`, VCSL @ `c1ea7bcc3c73`.

**Remaining limitations:**
- GPU speed and EEVEE parity are **unmeasured** until you run `archive.ps1 bench`.
- The Windows scripts haven't been run.
- Environmental SFX remain synthesised until Freesound or Sonniss access exists.
- The cloud can't download from asset hosts until they're allowed.
- 12 GB of VRAM is ample for our low-poly scenes, but large HDRIs or 4K textures should stay at 1–2K.
- Remote Control works only while the PC is on and the Claude app or `claude remote-control` is running there.

---

## 8. Phased implementation plan
| Phase | What | Needs | Status |
|---|---|---|---|
| **0. Now (cloud, no approvals)** | Render manager, recoverable assembly, resumable post, asset manifest + tool, CC0 recorded score for A003, portable Remotion config, benchmark harness, Windows scripts, this report | — | **Done** |
| **1. Your PC (about 1 hour)** | Run `setup.ps1`; enable HIP + HIP RT; run `archive.ps1 bench`; connect Remote Control | Your PC | Waiting for you |
| **2. Repository and access** | Make production private (decision 1); allow asset hosts (decision 2); Freesound app (decision 3) | Your permission and credentials | Waiting for you |
| **3. Archive 003 final** | After your preview approval: build at 1080×1920 on the PC, GPU render, assemble, QA, deliver; swap in recorded environmental SFX if sourced | Approval + PC | Waiting for approval |
| **4. Optional** | R2/B2 backup via rclone; Flamenco if a second machine is added; Rhubarb trial | Storage account | Later |

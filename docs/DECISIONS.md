# Decision log

## 2026-11-22 — project setup (owner decisions)
- Videos are **English**, 10–12 minutes, about space mysteries. Scripts drafted with ChatGPT; owner approves.
- Work happens in this project folder; `AGENTS.md` + `docs/*.md` define how work runs.
- Everything automated and free. Own server, open-source tools, GitHub skills/agents allowed.
- Priorities: viewer retention (pacing, transitions) and high visual quality.

## Carried over from the v1 package (2026-11-21)
- 1920×1080, 30 fps, H.264/AAC. Real NASA/ESA/ESO/Webb material first; labelled scientific visualizations where nothing can be photographed; no generative-AI imagery.
- Webb processed data and CGI are labelled and kept apart from real camera footage.
- Rejected: the 24 fps Enceladus video (judder). Do not reuse it.
- No jitter, no x/y sine drift, no shake.

## Proposed change (needs owner confirmation after viewing a draft)
- v1 capped camera zoom at ~2–6 %. Retention goal suggests smooth eased moves up to ~10 % and a different move on nearly every shot. Smoothness rule (no jitter) is unchanged. Keep ≤ 6 % if the draft feels too busy.

## Status of verification (2026-11-22, build sandbox: x86_64, 1 core)
- TESTED: validator, timeline math, renderer (stills, video clip, all 7 transitions, labels, text, end fade), audio mix with ducking + loudnorm, SRT/description, end-to-end smoke test with synthetic assets and a dummy voice → PASS. Full-res speed ≈ 15 fps, draft ≈ 55–70 fps. Frame-to-frame motion showed no spikes (max/median ≈ 1.3).
- NOT TESTED: Kokoro voice (no install/network in sandbox), `fetch_nasa.py` against the live NASA API, `setup_server.sh`, arm64 server speed, real NASA assets, a real 11-minute episode, YouTube upload.
- Update this section after you run them on the server.

## 2026-11-22 — after reviewing the Cosmic Storyline EP01 draft (owner feedback)
- Owner rejected the EP01 draft look: small photos inside panels, HUD/labels everywhere, weak camera.
- New rules: full-frame picture only; labels only for SCIENTIFIC_CGI / ARTIST_CONCEPT / OUR_CGI, no credit text on screen (credits go to the description); OUR_CGI diagrams <= 15 % of shots (validator warns); every moving shot needs camera.focus (zoom to the point of interest, optional focus_from); validator warns when a source would be upscaled.
- Added scripts/globe.py: rotating Earth/Moon (any planet texture) rendered from NASA maps, with targeted zoom to a lon/lat. Label such shots honestly as a visualization.
- Added a subtle vignette (config look.vignette) and per-shot text_start / label_text.
- 30 s trial (episodes/trial30): 1920x1080, 30 fps, h264+aac, 32.2 s, -13.9 LUFS. Picture-only test: no narration (Kokoro not available in the build sandbox), procedural ambient music. Owner review pending.

## 2026-11-22 (afternoon) — documentary pacing and the mixed 3D format
- Owner on the first 30 s GitHub render: "tempo too fast; feels like sliding slides, not a documentary". Then sent a reference (NatGeo "Journey to the Edge of the Universe": continuous 3D camera flight).
- Diagnosis: every shot eased from rest to rest (= slideshow), crossfades everywhere, no pauses in narration, only stills.
- Decisions: linear camera motion (still moving at cuts), subtle float, hard cuts; vo_lead 0.45 s, vo_tail 1.0 s, min_shot 3.5 s, voice speed 1.0; shot warn 10 s / error 14 s; per-shot `vo_lead` for cold opens; film grain off (19 s test grew to 97 MB and YouTube removes it).
- Owner chose the **mixed format**: our 3D fly-through scenes + real NASA imagery, about half and half. New `scripts/space3d.py` (perspective camera on a spline, textured spheres, rings with shadows both ways, 3D star field with true parallax, backlit plume particles, sun glare, limb glow). CGI share warning moved from 15 % to 60 %.
- Textures: Enceladus = Cassini map PIA18435 (NASA/JPL); Saturn + rings = Solar System Scope (CC BY 4.0, credit in the description).
- Parallax tested: clean on a single body on black (ocean cutaway); tears plume/limb photos and Saturn's rings, so it is limited to `layer: body`.

## 2026-11-22 (evening) — parallel rendering and the Earth connection
- Owner asked for several Actions running at once. produce.yml is now prepare -> cgi matrix (3D chunks, ~90 frames) -> render matrix (30 s chunks) -> finish (ffmpeg concat without re-encode, audio, meta, release). First run: 15 3D jobs + 2 picture jobs, 7.5 min end to end (single machine: ~16 min). Local simulation joined 13 chunks to exactly the timeline's 438 frames.
- Owner liked v2 and asked to also cover what affects life on Earth. Rule added to RETENTION_STANDARD: every episode gets an Earth-connection beat. v3 adds an Earth fly-in (NASA Blue Marble) and two NOAA deep-sea vent photos (1977 Galapagos Rift discovery, Lost City hydrogen chemistry) before the closing question.
- Saturn ring radii calibrated from the texture's Cassini division: 1.22-2.41 Saturn radii.
- Owner rule (on-screen text): no corner labels ever ("REAL PHOTO", "VISUALIZATION" ...). Instead a top-left chapter card (brand, chapter title, subtitle, one small source line such as "Illustration · NASA/JPL Cassini map" / "Photo · NOAA") fades in at each chapter start, holds ~4.5 s and fades out completely. config corner_labels=false; shot "card" or beat "chapter"/"chapter_sub"; visual.credit_short for the source line.
- Earth texture: the NASA Blue Marble server was unreachable from the runner; v3 uses the Solar System Scope Earth map and its credit says so.

## 2026-11-22 (night): EP01 production
- Script approved by the owner ("Tamam"); two lines corrected after fact-check (line 11 now matches JPL PIA01394; line 55 no longer says "almost out of fuel").
- EP01 is generated by `episodes/ep01/build_episode.py` (shots, credits, claims) and `episodes/ep01/make_scenes.py` (3D flights). Edit those, not the JSON.
- New: a 3D spec with `"fit": true` is stretched in `ci/run.py prepare` to the exact voice-over length of the shots that use it; a video shot with `"continue": true` picks up the same flight where the previous shot cut (render.py). Reason: the camera never freezes at the end of a flight.
- Lines 7, 38 and 62 were split into two shots each (same flight continues) to stay near the 10 s shot rule.

## 2026-11-22 (late): Shorts
- Owner asked for Shorts cut from EP01 without losing picture quality. Not a crop of the 16:9 master (that would upscale ~1.8x): the Short is rendered natively at 1080x1920 (`episode.format`), 3D flights re-rendered vertically (`spec.size`, vertical field of view kept), photos cropped from the high-resolution originals or framed whole on black.
- Shorts get burned-in captions (`burn_captions`, 3 words at a time, timed to the real voice-over) and only reuse lines of the approved script. Built by `episodes/ep01/build_short.py`.

## 2026-12-13 — local Mac studio (owner request)
- Owner moved to a MacBook Pro 14" M1 Pro (16 GB) and asked for a fully automatic, local pipeline with real images, animations,
  effects/camera moves, Blender, Celestia, text-to-image, image-to-video and text-to-video.
- Added `studio.py` + `local/` (see `docs/MAC_LOCAL.md`). Script text with optional tags is planned automatically into episode.json.
- Rule change: generative AI is allowed as `AI_GENERATED` only, disclosed in the description, capped by a validator warning (35 %).
- Image-to-video default is a 2.5D depth camera move (seconds per clip). Real local video models were measured by others at
  20–25 min per second of footage (Wan 2.2 5B / SkyReels 1.3B on a 16 GB Mac mini M4) and over an hour for 2 s of Wan 2.2 14B
  on a 64 GB M1 Max; so `[AI-VIDEO]` through ComfyUI is opt-in, max 3 shots per episode, and slowed to fit the shot.
- Gaia Sky replaces Celestia as the first 3D source (owner's choice 2026-12-13, after the Mac run): the Celestia Mac app asks "Run script?" for every script and keeps screenshots in its own sandbox, so it could not run unattended. Gaia Sky (free, MPL-2.0, Apple Silicon build) is driven from Python over Py4J and saves frames itself. Celestia stays as an opt-in source; Blender stays the fallback.
- (superseded) Celestia: no headless mode, but the owner's Mac has a screen, so 3D shots are filmed in the open Celestia window by a generated CELX script (owner OK 2026-12-13); Blender is the fallback.
- Status: see `docs/MAC_LOCAL.md` (tested in a Linux sandbox; nothing run on macOS yet).
- 2026-12-13 (later): owner declined the fast distilled Wan 2.2 build; AI video stays as it was (opt-in ComfyUI workflow).


## 2026-12-17 — Cosmic Storyline unified creative identity and visual sourcing
- Owner approved one original Cosmic Storyline identity combining high-level craft principles from Xverse Studios (cinematic scale and visual journey), Barış Özcan (curiosity-led narrative, human meaning and memorable payoff), and Bebar Bilim (scientific depth, clarity and evidence discipline). Do not imitate any creator's voice, likeness, persona, signature wording, thumbnails or shot-by-shot expression.
- Exceptionally high visual quality is mandatory: cinematic composition, lighting, depth, purposeful camera language, visual continuity and shot-level review. Quality is not defined by resolution alone.
- Choose each shot's visual method according to its needs: real imagery, processed data, scientific CGI, original 3D/CGI, artist concept or generated illustrative visual. There is no fixed generated-visual percentage or quota.
- This decision explicitly supersedes the 2026-12-13 rule requiring an AI-specific source label/disclosure and a 35% generated-visual warning. Generated visuals are tracked internally as `GENERATED_VISUAL`; do not display an AI-specific label or present generated/illustrative material as an archival photograph or direct observation. Use neutral source descriptions where a chapter card needs context.
- Keep factual claims source-backed; separate observation, processed data, simulation, artist concept and illustrative reconstruction. Preserve existing owner approval gates, free/open-source constraints and no automatic publishing.


## 2026-12-17 — Deterministic Claude–Gemini visual handoff

**Decision:** Use versioned JSON contracts for visual requests, Gemini delivery manifests and the shared Cosmic Storyline visual identity. Each requested asset must map to an existing episode shot ID and a unique asset ID. Batches contain 1–5 assets. Delivery manifests record success/failure per asset, relative file path, media metadata and SHA-256. Generated assets retain internal `GENERATED_VISUAL` provenance; no fixed generated-visual quota or AI-specific on-screen label is introduced.

**Reason:** Prevent ambiguous filenames, manual shot matching, silent omissions and continuity loss when visual generation is delegated. Preserve the existing episode schema and Mac renderer rather than creating a parallel production pipeline.

**Scope:** Contract and documentation only. The validator/importer, automated transfer, approval queue and end-to-end runtime verification are future work. No Mac/Gemini/Claude integration was tested.


## 2026-12-17 — Read-only visual batch validation before import

**Decision:** Require a read-only dry-run validator before any generated visual can be imported into an episode. It must validate request/manifest IDs against the current episode, beat/shot mapping, full asset coverage, safe relative paths, file existence, size, SHA-256 and decodable media metadata. The validator must not edit `episode.json` or copy files.

**Reason:** Fail closed on missing, mismatched, corrupted or path-traversal assets and preserve approved episode state.

**Status:** Validator and regression tests authored. **Test edilmedi** in this environment. Automatic importer and end-to-end transfer remain pending.

## 2026-12-13 — script skill (historical; superseded on 2026-12-17)
- Owner asked for his own Claude skill that writes the English documentary scripts. Added `skills/belgesel-senaryo/`
  (`SKILL.md` + `check_script.py`), built from the research doc "Belgesel senaryo skill'i için araştırma".
- Owner rules it follows: one big question and one journey per video; an everyday comparison for every big number;
  1,200–1,400 words for ~11 min; a short pause after big facts; English, short sentences, "we", no hype, honest
  "we don't know yet"; the former 35% AI-image cap (superseded on 2026-12-17); no subscribe call unless he asks for that video.
- Owner rule: nothing is placed next to claims in the script. Sources are listed only in the `SOURCES:` block at the end,
  which now reaches the video description (`episode.sources` → `meta.py`). This supersedes per-shot `claims[]` for
  episodes planned from a script; the validator no longer warns about numbers without claims when `sources` exists.
- New planner tags: `[PAUSE]` / `[PAUSE: s]` (ends the shot, adds `pause_after` seconds of silence, 0.3–3 s) and
  `[TEXT: …]` (`on_screen_text`, ≤ 6 words). The old 140–160 wpm / 1,600–1,800 word figures in RETENTION_STANDARD and
  CHATGPT_HANDOFF stay superseded by the 2026-11-22 slow-pace decision.
- Sample: `examples/titan_senaryo.txt` (Titan's methane rain), written with the skill; checker PASS, plans to 109 shots, ~10.7 min.

## 2026-12-14 — script skill: two styles (historical; superseded on 2026-12-17)
- The default style stays as it was (Xverse base + Bebar Bilim concreteness, 1,200–1,400 words).
- Former separate creator-style mode (removed on 2026-12-17): `skills/belgesel-senaryo/references/baris-ozcan.md`
  (the former separate specification: art + design + science, five phases, 750–1,500 words, long sentence + short punch, 4–7 s shots, output
  senaryo.txt + plan.md). The separate mode and `--style baris` option have been removed; `--timeline` prints
  shot time codes for either style.
- Former shared rules: English narration (Turkish only on request), the former AI-image cap (removed on 2026-12-17), no subscribe call unless asked,
  sources only in SOURCES, no film clips (copyright).
- Adapted in the Barış Özcan file: no presenter or studio (pipeline visuals instead), no invented personal stories;
  music per phase, music cuts at pauses, SFX and stamp animations are planned in plan.md only.
- (An earlier commit made Barış Özcan the only style without the owner asking; it was reverted the same morning.)



## 2026-12-17 — script skill transferred to the integration line
- Script skill (skills/belgesel-senaryo), [PAUSE]/[TEXT] tags, SOURCES propagation and sample scripts were carried over from script-skill into the multi-AI integration branch. Visual policy lines from script-skill were not taken; multi-AI wording is kept (GENERATED_VISUAL, no quota, no AI label).

## 2026-12-17 — integration line: importer safety and studio compatibility
- Working branch `integration/cs-visual-pipeline` on top of multi-ai-foundation (owner choice). PR #2 features transferred; PR #3 importer hardened before any merge.
- Studio: AI fallback writes GENERATED_VISUAL; a bundle/ cleanup keeps bundle/gemini (Gemini intake); imported visuals are never re-searched, replaced or regenerated.
- Planner: [FILE] with AI_GENERATED or an unknown class is an error (no silent REAL_PHOTO).
- Render: chapter card text "Illustration" for GENERATED_VISUAL; no AI wording on screen.
- Importer: refuses occupied shots, writes provenance, lock per episode, clip length and codec checks.
- Not tested on macOS yet. Mac pilot and any merge to mac-local or main need owner approval.

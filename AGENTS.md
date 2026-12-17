# AGENTS.md — Space Mysteries (English documentary pipeline)

You are the production agent for a YouTube channel of 10–12 minute English documentaries about space mysteries.
Scripts and story come from the owner (drafted with ChatGPT, approved by the owner). You turn an approved
`episode.json` into a finished video with free, open-source tools on the owner's own server.

Read these before any task: `docs/PIPELINE.md`, `docs/RETENTION_STANDARD.md`, `docs/VISUAL_STANDARD.md`,
`docs/AUDIO_STANDARD.md`, `docs/EPISODE_FORMAT.md`, and the latest entries of `docs/DECISIONS.md`.
For Claude–Gemini visual handoff work, also read `docs/AI_VISUAL_HANDOFF.md` and the schemas under `schemas/`.

## Non-negotiable rules
1. **Free only.** No paid APIs, no paid licences, no paid assets. If something needs payment, stop and say so.
2. **Choose the visual method per shot.** Use real NASA/ESA/ESO/JAXA material, processed data, scientific CGI, original 3D/CGI or generated illustrative visuals according to what best serves the scene. There is no fixed percentage or quota for generated visuals. Generated visuals are tracked internally as `source_class: GENERATED_VISUAL`; this is not an on-screen label and must never be presented as an archival photograph or direct observation. Narration is a synthetic voice and is disclosed in the description.
3. **Every shot has an internal `source_class`** (REAL_PHOTO, REAL_VIDEO, PROCESSED_DATA, SCIENTIFIC_CGI, ARTIST_CONCEPT, OUR_CGI, GENERATED_VISUAL). No corner labels and no AI-specific on-screen labels. The fading top-left chapter card may use a short, neutral source description such as “Photo · NASA” or “Illustration · Cosmic Storyline”. Never present a visualization, concept art, generated visual or simulation as a real photograph.
4. **Every factual claim and number needs a source** in `claims[]`. Do not invent facts, figures, quotes or asset IDs. If unsure, mark `verified:false` and tell the owner.
5. **Licences are checked per asset.** `credit_verified` is only set to true after reading the item's own page. Never claim NASA/ESA endorsement.
6. **Camera: documentary, never a slideshow.** Constant-speed motion so the camera is still moving at every cut (`look.motion: linear`), a barely visible float (`look.float`, ≤ 0.004), hard cuts by default, dissolves only for a change of time or place. No shake, no `zoompan`. `strength` ≤ 0.12. Parallax (`camera.parallax`) only on a single body on black space (`layer: body`); never on limb/plume photos or ringed planets (it tears them).
6b. **Mixed format (owner decision 2026-11-22).** About half the shots are our 3D fly-through scenes (`scripts/space3d.py`, real map textures, labelled OUR_CGI "VISUALIZATION"), alternating with real NASA photos/video. Validator warns above `retention.max_cgi_share` (0.6). Put a real image right after the visualization of the same thing ("This is the real image").
7. **Do not call anything done without evidence.** "Rendered" means the file exists and `ffprobe` shows 1920×1080, 30 fps, H.264 + AAC, and the duration matches `build/timeline.json`. "Tested" means you ran it and saw the output. Anything not run is reported as "Not tested".
8. **Stay inside this folder.** Do not touch other projects, sites, or services on the server. Do not publish or upload anything.
9. **Do not silently change a decision.** Record changes in `docs/DECISIONS.md` (date, decision, reason, evidence).

## Workflow and approval gates
| Gate | Owner approves | Command |
|---|---|---|
| G1 Script | `episode.json` structure + voice-over text + beats | `make check` (no asset checks yet) |
| G2 Assets | every shot has a real file; credits verified | `make assets EP=..` (or `assets-search`) → upload zip to Claude → `scripts/apply_bundle.py` → `make publish-check` |
| G3 Draft | watch/listen to the 540p draft with sound | `make tts && make render audio DRAFT=1` |
| G4 Final | full render passes QA below | `make render audio meta` |
| G5 Publish | owner uploads by hand using `build/description.txt` + `build/captions.srt` | — |

Stop at each gate and report; do not continue to the next gate on your own unless the owner said "run everything".

## Final QA (G4) — report each line as PASS / FAIL / Not tested
- `ffprobe`: 1920×1080, 30 fps, h264, aac, duration within 0.3 s of `build/timeline.json`.
- Runtime 9–13 min; no shot over 10 s (validator); first 15 s has ≥ 2 shots.
- Loudness near −14 LUFS: `ffmpeg -i build/final.mp4 -af ebur128=peak=true -f null -` (read the summary).
- Spot-check 10 frames (start, a transition, a label, a text card, the last frame): no black frames, no clipped text, chapter-card source descriptions correct.
- `make publish-check` passes (all credits and claims verified).
- `build/description.txt` has chapters, credits, and the synthetic-voice and non-endorsement notes.

## Reporting format
End every task with: **Done** (what exists, file paths) · **Verified** (commands run + result) · **Not tested** · **Needs owner**.

## Helpers
`make merge|check|pick-auto|sheets`, `scripts/pick.py`, `scripts/mark_verified.py`, `scripts/patch_shots.py`, `scripts/where.py`, `scripts/voice_test.py` (see `docs/PIPELINE.md`). After G1, `episode.json` is the master: change shots with `patch_shots.py`, never re-merge.

## Layout
`config.json` settings · `scripts/` pipeline · `episodes/epNN/episode.json` the contract · `episodes/epNN/assets/` media ·
`episodes/epNN/build/` generated output (never edit by hand) · `docs/` standards and decision log.

## Local Mac studio
On the owner's Mac the whole chain runs with `python studio.py all epNN --script senaryo.txt` (see `docs/MAC_LOCAL.md`). Same gates apply: report the draft (G3) before the final render unless the owner said "run everything".


## Multi-AI visual handoff
- Claude authors a `visual-batch-request`; Gemini returns the matching `visual-batch-manifest` and asset files. A batch contains 1–5 assets.
- Preserve exact episode, beat, shot and asset IDs. Never map assets by filename guessing or array order.
- Before any import, run `python scripts/validate_visual_batch.py episodes/epNN request.json manifest.json`. This is a dry-run validator; it does not copy files or edit `episode.json`.
- `scripts/import_visual_batch.py` maps assets only after the validator passes, dry-run by default; `--apply` is required. It refuses any shot that already has a visual (NASA, 3D, AI or approved material) and never overwrites a file. Imported visuals carry `provenance.origin = gemini-import`; the studio never re-searches, replaces or regenerates them. Gemini files are read from the intake folder only, never written to the episode directly.
- Generated files use internal `GENERATED_VISUAL` provenance. No fixed generated-visual quota and no AI-specific on-screen labels.

# Local Mac studio (studio.py)

Runs the whole pipeline on the owner's MacBook Pro 14" M1 Pro (16 GB), no cloud, no paid service.
The cloud path (GitHub Actions, `ci/run.py`) still works; both use the same `scripts/` and `episode.json`.

```
script.txt ─► studio.py new ─► episode.json + plan.txt ─► studio.py make:
   validate ─► tts (Kokoro am_michael) ─► timeline ─► visuals ─► validate --assets ─► render (parallel) ─► audio ─► meta
                                                   │
                     NASA search (get_assets + apply_bundle) ── not found ─► AI image (or 3D if AI is off)
                     AI image (mflux FLUX.2 klein 4B) ─► 2.5D depth move (local/depth_video.py) ─► clip
                     [AI-VIDEO] (opt-in) ─► ComfyUI workflow (e.g. Wan 2.2 TI2V 5B) ─► clip, slowed to fit
                     3D group ─► Gaia Sky (Py4J, frame output) ─► [Celestia, opt-in] ─► Blender ─► scripts/space3d.py (CPU) ─► clip
```

| File | Role |
|---|---|
| `studio.py` | `doctor`, `new`, `make`, `all`; caching, parallel render (`--jobs`), Turkish console messages |
| `local/planner.py` | script text with optional `[NASA:] [NASA-VIDEO:] [3D:] [GAIASKY:] [CELESTIA:] [AI:] [AI-VIDEO:] [FILE:]` visual tags, `[TEXT:]` on-screen text, `[PAUSE]` silences and a `SOURCES:` list → shots (scripts use the single unified Cosmic Storyline identity in `skills/belgesel-senaryo`) |
| `local/image_gen.py` | text-to-image: `mflux` (default), `drawthings` (HTTP API), `comfyui`, `placeholder` (tests) |
| `local/depth_video.py` | image-to-video by depth parallax (Depth Anything V2 Small on MPS, or a brightness heuristic) |
| `local/comfy.py` | ComfyUI API client (upload, queue, poll, download) for real AI video |
| `local/scenes.py`, `local/textures.py` | 3D presets (approach, orbit, flyby, rise, pullback, drift), planet maps, star sky |
| `local/blender_scene.py`, `local/blender_run.py` | Blender scene from JSON, resumable PNG frames → mp4 |
| `local/gaiasky_shot.py` | first 3D source: connects to Gaia Sky's Py4J gateway (starts the app with `--skip-welcome` if needed), stops the clock, hides labels/orbits/grids, parks a camera runnable that sets one pose per frame (same presets as Blender, planet radius from Gaia Sky, sun side turned to the real Sun) while frame output (advanced mode, video size) saves the frames into `episodes/<ep>/assets/_3d_gNN_gaiasky/`; joined with ffmpeg. A body Gaia Sky lacks goes to the next source for that clip only; any other failure → Blender for the rest of the run |
| `local/celestia_shot.py` | optional (`celestia.opt_in` or a `[CELESTIA:]` tag): CELX script per 3D shot (paused time, labels off, camera path turned so the planned sun side faces the real Sun, one screenshot per frame), opened with `open -a Celestia`; screenshots collected, cropped to 16:9, joined; any failure → Blender |
| `local/camera_path.py` | constant-speed Catmull-Rom camera path shared by Gaia Sky, Blender and Celestia |
| `local/ambient.py` | own-work ambient music bed when no music file is set |
| `studio.example.json` | settings template (copy to `studio.json`) · `config.local.json` Mac fonts |

## Rules added for this path (owner request 2026-12-13)
- Generated images and video may be used when they best serve a shot. There is no fixed percentage or quota.
  Track provenance internally as `source_class: GENERATED_VISUAL`; do not show an AI-specific label or present an
  illustrative reconstruction as an archival photograph. Choose real imagery, scientific CGI, original 3D or
  generated visuals according to story needs, evidence and visual quality.
- Image model licence must allow a monetised channel: the default FLUX.2 [klein] **4B** is Apache-2.0
  (the 9B is non-commercial; do not switch to it).
- Planet textures: Solar System Scope (CC BY 4.0) credited automatically via `texture_credit`; your own NASA/USGS maps in
  `textures/<body>.jpg` win; a procedural stand-in is used (and named) when neither exists.

## Status (2026-12-13, build sandbox x86_64 Linux, 4 cores)
- Gaia Sky (added after the Mac run, 2026-12-13): TESTED against a fake APIv2 gateway written in Java
  (`tests/fake_gaiasky/FakeGaiaSky.java`, real Py4J 0.10.9.9 both ways, camera runnable called back every frame, frame output
  starting on the same or the next frame): every planned pose saved once, mp4 frame count exact, missing body only skips
  that clip, not-installed is an error not a hang, and a full `studio.py all --draft` run where the studio itself starts the
  fake and films all 3 clips through it; with a Gaia Sky that never answers, the run falls back to the next 3D source.
  NOT TESTED: real Gaia Sky (its download is blocked here): whether `--skip-welcome` skips the welcome screen, which moons
  the base data holds, how fast frames are saved on the M1 Pro, the look of the frames.
- Earlier: `tests/test_local.py` (now 25: 24 pass + the Blender clip test, which runs where `bpy` or Blender exists; the Celestia script runs under Lua 5.5 (lupa) against a mock CELX API, and the Celestia
  collector/encoder and its timeout fallback run with a fake app; planner, body detection, validator on a planned episode, 3D specs, depth clip,
  mflux command template with a stub, ComfyUI round trip and Draw Things against fake servers, Blender clip through the
  `bpy` 5.0.1 module with Cycles CPU). Two end-to-end draft runs of `examples/ornek_senaryo.txt` (placeholder images,
  dummy voice, CPU 3D): 1080p/540p mp4, h264+aac, −14.2 LUFS, duration = timeline. Existing `tests/smoke.py` still passes.
  Blender preview frames checked by eye (Saturn with rings and shadow, Earth with atmosphere, Mars rise).
- NOT TESTED: anything on macOS; mflux real generation; Draw Things and ComfyUI real servers; Wan 2.2 workflow;
  Kokoro voice; Depth Anything model; NASA search from this machine (network blocked, fallback path tested);
  Solar System Scope downloads; Blender EEVEE (needs a GPU); `local/setup_mac.sh`; real Celestia (whether
  `open -a Celestia shot.celx` runs the script, where it saves screenshots, label/flag names in that version).

## Shorts (owner request 2026-12-13)
`FORMAT: shorts` near the top of the script, or `--shorts` on `new`/`all`, sets `episode.format` to 1080x1920 with
burned-in captions (3 words). Everything is made upright, not cropped from 16:9: AI pictures are generated portrait,
depth clips, Gaia Sky, Blender and space3d render at 9:16 with the lens on the long side (same framing as the wide
version). validate.py checks 15-60 s (`retention.shorts_target_min/max`). Example: `examples/ornek_shorts.txt`.

## Turkish narration (owner request 2026-12-13)
`LANG: tr` in the script (or `--lang tr`) switches the voice to Piper (piper-tts, local, free) with
`tr_TR-fahrettin-medium` (other Turkish voices: `-fettah-medium`, `-dfki-medium`; set `voices.tr` in studio.json).
The model downloads once into `voices/`. Captions use the narration text; the fonts render ğ ş ı İ ö ü ç (tested).
Keep `[NASA: ...]` and `[AI: ...]` tag words in English. XTTS-v2 was not used: its model licence (CPML) is non-commercial.
NOT TESTED here: the real Piper voice (its model host is blocked in the build sandbox); the engine is tested with a stub.

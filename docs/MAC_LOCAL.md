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
                     3D group ─► Blender (local/blender_scene.py, EEVEE/Metal) or scripts/space3d.py (CPU) ─► clip
```

| File | Role |
|---|---|
| `studio.py` | `doctor`, `new`, `make`, `all`; caching, parallel render (`--jobs`), Turkish console messages |
| `local/planner.py` | script text with optional `[NASA:] [NASA-VIDEO:] [3D:] [AI:] [AI-VIDEO:] [FILE:]` tags → shots |
| `local/image_gen.py` | text-to-image: `mflux` (default), `drawthings` (HTTP API), `comfyui`, `placeholder` (tests) |
| `local/depth_video.py` | image-to-video by depth parallax (Depth Anything V2 Small on MPS, or a brightness heuristic) |
| `local/comfy.py` | ComfyUI API client (upload, queue, poll, download) for real AI video |
| `local/scenes.py`, `local/textures.py` | 3D presets (approach, orbit, flyby, rise, pullback, drift), planet maps, star sky |
| `local/blender_scene.py`, `local/blender_run.py` | Blender scene from JSON, resumable PNG frames → mp4 |
| `local/ambient.py` | own-work ambient music bed when no music file is set |
| `studio.example.json` | settings template (copy to `studio.json`) · `config.local.json` Mac fonts |

## Rules added for this path (owner request 2026-12-13)
- AI images and AI video are allowed **only** as `source_class: AI_GENERATED`; `meta.py` discloses them in the
  description; the validator warns above `retention.max_ai_share` (35 %). Real NASA imagery stays first choice.
- Image model licence must allow a monetised channel: the default FLUX.2 [klein] **4B** is Apache-2.0
  (the 9B is non-commercial; do not switch to it).
- Planet textures: Solar System Scope (CC BY 4.0) credited automatically via `texture_credit`; your own NASA/USGS maps in
  `textures/<body>.jpg` win; a procedural stand-in is used (and named) when neither exists.

## Status (2026-12-13, build sandbox x86_64 Linux, 4 cores)
- TESTED: `tests/test_local.py` (12 pass: planner, body detection, validator on a planned episode, 3D specs, depth clip,
  mflux command template with a stub, ComfyUI round trip and Draw Things against fake servers, Blender clip through the
  `bpy` 5.0.1 module with Cycles CPU). Two end-to-end draft runs of `examples/ornek_senaryo.txt` (placeholder images,
  dummy voice, CPU 3D): 1080p/540p mp4, h264+aac, −14.2 LUFS, duration = timeline. Existing `tests/smoke.py` still passes.
  Blender preview frames checked by eye (Saturn with rings and shadow, Earth with atmosphere, Mars rise).
- NOT TESTED: anything on macOS; mflux real generation; Draw Things and ComfyUI real servers; Wan 2.2 workflow;
  Kokoro voice; Depth Anything model; NASA search from this machine (network blocked, fallback path tested);
  Solar System Scope downloads; Blender EEVEE (needs a GPU); `local/setup_mac.sh`.

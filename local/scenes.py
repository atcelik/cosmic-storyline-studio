"""3D shot presets -> scene specs for Blender (local/blender_scene.py) or the built-in CPU renderer (scripts/space3d.py).

A 3D shot in the script is written as  [3D: saturn flyby]  ->  body "saturn", move "flyby".
Moves (camera paths, in planet radii, constant speed):
  approach  far -> close, slightly off-centre             orbit   circle a quarter turn around the planet
  flyby     pass the planet from one side to the other    rise    low over the limb, the planet rises into view
  pullback  close -> far (an ending shot)                 drift   slow sideways float, planet stays in frame"""
import json, math
from pathlib import Path

from textures import BODIES, find_body, ring_texture, star_sky, surface

MOVES = ("approach", "orbit", "flyby", "rise", "pullback", "drift")


def parse_tag(text):
    """'saturn flyby' -> ('saturn', 'flyby'). Unknown words are ignored; defaults: the planet named, 'approach'."""
    words = text.lower().replace(",", " ").split()
    body = find_body(text) or "exoplanet"
    move = next((w for w in words if w in MOVES), None)
    return body, move or "approach"


def camera_path(move, rings=False, seed=0):
    R = 1.0
    k = 1.25 if rings else 1.0              # keep ringed planets a little further away
    s = -1 if seed % 2 else 1                # mirror every other shot so moves do not repeat
    if move == "approach":
        return {"pos": [[s * 2.2 * k, 0.9, 9.0 * k], [s * 1.2 * k, 0.5, 5.2 * k], [s * 0.7 * k, 0.3, 3.4 * k]],
                "target": [[0, 0, 0], [s * 0.1, 0, 0], [s * 0.25, 0, 0]], "lens": 35}
    if move == "pullback":
        return {"pos": [[s * 0.6 * k, 0.25, 2.6 * k], [s * 1.4 * k, 0.6, 5.5 * k], [s * 2.6 * k, 1.0, 10 * k]],
                "target": [[s * 0.3, 0, 0], [0, 0, 0], [0, 0, 0]], "lens": 35}
    if move == "orbit":
        d = 3.6 * k
        pts = [[s * d * math.sin(a), 0.35 * d * math.sin(a * 0.5), d * math.cos(a)] for a in
               [math.radians(x) for x in (-35, -12, 12, 35)]]
        return {"pos": pts, "target": [[0, 0, 0]], "lens": 35}
    if move == "flyby":
        return {"pos": [[-s * 5.0 * k, 0.8, 4.5 * k], [-s * 1.0 * k, 0.45, 2.6 * k], [s * 3.2 * k, 0.2, 2.2 * k]],
                "target": [[0.3 * s, 0, 0], [0, 0, 0], [-0.6 * s, 0, 0]], "lens": 30}
    if move == "rise":
        return {"pos": [[0, 1.02 * R, 1.35], [s * 0.15, 1.05 * R, 1.25]],
                "target": [[0, 1.1, -3.0], [s * 0.1, 0.6, -3.0]], "lens": 28}
    # drift
    return {"pos": [[-s * 0.8, 0.3, 4.2 * k], [s * 0.8, 0.4, 4.0 * k]], "target": [[-s * 0.2, 0, 0], [s * 0.2, 0, 0]], "lens": 40}


def sun_dir(seed):
    """Side light, so the planet shows a day/night line (a lit full disc looks flat)."""
    a = math.radians((70, -95, 110, -75)[seed % 4])
    return [math.sin(a), 0.2, math.cos(a)]


def blender_spec(body, move, duration, tex_dir, cfg, seed=0, allow_download=True, log=print):
    b = BODIES.get(body, {"kind": "rock"})
    tex, credit, real = surface(body, tex_dir, allow_download, log)
    ring = ring_texture(body, tex_dir, allow_download, log)
    sky = star_sky(Path(tex_dir) / "_stars_8k.png")
    rings = None
    if b.get("rings"):
        rings = {"texture": str(ring) if ring else None, "inner": b["rings"]["inner"], "outer": b["rings"]["outer"]}
    spec = {
        "duration": round(float(duration), 3), "fps": cfg["fps"], "width": cfg["width"], "height": cfg["height"],
        "engine": cfg.get("engine", "EEVEE"), "samples": int(cfg.get("samples", 64)),
        "body": {"name": body, "texture": str(tex), "radius": 1.0, "tilt_deg": b.get("tilt", 0.0) if body != "saturn" else 12.0,
                 "spin_deg": 6.0 if body not in ("jupiter", "saturn") else 10.0, "rings": rings,
                 "atmosphere": b.get("atmosphere"), "emission": b.get("emission", 0.0)},
        "stars": str(sky), "stars_strength": 0.8,
        "sun": sun_dir(seed), "sun_strength": 4.0,
        "camera": camera_path(move, bool(rings), seed),
    }
    return spec, credit, real


def space3d_spec(bspec):
    """The same shot for scripts/space3d.py (CPU renderer, no Blender needed). Units: 1 = planet radius x 100."""
    S = 100.0
    b = bspec["body"]
    cam = bspec["camera"]
    body = {"texture": b["texture"], "center": [0, 0, 0], "radius": S, "tilt": b.get("tilt_deg", 0),
            "spin": [0, b.get("spin_deg", 0)]}
    if b.get("rings") and b["rings"].get("texture"):
        body["rings"] = {"texture": b["rings"]["texture"], "inner": b["rings"]["inner"], "outer": b["rings"]["outer"]}
    if b.get("atmosphere"):
        body["atmosphere"] = b["atmosphere"]
    t = 18 / cam.get("lens", 35)                       # lens on the long side, as Blender does (sensor fit auto)
    w, h = bspec.get("width", 16), bspec.get("height", 9)
    hfov = 2 * math.degrees(math.atan(t if w >= h else t * w / h))
    return {"duration": bspec["duration"], "fov": round(hfov, 1),
            "seed": 3, "motion": "linear", "sun": bspec["sun"],
            "stars": {"count": 9000, "near": 3000, "far": 30000},
            "camera": {"pos": [[c * S for c in p] for p in cam["pos"]],
                       "target": [[c * S for c in p] for p in cam["target"]], "up": [0, 1, 0]},
            "bodies": [body]}


if __name__ == "__main__":
    import sys
    sp, cr, real = blender_spec(*parse_tag(sys.argv[1]), 6.0, sys.argv[2], {"fps": 30, "width": 1920, "height": 1080})
    print(json.dumps(sp, indent=1)); print(cr, real)

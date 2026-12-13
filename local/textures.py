"""Planet textures and the star sky for 3D shots.

Order of preference for a body's surface map:
  1. textures/<name>.jpg|png you put there yourself (e.g. a NASA/USGS global mosaic: Enceladus, Europa, Titan ...)
  2. Solar System Scope maps (CC BY 4.0, based on NASA data), downloaded once into textures/
  3. a procedural stand-in (clearly not real; the shot is still labelled OUR_CGI)
The star sky is generated here (no download): an equirectangular map with a faint Milky Way band."""
import math, re, urllib.request
from pathlib import Path

import cv2
import numpy as np

SSS = "https://www.solarsystemscope.com/textures/download/"
SSS_CREDIT = "Solar System Scope textures (CC BY 4.0), based on NASA data"

# radius in km (real), file names on Solar System Scope (8k first, 2k fallback), look of the stand-in
BODIES = {
    "sun":     {"km": 696340, "files": ["8k_sun.jpg", "2k_sun.jpg"], "kind": "star", "emission": 6.0},
    "mercury": {"km": 2439.7, "files": ["8k_mercury.jpg", "2k_mercury.jpg"], "kind": "rock"},
    "venus":   {"km": 6051.8, "files": ["4k_venus_atmosphere.jpg", "2k_venus_atmosphere.jpg"], "kind": "cloud", "atmosphere": [1.0, 0.85, 0.6]},
    "earth":   {"km": 6371.0, "files": ["8k_earth_daymap.jpg", "2k_earth_daymap.jpg"], "kind": "earth", "atmosphere": [0.35, 0.6, 1.0], "tilt": 23.4},
    "moon":    {"km": 1737.4, "files": ["8k_moon.jpg", "2k_moon.jpg"], "kind": "rock"},
    "mars":    {"km": 3389.5, "files": ["8k_mars.jpg", "2k_mars.jpg"], "kind": "rust", "atmosphere": [0.9, 0.55, 0.35], "tilt": 25.2},
    "jupiter": {"km": 69911, "files": ["8k_jupiter.jpg", "2k_jupiter.jpg"], "kind": "gas", "tilt": 3.1},
    "saturn":  {"km": 58232, "files": ["8k_saturn.jpg", "2k_saturn.jpg"], "kind": "gas_pale", "tilt": 26.7,
                "rings": {"files": ["8k_saturn_ring_alpha.png", "2k_saturn_ring_alpha.png"], "inner": 1.24, "outer": 2.27}},
    "uranus":  {"km": 25362, "files": ["2k_uranus.jpg"], "kind": "ice_giant", "tilt": 97.8},
    "neptune": {"km": 24622, "files": ["2k_neptune.jpg"], "kind": "ice_giant_blue", "tilt": 28.3},
    # no free global map bundled: put your own file in textures/ (NASA/USGS mosaics), else a stand-in is used
    "europa":    {"km": 1560.8, "files": [], "kind": "ice_cracked"},
    "enceladus": {"km": 252.1, "files": [], "kind": "ice"},
    "titan":     {"km": 2574.7, "files": [], "kind": "haze", "atmosphere": [1.0, 0.7, 0.35]},
    "io":        {"km": 1821.6, "files": [], "kind": "sulfur"},
    "pluto":     {"km": 1188.3, "files": [], "kind": "ice"},
    "exoplanet": {"km": 9000, "files": [], "kind": "rust", "atmosphere": [0.5, 0.7, 1.0]},
}

ALIASES = {"red planet": "mars", "the moon": "moon", "lunar": "moon", "jovian": "jupiter", "saturnian": "saturn",
           "solar": "sun", "our planet": "earth", "blue planet": "earth",
           # Turkish scripts (LANG: tr). Güneş, Dünya and Ay are left out: they also mean sunshine, world and month.
           "satürn": "saturn", "jüpiter": "jupiter", "venüs": "venus", "merkür": "mercury", "uranüs": "uranus",
           "neptün": "neptune", "plüton": "pluto", "kızıl gezegen": "mars", "mavi gezegen": "earth"}


COMPARISON = re.compile(r"\b(on|than|from|like|to|of|back on|here on|across|around) (the )?earth('s)?\b")


def bodies_in(text):
    """Bodies named in the text, in order of first mention. 'on Earth' / 'than Earth' comparisons do not count."""
    t = COMPARISON.sub(" ", text.lower())
    hits = []
    for k in list(BODIES) + list(ALIASES):
        if k == "moon":   # "a small moon" is any moon; only "the Moon" (capital M) is ours
            m = re.search(r"\bMoon\b", COMPARISON.sub(" ", text))
        else:
            m = re.search(rf"\b{re.escape(k)}\b", t)
        if m:
            hits.append((m.start(), ALIASES.get(k, k)))
    out = []
    for _, b in sorted(hits):
        if b not in out:
            out.append(b)
    return out


def find_body(text, prefer=None):
    """The body a sentence is about: one from `prefer` (e.g. the episode's main bodies) if named, else the first named."""
    found = bodies_in(text)
    for p in prefer or []:
        if p in found:
            return p
    return found[0] if found else None


def _download(name, dest):
    req = urllib.request.Request(SSS + name, headers={"User-Agent": "cosmic-local-studio/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if len(data) < 20000 or data[:1] == b"<":
        raise IOError("not an image")
    dest.write_bytes(data)


def _local(tex_dir, stem):
    for ext in (".jpg", ".jpeg", ".png", ".tif", ".tiff"):
        p = tex_dir / f"{stem}{ext}"
        if p.exists():
            return p
    return None


def surface(name, tex_dir, allow_download=True, log=print):
    """Return (path, credit, is_real_map). Never fails: falls back to a procedural map."""
    tex_dir = Path(tex_dir); tex_dir.mkdir(parents=True, exist_ok=True)
    b = BODIES.get(name, {"files": [], "kind": "rock"})
    own = _local(tex_dir, name)
    if own:
        return own, f"{name} map: your file textures/{own.name} (check its credit)", True
    for f in b["files"]:
        p = tex_dir / f
        if p.exists():
            return p, SSS_CREDIT, True
        if allow_download:
            try:
                _download(f, p); log(f"  texture: downloaded {f}")
                return p, SSS_CREDIT, True
            except Exception as e:
                log(f"  texture: {f} not downloaded ({e})")
    p = tex_dir / f"_procedural_{name}.png"
    if not p.exists():
        cv2.imwrite(str(p), procedural(b.get("kind", "rock"), seed=sum(map(ord, name))))
    return p, "procedural stand-in texture (not a real map)", False


def ring_texture(name, tex_dir, allow_download=True, log=print):
    r = BODIES.get(name, {}).get("rings")
    if not r:
        return None
    tex_dir = Path(tex_dir)
    for f in r["files"]:
        p = tex_dir / f
        if p.exists():
            return p
        if allow_download:
            try:
                _download(f, p); return p
            except Exception as e:
                log(f"  ring texture: {f} not downloaded ({e})")
    p = tex_dir / "_procedural_rings.png"
    if not p.exists():
        x = np.linspace(0, 1, 2048)
        rng = np.random.default_rng(7)
        dens = 0.55 + 0.35 * np.sin(x * 90) * np.sin(x * 13 + 1) + 0.1 * rng.standard_normal(2048)
        dens[(x > 0.55) & (x < 0.6)] *= 0.08                      # a Cassini-like gap
        a = np.clip(dens, 0, 1)
        rgba = np.zeros((16, 2048, 4), np.uint8)
        rgba[..., 0] = 150 * a; rgba[..., 1] = 180 * a; rgba[..., 2] = 205 * a; rgba[..., 3] = 255 * a
        cv2.imwrite(str(p), rgba)
    return p


def _fbm(h, w, rng, octaves=6, base=4):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * 2 ** o
        small = rng.random((max(2, n // 2), n)).astype(np.float32)
        small = np.concatenate([small, small[:, :1]], axis=1)       # wrap in longitude
        up = cv2.resize(small, (w + w // n, h), interpolation=cv2.INTER_CUBIC)[:, :w]
        out += amp * up; tot += amp; amp *= 0.5
    out /= tot
    return (out - out.min()) / (np.ptp(out) + 1e-6)


def procedural(kind, w=4096, h=2048, seed=1):
    """Equirectangular stand-in map (BGR uint8)."""
    rng = np.random.default_rng(seed)
    n = _fbm(h, w, rng)
    lat = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    pal = {
        "rock": ((70, 70, 72), (175, 172, 168)), "rust": ((40, 60, 120), (110, 150, 205)),
        "ice": ((200, 195, 190), (255, 252, 248)), "ice_cracked": ((150, 175, 190), (235, 240, 245)),
        "haze": ((40, 120, 190), (90, 170, 230)), "sulfur": ((40, 160, 200), (120, 230, 245)),
        "cloud": ((120, 190, 225), (200, 230, 245)), "earth": ((120, 70, 20), (90, 150, 80)),
        "star": ((20, 120, 255), (120, 220, 255)), "gas": ((80, 130, 180), (190, 210, 230)),
        "gas_pale": ((130, 170, 200), (200, 220, 235)), "ice_giant": ((200, 210, 160), (230, 235, 200)),
        "ice_giant_blue": ((200, 120, 60), (240, 170, 110)),
    }[kind if kind in ("rock", "rust", "ice", "ice_cracked", "haze", "sulfur", "cloud", "earth", "star", "gas",
                       "gas_pale", "ice_giant", "ice_giant_blue") else "rock"]
    if kind.startswith("gas") or kind.startswith("ice_giant"):
        bands = 0.5 + 0.5 * np.sin(lat * (18 if kind.startswith("gas") else 6) + 2 * (n - 0.5))
        t = np.clip(0.7 * bands + 0.3 * n, 0, 1)
    else:
        t = n
    c0, c1 = np.array(pal[0], np.float32), np.array(pal[1], np.float32)
    img = c0 + (c1 - c0) * t[..., None]
    if kind in ("rock", "rust", "ice"):                           # craters
        for _ in range(500):
            x, y, r = int(rng.integers(0, w)), int(rng.integers(h // 10, h - h // 10)), int(rng.integers(3, 40))
            cv2.circle(img, (x, y), r, tuple(float(v) * 0.8 for v in pal[0]), 2)
    if kind == "ice_cracked":
        for _ in range(160):
            x0, y0 = int(rng.integers(0, w)), int(rng.integers(0, h))
            pts = np.cumsum(rng.normal(0, 25, (12, 2)), axis=0) + [x0, y0]
            cv2.polylines(img, [pts.astype(np.int32)], False, (60, 80, 140), 3)
    return np.clip(img, 0, 255).astype(np.uint8)


def star_sky(path, w=8192, h=4096, seed=11, count=60000):
    """Equirectangular star map: sizes and colours vary, more stars along a soft Milky Way band."""
    path = Path(path)
    if path.exists():
        return path
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), np.float32)
    # Milky Way: a tilted band of faint glow
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lon = xx / w * 2 * math.pi; lat = (0.5 - yy / h) * math.pi
    band_lat = 0.45 * np.sin(lon + 0.7)
    band = np.exp(-((lat - band_lat) / 0.22) ** 2)
    glow = band * (0.5 + 0.5 * _fbm(h, w, rng, octaves=5, base=8))
    img += glow[..., None] * np.array([22, 18, 16], np.float32)
    # stars: denser inside the band
    u = rng.random(count * 2); v = rng.random(count * 2)
    keep = rng.random(count * 2) < 0.35 + 0.65 * band[(v * (h - 1)).astype(int), (u * (w - 1)).astype(int)]
    u, v = u[keep][:count], v[keep][:count]
    mag = rng.power(6, len(u))                       # most stars faint, a few bright
    temp = rng.random(len(u))
    col = np.stack([0.85 + 0.15 * temp, 0.88 + 0.06 * temp, 1.0 - 0.25 * temp], 1)[:, ::-1] * 255  # BGR
    for x, y, m, c in zip(u * w, v * h, mag, col):
        b = 0.15 + 0.85 * m ** 3
        r = 0.6 + 1.6 * m ** 6
        cv2.circle(img, (int(x), int(y)), max(1, int(round(r))), tuple(float(ci * b) for ci in c), -1, cv2.LINE_AA)
    img = img + 0.5 * cv2.GaussianBlur(img, (0, 0), 2.0)
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), np.clip(img, 0, 255).astype(np.uint8))
    return path

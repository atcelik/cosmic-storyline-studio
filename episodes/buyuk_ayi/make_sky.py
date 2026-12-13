"""Our own sky visualizations for the Big Dipper sample (OUR_CGI). Star positions (J2000) and Hipparcos proper motions
from the stars' Wikipedia pages / List of stars in Ursa Major; distances from AMNH Hayden Planetarium.
Background stars are a random field (decoration only, not real stars).
Usage: python3 episodes/buyuk_ayi/make_sky.py  -> episodes/buyuk_ayi/assets/*.mp4"""
import math, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent / "assets"
W, H, FPS = 1920, 1080, 30
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf"):
    if not Path(FONT).exists() and Path(p).exists():
        FONT = p


def hms(h, m, s): return 15 * (h + m / 60 + s / 3600)
def dms(d, m, s): return d + m / 60 + s / 3600


# name, RA deg, Dec deg, V mag, pmRA* mas/yr, pmDec mas/yr, distance ly, colour, in the moving group
STARS = [
    ("Dubhe",  hms(11, 3, 43.84), dms(61, 45, 4.0),  1.79, -134.11, -34.70, 124, (255, 196, 140), False),
    ("Merak",  hms(11, 1, 50.39), dms(56, 22, 56.4), 2.37,   81.43,  33.49,  79, (220, 232, 255), True),
    ("Phecda", hms(11, 53, 49.74), dms(53, 41, 41.0), 2.44, 107.68,  11.01,  84, (220, 232, 255), True),
    ("Megrez", hms(12, 15, 25.45), dms(57, 1, 57.4),  3.31, 104.11,   7.30,  81, (225, 235, 255), True),
    ("Alioth", hms(12, 54, 1.63), dms(55, 57, 35.4),  1.77, 111.91,  -8.24,  81, (225, 235, 255), True),
    ("Mizar",  hms(13, 23, 55.54), dms(54, 55, 31.3), 2.23, 119.01, -25.97,  78, (225, 235, 255), True),
    ("Alkaid", hms(13, 47, 32.55), dms(49, 18, 47.9), 1.86, -121.17, -14.91, 104, (200, 215, 255), False),
]
ALCOR = ("Alcor", hms(13, 25, 13.54), dms(54, 59, 16.7), 3.99)
LINES = [(0, 1), (1, 2), (2, 3), (3, 0), (3, 4), (4, 5), (5, 6)]
RA0, DEC0 = hms(12, 25, 0), 56.0


def project(ra, dec, scale, c=(RA0, DEC0)):
    """Gnomonic projection, north up, east to the left (as seen looking at the sky)."""
    a, d, a0, d0 = map(math.radians, (ra, dec, c[0], c[1]))
    cosc = math.sin(d0) * math.sin(d) + math.cos(d0) * math.cos(d) * math.cos(a - a0)
    x = math.cos(d) * math.sin(a - a0) / cosc
    y = (math.cos(d0) * math.sin(d) - math.sin(d0) * math.cos(d) * math.cos(a - a0)) / cosc
    return W / 2 - x * scale, H / 2 - y * scale


def moved(s, years):
    name, ra, dec, mag, pmra, pmdec = s[:6]
    dra = pmra * years / 3.6e6 / math.cos(math.radians(dec))
    return ra + dra, dec + pmdec * years / 3.6e6


def ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def lerp(a, b, u): return a + (b - a) * u


rng = np.random.default_rng(7)
BG_STARS = [(rng.uniform(-0.2, 1.2) * W, rng.uniform(-0.2, 1.2) * H, rng.uniform(0.15, 0.6) ** 2.2, rng.uniform(0.6, 1.6))
            for _ in range(1100)]
BOWL = ((STARS[0][1] + STARS[1][1] + STARS[2][1] + STARS[3][1]) / 4, (STARS[0][2] + STARS[1][2] + STARS[2][2] + STARS[3][2]) / 4)


def background(zoom, shift=(0, 0)):
    img = Image.new("RGB", (W, H), (3, 4, 10))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4):                      # faint blue glow toward the bottom
        g = int(10 * (y / H) ** 2)
        d.rectangle([0, y, W, y + 4], fill=(3, 4 + g // 2, 10 + g))
    for x, y, b, r in BG_STARS:
        x = W / 2 + (x - W / 2) * zoom + shift[0] * zoom; y = H / 2 + (y - H / 2) * zoom + shift[1] * zoom
        v = int(255 * b)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(v, v, min(255, v + 15)))
    return img


def star(img, x, y, mag, col, glow_img, k=1.0):
    r = (2.2 + (4.2 - mag) * 2.1) * k
    d = ImageDraw.Draw(glow_img)
    for kk, a in ((5.5, 0.10), (3.2, 0.22), (1.8, 0.45)):
        c = tuple(int(v * a) for v in col)
        d.ellipse([x - r * kk, y - r * kk, x + r * kk, y + r * kk], fill=c)
    ImageDraw.Draw(img).ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))


def add_glow(img, glow, blur=6):
    return Image.fromarray(np.clip(np.asarray(img, np.int16) + np.asarray(glow.filter(ImageFilter.GaussianBlur(blur)), np.int16),
                                   0, 255).astype(np.uint8))


def sky(scale, center=(RA0, DEC0), years=0.0, lines=1.0, ghost=False, rings=None, names=0.0, dim_outsiders=0.0,
        dim_group=0.0, size=(W, H), star_k=1.0):
    """One sky picture. rings: 'group' (five blue), 'out' (two orange) or 'both'; alphas 0..1."""
    global W, H
    W0, H0 = W, H
    W, H = size
    try:
        img = background(scale / 2350, ((RA0 - center[0]) * 20, (center[1] - DEC0) * 20))
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        pos = [project(*moved(s, years), scale, center) for s in STARS]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        if ghost:
            today = [project(s[1], s[2], scale, center) for s in STARS]
            for a, b in LINES:
                ld.line([today[a], today[b]], fill=(120, 150, 200, 80), width=2)
        for a, b in LINES:
            ld.line([pos[a], pos[b]], fill=(140, 180, 255, int(160 * lines)), width=3)
        for (x, y), s in zip(pos, STARS):
            dim = dim_outsiders if not s[8] else dim_group
            col = tuple(int(v * (1 - 0.75 * dim)) for v in s[7])
            star(img, x, y, s[3] + 1.5 * dim, col, glow, star_k)
        if years == 0:
            ax, ay = project(ALCOR[1], ALCOR[2], scale, center)
            star(img, ax, ay, ALCOR[3] + 1.5 * dim_group, (225, 235, 255), glow, star_k)
        img = add_glow(img, glow).convert("RGBA")
        img = Image.alpha_composite(img, lay)
        d = ImageDraw.Draw(img)
        f = ImageFont.truetype(FONT, max(18, int(30 * size[0] / 1920)))
        if rings:
            ring_r = 30 * size[0] / 1920
            for (x, y), s in zip(pos, STARS):
                if s[8] and rings[0] > 0:
                    a = rings[0]; col = (150, 200, 255, int(230 * a))
                elif not s[8] and rings[1] > 0:
                    a = rings[1]; col = (255, 180, 120, int(240 * a))
                else:
                    continue
                d.ellipse([x - ring_r, y - ring_r, x + ring_r, y + ring_r], outline=col, width=3)
                if names * a > 0:
                    d.text((x + ring_r + 8, y - 18), s[0], font=f, fill=(235, 240, 255, int(220 * a * names)))
        return img.convert("RGB")
    finally:
        W, H = W0, H0


def counter(img, text, alpha=1.0):
    d = ImageDraw.Draw(img, "RGBA")
    d.text((W - 470, 70), text, font=ImageFont.truetype(FONT, 40), fill=(220, 230, 255, int(230 * alpha)))
    return img


# one function per scene: t seconds, T clip length -> PIL image
def s_intro(t, T):              # wide sky, the shape is drawn in
    u = t / T
    return sky(lerp(2150, 2350, u), lines=ease((u - 0.15) / 0.45))


def s_bowl(t, T):               # the camera drifts in toward the bowl
    u = ease(t / T)
    c = (lerp(RA0, BOWL[0], u), lerp(DEC0, BOWL[1], u))
    return sky(lerp(2350, 3300, u), c)


def s_outsiders(t, T):          # the two end stars are picked out
    u = t / T
    return sky(lerp(2300, 2200, u), rings=(0, ease((u - 0.1) / 0.3)), names=1.0, dim_group=0.5 * ease((u - 0.1) / 0.3))


def s_group(t, T):              # the five that travel together
    u = t / T
    return sky(lerp(2200, 2450, u), lines=0.4, rings=(ease((u - 0.05) / 0.3), 0), names=1.0,
               dim_outsiders=ease((u - 0.05) / 0.3))


def depth_base(t, T, pan=0.0, hl_out=0.0, pulse=None):
    """Side view: distance from Earth. The five group stars sit near 80 light years, the two outsiders farther."""
    u = t / T
    img = background(1.0 + 0.04 * u).filter(ImageFilter.GaussianBlur(1))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    x0, x1 = 300 - pan, 1560 - pan
    X = lambda ly: x0 + (x1 - x0) * ly / 130
    yb = 700
    d.line([(x0, yb), (x1, yb)], fill=(150, 170, 210, 200), width=2)
    f = ImageFont.truetype(FONT, 30); fs = ImageFont.truetype(FONT, 26)
    for ly in range(0, 131, 20):
        d.line([(X(ly), yb - 8), (X(ly), yb + 8)], fill=(150, 170, 210, 200), width=2)
        d.text((X(ly) - 22, yb + 16), f"{ly}", font=fs, fill=(170, 185, 220, 220))
    d.text((x1 - 260, yb + 56), "light years", font=fs, fill=(170, 185, 220, 220))
    d.ellipse([x0 - 16, yb - 16, x0 + 16, yb + 16], fill=(70, 130, 220))
    d.text((x0 - 40, yb - 64), "Earth", font=f, fill=(230, 235, 255))
    d.rectangle([X(77), 200, X(85), yb - 30], fill=(120, 170, 255, int(40 * (1 - 0.6 * hl_out))))
    rows = {"Merak": 250, "Phecda": 330, "Megrez": 410, "Alioth": 490, "Mizar": 570, "Dubhe": 310, "Alkaid": 470}
    for s in STARS:
        x, y = X(s[6]), rows[s[0]]
        dim = 0.6 * hl_out if s[8] else 0.0
        star(img, x, y, s[3] + 1.5 * dim, tuple(int(v * (1 - 0.6 * dim)) for v in s[7]), glow)
        d.text((x + 30, y - 16), f"{s[0]}  {s[6]}", font=fs, fill=(235, 240, 255, int(230 * (1 - 0.6 * dim))))
        if not s[8] and hl_out > 0:
            d.ellipse([x - 28, y - 28, x + 28, y + 28], outline=(255, 180, 120, int(240 * hl_out)), width=3)
    if pulse is not None:                         # light leaving the group at 80 ly, reaching Earth at the end
        px = lerp(X(80), x0, pulse)
        for k in range(6):
            gx = px + k * 14
            if gx <= X(80):
                d.ellipse([gx - 7 + k, yb - 7 + k * 0.5, gx + 7 - k, yb + 7 - k * 0.5], fill=(255, 245, 200, 220 - 25 * k))
    img = add_glow(img, glow, 5)
    return img


def s_light(t, T):              # light from the group travels to Earth
    u = t / T
    p = ease((u - 0.1) / 0.75)
    img = depth_base(t, T, pulse=p)
    return counter(img, f"light: {int(round(80 * p))} years", min(1, u / 0.1))


def s_farther(t, T):            # the two outsiders are farther away
    u = t / T
    return depth_base(t, T, pan=lerp(0, 120, ease(u)), hl_out=ease((u - 0.1) / 0.3))


def s_drift_small(t, T):        # a few thousand years: almost nothing
    u = t / T
    yrs = 5000 * ease((u - 0.1) / 0.8)
    return counter(sky(2350, years=yrs, ghost=True), f"+{int(round(yrs / 100.0)) * 100:,} years")


def s_drift_big(t, T):          # fifty thousand years: the bowl opens, the handle bends
    u = t / T
    yrs = lerp(5000, 50000, ease((u - 0.08) / 0.8))
    return counter(sky(lerp(2350, 2250, u), years=yrs, ghost=True), f"+{int(round(yrs / 1000.0)) * 1000:,} years")


def s_frames(t, T):             # one frame of a slow film: three moments side by side
    u = t / T
    img = background(1.0).convert("RGB")
    fw, fh = 500, 281
    f = ImageFont.truetype(FONT, 30)
    for i, (yrs, lab) in enumerate(((0, "today"), (25000, "+25,000 years"), (50000, "+50,000 years"))):
        a = ease((u - 0.1 - 0.18 * i) / 0.2)
        if a <= 0:
            continue
        pic = sky(640 * lerp(1.0, 1.04, u), years=yrs, size=(fw, fh), star_k=0.55)
        pic = Image.blend(Image.new("RGB", (fw, fh), (3, 4, 10)), pic, a)
        x = 190 + i * (fw + 20); y = 330
        img.paste(pic, (x, y))
        d = ImageDraw.Draw(img, "RGBA")
        hl = (255, 210, 140) if i == 0 else (150, 170, 210)
        d.rectangle([x - 2, y - 2, x + fw + 2, y + fh + 2], outline=hl + (int(255 * a),), width=3 if i == 0 else 2)
        tw = d.textlength(lab, font=f)
        d.text((x + (fw - tw) / 2, y + fh + 18), lab, font=f, fill=(230, 235, 255, int(230 * a)))
    return img


def s_end(t, T):                # back to the opening sky, pulling out
    u = t / T
    img = sky(lerp(2600, 2150, ease(u)), lines=1.0)
    fade = ease((u - 0.8) / 0.2)
    return Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.6 * fade)


def write(name, fn, seconds, active=None):
    """seconds: clip length. active: the shot's own length; the animation finishes by then and holds (the real
    voice may run a little longer than planned, so the clip is longer than the shot)."""
    active = min(active or seconds, seconds)
    OUT.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
                          str(OUT / f"{name}.mp4")], stdin=subprocess.PIPE)
    n = int(round(seconds * FPS))
    for i in range(n):
        p.stdin.write(np.asarray(fn(min(i / FPS, active), active), np.uint8).tobytes())
    p.stdin.close(); p.wait()
    print("wrote", OUT / f"{name}.mp4", f"{seconds:.1f}s")


SCENES = {"sky_intro": s_intro, "sky_bowl": s_bowl, "sky_outsiders": s_outsiders, "sky_group": s_group,
          "sky_light": s_light, "sky_farther": s_farther, "sky_drift_small": s_drift_small, "sky_drift_big": s_drift_big,
          "sky_frames": s_frames, "sky_end": s_end}

if __name__ == "__main__":
    # python3 make_sky.py sky_intro=10.6:8.1 ...   (clip seconds : shot seconds; default 10 s each)
    args = dict(a.split("=") for a in sys.argv[1:]) if sys.argv[1:] else {k: "10" for k in SCENES}
    for k, v in args.items():
        sec, _, act = v.partition(":")
        write(k, SCENES[k], float(sec), float(act) if act else None)

"""Our own sky visualizations for the Big Dipper sample (OUR_CGI). Star positions (J2000) and Hipparcos proper motions
from the stars' Wikipedia pages / List of stars in Ursa Major; distances from AMNH Hayden Planetarium.
Background stars are a random field (decoration only, not real stars).
Usage: python3 episodes/buyuk_ayi/make_sky.py  -> episodes/buyuk_ayi/assets/*.mp4"""
import math, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent / "assets"
W, H, FPS, SEC = 1920, 1080, 30, 12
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


def project(ra, dec, scale):
    """Gnomonic projection, north up, east to the left (as seen looking at the sky)."""
    a, d, a0, d0 = map(math.radians, (ra, dec, RA0, DEC0))
    cosc = math.sin(d0) * math.sin(d) + math.cos(d0) * math.cos(d) * math.cos(a - a0)
    x = math.cos(d) * math.sin(a - a0) / cosc
    y = (math.cos(d0) * math.sin(d) - math.sin(d0) * math.cos(d) * math.cos(a - a0)) / cosc
    return W / 2 - x * scale, H / 2 - y * scale


def moved(s, years):
    name, ra, dec, mag, pmra, pmdec = s[:6]
    dra = pmra * years / 3.6e6 / math.cos(math.radians(dec))
    return ra + dra, dec + pmdec * years / 3.6e6


rng = np.random.default_rng(7)
BG_STARS = [(rng.uniform(-0.1, 1.1) * W, rng.uniform(-0.1, 1.1) * H, rng.uniform(0.15, 0.6) ** 2.2, rng.uniform(0.6, 1.6))
            for _ in range(900)]


def background(zoom):
    img = Image.new("RGB", (W, H), (3, 4, 10))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4):                      # faint blue glow toward the bottom
        g = int(10 * (y / H) ** 2)
        d.rectangle([0, y, W, y + 4], fill=(3, 4 + g // 2, 10 + g))
    for x, y, b, r in BG_STARS:
        x = W / 2 + (x - W / 2) * zoom; y = H / 2 + (y - H / 2) * zoom
        v = int(255 * b)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(v, v, min(255, v + 15)))
    return img


def star(img, x, y, mag, col, glow_img):
    r = 2.2 + (4.2 - mag) * 2.1
    d = ImageDraw.Draw(glow_img)
    for k, a in ((5.5, 0.10), (3.2, 0.22), (1.8, 0.45)):
        c = tuple(int(v * a) for v in col)
        d.ellipse([x - r * k, y - r * k, x + r * k, y + r * k], fill=c)
    ImageDraw.Draw(img).ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))


def frame(t, kind):
    u = t / SEC
    zoom = 1.0 + 0.06 * u                         # constant slow push-in
    scale = 2350 * zoom
    years = 50000 * min(1, max(0, (u - 0.12) / 0.76)) if kind == "drift" else 0
    img = background(zoom)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    pos = [project(*moved(s, years), scale) for s in STARS]
    today = [project(s[1], s[2], scale) for s in STARS]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    line_a = {"plain": 0, "lines": min(1, u / 0.3), "group": 0.35, "drift": 0.8, "end": 1}.get(kind, 0)
    if kind == "drift":
        for a, b in LINES:                         # today's shape as a ghost
            ld.line([today[a], today[b]], fill=(120, 150, 200, 70), width=2)
    for a, b in LINES:
        ld.line([pos[a], pos[b]], fill=(140, 180, 255, int(150 * line_a)), width=3)
    for (x, y), s in zip(pos, STARS):
        star(img, x, y, s[3], s[7], glow)
    if kind != "drift":                           # Alcor has no motion data here; leave it out of the drift
        ax, ay = project(ALCOR[1], ALCOR[2], scale)
        star(img, ax, ay, ALCOR[3], (225, 235, 255), glow)
    img = Image.fromarray(np.clip(np.asarray(img, np.int16) + np.asarray(glow.filter(ImageFilter.GaussianBlur(6)), np.int16),
                                  0, 255).astype(np.uint8))
    img = Image.alpha_composite(img.convert("RGBA"), lay)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 30)
    if kind == "group":
        a = min(1, max(0, (u - 0.1) / 0.25))
        for (x, y), s in zip(pos, STARS):
            col = (150, 200, 255, int(230 * a)) if s[8] else (255, 180, 120, int(230 * a))
            d.ellipse([x - 30, y - 30, x + 30, y + 30], outline=col, width=3)
            d.text((x + 38, y - 18), s[0], font=f, fill=(235, 240, 255, int(220 * a)))
    if kind == "drift":
        yr = int(round(years / 1000.0)) * 1000
        d.text((W - 470, 70), f"+{yr:,} years", font=ImageFont.truetype(FONT, 40), fill=(220, 230, 255, 230))
    return img.convert("RGB")


def depth_frame(t):
    """Side view: distance from Earth, the five group stars together near 80 light years, the two outsiders farther."""
    u = t / SEC
    img = background(1.0 + 0.04 * u).filter(ImageFilter.GaussianBlur(1))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    x0, x1 = 300, 1560                              # 0 .. 130 light years (margin for the camera push)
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
    a = min(1, u / 0.25)
    d.rectangle([X(77), 200, X(85), yb - 30], fill=(120, 170, 255, int(40 * a)))
    rows = {"Merak": 250, "Phecda": 330, "Megrez": 410, "Alioth": 490, "Mizar": 570, "Dubhe": 310, "Alkaid": 470}
    for s in STARS:
        x, y = X(s[6]), rows[s[0]]
        star(img, x, y, s[3], s[7], glow)
        d.text((x + 30, y - 16), f"{s[0]}  {s[6]}", font=fs, fill=(235, 240, 255, int(230 * a)))
    img = Image.fromarray(np.clip(np.asarray(img, np.int16) + np.asarray(glow.filter(ImageFilter.GaussianBlur(5)), np.int16),
                                  0, 255).astype(np.uint8))
    return img


def write(name, fn):
    OUT.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
                          str(OUT / f"{name}.mp4")], stdin=subprocess.PIPE)
    for i in range(SEC * FPS):
        p.stdin.write(np.asarray(fn(i / FPS), np.uint8).tobytes())
    p.stdin.close(); p.wait()
    print("wrote", OUT / f"{name}.mp4")


if __name__ == "__main__":
    only = sys.argv[1:]
    jobs = {"sky_plain": lambda t: frame(t, "plain"), "sky_lines": lambda t: frame(t, "lines"),
            "sky_group": lambda t: frame(t, "group"), "sky_depth": depth_frame,
            "sky_drift": lambda t: frame(t, "drift"), "sky_end": lambda t: frame(t, "end")}
    for k, fn in jobs.items():
        if not only or k in only:
            write(k, fn)

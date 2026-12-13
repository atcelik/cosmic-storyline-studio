"""Image-to-video that runs fast on a Mac: a 2.5D camera move from one still.

A depth map splits the picture into near and far; when the camera moves, near parts shift and grow more than far
parts, so a flat image gets real-looking parallax (the "Ken Burns + depth" look of documentaries).
Depth comes from Depth Anything V2 Small (Apache-2.0, ~100 MB, runs on the Mac GPU through PyTorch MPS), or from a
simple brightness/height guess when that model is not installed (good enough for a planet on black space).

Usage: python local/depth_video.py in.png out.mp4 --seconds 8 [--move push_in|pull_out|pan_left|pan_right|orbit_left|orbit_right|rise]
                                  [--strength 0.08] [--parallax 0.025] [--depth auto|model|heuristic] [--save-depth d.png]
This is the default "image to video" of the pipeline: seconds per clip instead of the hours that a real local video
model needs on a 16 GB M1 Pro (see the guide)."""
import argparse, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

_MODEL = None


def depth_model(img_bgr, model_id="depth-anything/Depth-Anything-V2-Small-hf"):
    """Relative depth, 1 = near. Needs: pip install torch transformers (first run downloads the model once)."""
    global _MODEL
    import torch
    from PIL import Image
    from transformers import pipeline
    if _MODEL is None:
        dev = "mps" if torch.backends.mps.is_available() else "cpu"
        _MODEL = pipeline("depth-estimation", model=model_id, device=dev)
    rgb = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    d = np.asarray(_MODEL(rgb)["depth"], np.float32)          # Depth Anything: larger = nearer
    d = cv2.resize(d, (img_bgr.shape[1], img_bgr.shape[0]), interpolation=cv2.INTER_CUBIC)
    return _norm(d)


def depth_heuristic(img_bgr):
    """Bright bodies on dark space are near; in landscapes the bottom of the frame is near."""
    h, w = img_bgr.shape[:2]
    g = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    body = cv2.GaussianBlur((g > max(0.08, np.percentile(g, 60))).astype(np.float32), (0, 0), max(w, h) / 120)
    lum = cv2.GaussianBlur(g, (0, 0), max(w, h) / 60)
    ground = np.linspace(0, 1, h, dtype=np.float32)[:, None].repeat(w, 1)
    dark = float((g < 0.06).mean())                          # mostly black frame = space picture
    d = (0.7 * body + 0.3 * lum) if dark > 0.35 else (0.45 * ground + 0.35 * lum + 0.2 * body)
    return _norm(d)


def _norm(d):
    lo, hi = np.percentile(d, 2), np.percentile(d, 98)
    return np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1).astype(np.float32)


def get_depth(img, mode="auto", log=print):
    if mode in ("auto", "model"):
        try:
            return depth_model(img), "Depth Anything V2 Small"
        except Exception as e:
            if mode == "model":
                raise
            log(f"  depth model not available ({type(e).__name__}); using the brightness guess")
    return depth_heuristic(img), "heuristic"


MOVES = {  # zoom (end/start), x shift, y shift (fractions of the frame), parallax direction (x, y), depth-zoom
    "push_in":     (1.0, 0.0, 0.0, (0.3, 0.15), 1.0),
    "pull_out":    (-1.0, 0.0, 0.0, (-0.3, -0.15), -1.0),
    "pan_left":    (0.25, -1.0, 0.0, (-1.0, 0.0), 0.2),
    "pan_right":   (0.25, 1.0, 0.0, (1.0, 0.0), 0.2),
    "orbit_left":  (0.4, -0.6, 0.0, (-1.6, 0.0), 0.3),
    "orbit_right": (0.4, 0.6, 0.0, (1.6, 0.0), 0.3),
    "rise":        (0.3, 0.0, -0.7, (0.0, -1.2), 0.3),
}


def render(img, depth, out, seconds, fps=30, W=1920, H=1080, move="push_in", strength=0.08, parallax=0.025,
           focus=(0.5, 0.5), crf=17):
    zdir, sx, sy, pdir, dz = MOVES[move]
    n = max(2, int(round(seconds * fps)))
    margin = 1.0 + strength + 2.2 * parallax + 0.02          # enough picture outside the frame for every move
    h0, w0 = img.shape[:2]
    k = max(W * margin / w0, H * margin / h0)
    ww, hh = int(round(w0 * k)), int(round(h0 * k))
    work = cv2.resize(img, (ww, hh), interpolation=cv2.INTER_LANCZOS4 if k > 1 else cv2.INTER_AREA)
    D = cv2.resize(depth, (ww, hh), interpolation=cv2.INTER_LINEAR)
    D = cv2.GaussianBlur(D, (0, 0), max(ww, hh) / 400) - 0.5  # soft edges tear less
    fx = (focus[0] - 0.5) * (ww - W / (1 + strength)) * 0.8
    fy = (focus[1] - 0.5) * (hh - H / (1 + strength)) * 0.8
    cx, cy = ww / 2 + fx, hh / 2 + fy
    u, v = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2, np.arange(H, dtype=np.float32) - H / 2)
    P = parallax * W
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / (n - 1)                                       # linear: still moving at the cut
        tz = t if zdir >= 0 else 1 - t
        s = 1.0 + strength * abs(zdir) * tz + 1e-3
        tx = sx * strength * W * 0.5 * (t - 0.5)
        ty = sy * strength * H * 0.5 * (t - 0.5)
        p = P * (t - 0.5) * 2                                 # parallax swings through zero mid-shot
        bx, by = cx + u / s + tx, cy + v / s + ty
        mx, my = bx, by
        for _ in range(2):                                    # fixed point: sample depth where the pixel comes from
            d = cv2.remap(D, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            zz = 1.0 / (1.0 + dz * strength * 0.6 * d * tz)
            mx = cx + (bx - cx) * zz - p * pdir[0] * d
            my = cy + (by - cy) * zz - p * pdir[1] * d
        frame = cv2.remap(work, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed while writing the depth clip")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image"); ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=8)
    ap.add_argument("--move", default="push_in", choices=list(MOVES))
    ap.add_argument("--strength", type=float, default=0.08)
    ap.add_argument("--parallax", type=float, default=0.025)
    ap.add_argument("--depth", default="auto", choices=["auto", "model", "heuristic"])
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--save-depth")
    a = ap.parse_args()
    img = cv2.imread(a.image, cv2.IMREAD_COLOR)
    if img is None:
        sys.exit(f"cannot read {a.image}")
    d, how = get_depth(img, a.depth)
    if a.save_depth:
        cv2.imwrite(a.save_depth, (d * 255).astype(np.uint8))
    W, H = map(int, a.size.split("x"))
    render(img, d, a.out, a.seconds, a.fps, W, H, a.move, a.strength, a.parallax)
    print(f"{a.out}: {a.seconds}s, {a.move}, depth: {how}")


if __name__ == "__main__":
    main()

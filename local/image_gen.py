"""Text-to-image backends. All run on the Mac itself; nothing is sent to a paid service.

  mflux       FLUX.2 [klein] 4B, 4-bit, on Apple's MLX (default; Apache-2.0 licence, fine for a monetised channel)
  drawthings  the Draw Things app with its API server switched on (Settings > API Server, port 7860)
  comfyui     a ComfyUI workflow you exported in API format (see local/comfy.py)
  placeholder a plain generated picture; for tests and for running the pipeline with AI switched off

Every generated image is cached by (backend, prompt, size, seed): running the episode again does not redo it."""
import base64, hashlib, json, os, shlex, shutil, subprocess, urllib.request
from pathlib import Path

import cv2
import numpy as np

STYLE = ("photorealistic space documentary still, cinematic lighting, high detail, deep black space, "
         "physically plausible, no text, no letters, no watermark, no logo, no people unless named")


def build_prompt(text, style=STYLE):
    return f"{text.strip().rstrip('.')}. {style}"


def _key(*parts):
    return hashlib.sha1(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:12]


def generate(prompt, out, cfg, seed=0, log=print):
    """cfg = studio.json["image"]. Writes `out` (png) and returns (path, generator_name)."""
    out = Path(out)
    backend = cfg.get("backend", "mflux")
    W, H = int(cfg.get("width", 1536)), int(cfg.get("height", 864))
    meta = out.with_suffix(".json")
    key = _key(backend, prompt, W, H, seed, cfg.get(backend, {}))
    if out.exists() and meta.exists() and json.loads(meta.read_text()).get("key") == key:
        return out, json.loads(meta.read_text())["generator"]
    out.parent.mkdir(parents=True, exist_ok=True)
    if backend == "mflux":
        name = _mflux(prompt, out, cfg.get("mflux", {}), W, H, seed, log)
    elif backend == "drawthings":
        name = _drawthings(prompt, out, cfg.get("drawthings", {}), W, H, seed)
    elif backend == "comfyui":
        from comfy import run_workflow
        c = cfg.get("comfyui", {})
        name = run_workflow(c, prompt=prompt, out=out, seed=seed, width=W, height=H, log=log)
    elif backend == "placeholder":
        name = _placeholder(prompt, out, W, H, seed)
    else:
        raise ValueError(f"unknown image backend {backend!r} (mflux, drawthings, comfyui, placeholder)")
    if not out.exists():
        raise RuntimeError(f"{backend} did not write {out}")
    meta.write_text(json.dumps({"key": key, "prompt": prompt, "seed": seed, "generator": name}, indent=1))
    return out, name


def _mflux(prompt, out, c, W, H, seed, log):
    # The command is a template in studio.json, so a renamed flag in a new mflux version is a config edit, not a code edit.
    tmpl = c.get("command") or ["mflux-generate-flux2", "--model", "{model}", "--prompt", "{prompt}",
                                "--width", "{width}", "--height", "{height}", "--steps", "{steps}",
                                "--seed", "{seed}", "--output", "{output}"]
    vals = {"model": c.get("model", "Runpod/FLUX.2-klein-4B-mflux-4bit"), "prompt": prompt, "width": W, "height": H,
            "steps": c.get("steps", 4), "seed": seed, "output": str(out)}
    cmd = [str(x).format(**vals) for x in tmpl]
    cmd[0] = find_tool(cmd[0])
    if not model_cached(vals["model"]):
        log(f"  mflux: model {vals['model']} indiriliyor (yaklaşık 4-5 GB). İlk seferde 10-20 dakika sürebilir; "
            "ilerleme aşağıda görünür. Sonraki görseller hızlıdır.")
    log("  mflux: " + " ".join(shlex.quote(x) for x in cmd[:3]) + " ...")
    r = subprocess.run(cmd)          # output goes straight to the terminal, so download progress is visible
    if r.returncode:
        raise RuntimeError(f"mflux failed (exit {r.returncode}); its message is above")
    return c.get("name", "FLUX.2 [klein] 4B via mflux")


def find_tool(name):
    """A command installed by `uv tool install` lives in ~/.local/bin, which a new Mac shell may not have on PATH yet."""
    if os.path.sep in name or shutil.which(name):
        return name
    for d in ("~/.local/bin", "/opt/homebrew/bin"):
        p = os.path.expanduser(os.path.join(d, name))
        if os.path.exists(p):
            return p
    return name


def model_cached(repo_id):
    """True when the Hugging Face cache already holds this model (so no big download is coming)."""
    hub = Path(os.environ.get("HF_HUB_CACHE") or Path(os.environ.get("HF_HOME", "~/.cache/huggingface")).expanduser() / "hub")
    d = hub.expanduser() / ("models--" + repo_id.replace("/", "--"))
    return d.exists() and any((d / "snapshots").glob("*/*")) if (d / "snapshots").exists() else False


def _drawthings(prompt, out, c, W, H, seed):
    url = c.get("url", "http://127.0.0.1:7860") + "/sdapi/v1/txt2img"
    body = {"prompt": prompt, "negative_prompt": c.get("negative", "text, watermark, logo, cartoon"),
            "width": W, "height": H, "steps": c.get("steps", 8), "seed": seed, "batch_size": 1}
    body.update(c.get("extra", {}))
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=int(c.get("timeout", 900))) as r:
        data = json.loads(r.read())
    Path(out).write_bytes(base64.b64decode(data["images"][0]))
    return c.get("name", "Draw Things (local)")


def _placeholder(prompt, out, W, H, seed):
    rng = np.random.default_rng(int(_key(prompt, seed), 16) % 2**32)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy, r = W * rng.uniform(0.35, 0.65), H * rng.uniform(0.4, 0.6), H * rng.uniform(0.22, 0.34)
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    col = rng.uniform(60, 220, 3)
    shade = np.clip(1.15 - ((x - cx + r * 0.6) ** 2 + (y - cy + r * 0.4) ** 2) ** 0.5 / (2.2 * r), 0.05, 1)
    img = np.zeros((H, W, 3), np.float32)
    inside = d < r
    img[inside] = (col * shade[..., None])[inside]
    glow = np.exp(-np.maximum(d - r, 0) / (0.04 * H))[..., None] * col * 0.35
    img += np.where(inside[..., None], 0, glow)
    for _ in range(700):
        px, py = int(rng.integers(0, W)), int(rng.integers(0, H))
        if not inside[py, px]:
            v = float(rng.uniform(80, 255)); cv2.circle(img, (px, py), 1, (v, v, v), -1, cv2.LINE_AA)
    cv2.imwrite(str(out), np.clip(img, 0, 255).astype(np.uint8))
    return "placeholder (test image, not AI)"

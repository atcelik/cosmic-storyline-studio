"""Minimal ComfyUI client (local server, default http://127.0.0.1:8188). Used for AI video (image-to-video,
text-to-video) and optionally for images.

How to prepare a workflow once:
  1. In ComfyUI open the template you want (e.g. Templates > Video > "Wan 2.2 5B image to video") and run it once by hand.
  2. Menu: Workflow > Export (API). Save it as workflows/<name>.json in this project.
  3. Optional: write placeholders into that file: "{{PROMPT}}", "{{SEED}}", "{{IMAGE}}", "{{WIDTH}}", "{{HEIGHT}}", "{{FRAMES}}".
     Without placeholders the client fills the first positive text box, every seed, and the first LoadImage node.
The output file (video or image) that ComfyUI saves is downloaded to `out`."""
import json, mimetypes, time, urllib.parse, urllib.request, uuid
from pathlib import Path


def _req(url, data=None, headers=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def upload_image(base, path):
    boundary = uuid.uuid4().hex
    p = Path(path)
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{p.name}\"\r\n"
            f"Content-Type: {mimetypes.guess_type(p.name)[0] or 'image/png'}\r\n\r\n").encode() + p.read_bytes() + \
           f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{boundary}--\r\n".encode()
    r = json.loads(_req(f"{base}/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}))
    return r["name"]


def fill(workflow, prompt=None, seed=0, image=None, width=None, height=None, frames=None):
    """Put the values into an API-format workflow (dict of node_id -> {class_type, inputs})."""
    raw = json.dumps(workflow)
    vals = {"{{PROMPT}}": prompt, "{{IMAGE}}": image}
    nums = {"{{SEED}}": seed, "{{WIDTH}}": width, "{{HEIGHT}}": height, "{{FRAMES}}": frames}
    used = False
    for k, v in vals.items():
        if k in raw and v is not None:
            raw = raw.replace(k, json.dumps(v)[1:-1]); used = True
    for k, v in nums.items():
        if f'"{k}"' in raw and v is not None:
            raw = raw.replace(f'"{k}"', str(int(v))); used = True
    wf = json.loads(raw)
    if used:
        return wf
    done_text = done_img = False
    for nid in sorted(wf, key=lambda x: int(x) if str(x).isdigit() else 0):
        node = wf[nid]
        ct, inp = node.get("class_type", ""), node.get("inputs", {})
        title = (node.get("_meta", {}).get("title") or "").lower()
        if prompt and not done_text and ct.startswith("CLIPTextEncode") and "negative" not in title and isinstance(inp.get("text"), str):
            inp["text"] = prompt; done_text = True
        if image and not done_img and ct == "LoadImage":
            inp["image"] = image; done_img = True
        for sk in ("seed", "noise_seed"):
            if sk in inp and isinstance(inp[sk], int):
                inp[sk] = int(seed)
    return wf


def run_workflow(c, prompt=None, out=None, seed=0, width=None, height=None, image=None, frames=None, log=print):
    base = c.get("url", "http://127.0.0.1:8188").rstrip("/")
    wf = json.loads(Path(c["workflow"]).read_text())
    img_name = upload_image(base, image) if image else None
    wf = fill(wf, prompt, seed, img_name, width, height, frames)
    cid = uuid.uuid4().hex
    r = json.loads(_req(f"{base}/prompt", json.dumps({"prompt": wf, "client_id": cid}).encode(),
                        {"Content-Type": "application/json"}))
    pid = r["prompt_id"]
    log(f"  comfyui: queued {pid} ({Path(c['workflow']).name})")
    t0, limit = time.time(), float(c.get("timeout_min", 180)) * 60
    while True:
        h = json.loads(_req(f"{base}/history/{pid}"))
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                raise RuntimeError(f"ComfyUI error: {json.dumps(st.get('messages', []))[-800:]}")
            outs = h[pid].get("outputs", {})
            files = [f for o in outs.values() for k in ("videos", "gifs", "images") for f in o.get(k, [])]
            if files:
                break
        if time.time() - t0 > limit:
            raise TimeoutError(f"ComfyUI did not finish in {limit / 60:.0f} min")
        time.sleep(5)
    f = next((x for x in files if x.get("type") == "output"), files[0])
    q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""), "type": f.get("type", "output")})
    data = _req(f"{base}/view?{q}", timeout=600)
    out = Path(out)
    if out.suffix.lower() != Path(f["filename"]).suffix.lower() and out.suffix.lower() in (".mp4", ".png"):
        tmp = out.with_suffix(Path(f["filename"]).suffix)
        tmp.write_bytes(data)
        import subprocess
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp)] +
                       (["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16"] if out.suffix == ".mp4" else []) + [str(out)], check=True)
        tmp.unlink()
    else:
        out.write_bytes(data)
    log(f"  comfyui: done in {(time.time() - t0) / 60:.1f} min -> {out.name}")
    return c.get("name", f"ComfyUI workflow {Path(c['workflow']).stem}")

"""Run a 3D shot: Blender if it is installed, otherwise the built-in CPU renderer (scripts/space3d.py).
Frames are kept in a folder next to the clip, so a stopped render continues where it stopped."""
import json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MAC_BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"


def find_blender(configured=None):
    """Return a command prefix that runs local/blender_scene.py, or None."""
    for c in (configured, os.environ.get("BLENDER"), MAC_BLENDER, shutil.which("blender")):
        if c and Path(c).exists():
            return [c, "-b", "--factory-startup", "-P", str(HERE / "blender_scene.py"), "--"]
    py = os.environ.get("BPY_PYTHON")        # a Python with `pip install bpy` (Python 3.11)
    if py and Path(py).exists():
        return [py, str(HERE / "blender_scene.py")]
    return None


def frames_to_mp4(frames_dir, out, fps, crf=16):
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", str(Path(frames_dir) / "frame_%05d.png"),
           "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)


def render_blender(spec, out_mp4, blender_cmd, log=print, keep_frames=False):
    out_mp4 = Path(out_mp4)
    work = out_mp4.with_suffix("")
    work = work.parent / f"_{work.name}_frames"
    work.mkdir(parents=True, exist_ok=True)
    spec_p = work / "scene.json"
    old = json.loads(spec_p.read_text()) if spec_p.exists() else None
    if old != spec:                          # the shot changed: old frames are stale
        for f in work.glob("frame_*.png"):
            f.unlink()
        spec_p.write_text(json.dumps(spec, indent=1))
    log(f"  blender: {out_mp4.name} ({spec['duration']} s, {spec['engine']})")
    r = subprocess.run(blender_cmd + [str(spec_p), str(work)], capture_output=True, text=True)
    n = int(round(spec["duration"] * spec["fps"]))
    got = len(list(work.glob("frame_*.png")))
    if r.returncode or got < n:
        tail = (r.stdout + r.stderr)[-1500:]
        raise RuntimeError(f"Blender failed ({got}/{n} frames). Last output:\n{tail}")
    frames_to_mp4(work, out_mp4, spec["fps"])
    if not keep_frames:
        shutil.rmtree(work)
    return out_mp4


def render_space3d(spec3d, out_mp4, draft=False, log=print):
    out_mp4 = Path(out_mp4)
    spec_p = out_mp4.with_name(f"_{out_mp4.stem}_space3d.json")
    spec_p.write_text(json.dumps(spec3d, indent=1))
    log(f"  space3d (CPU): {out_mp4.name} ({spec3d['duration']} s)")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "space3d.py"), str(spec_p), str(out_mp4)] + (["--draft"] if draft else []),
                   check=True)
    return out_mp4

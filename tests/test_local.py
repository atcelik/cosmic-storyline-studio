"""Tests for the local Mac studio (local/ + studio.py). Run: python -m pytest tests/test_local.py -q
They use fake servers and stub commands, so they need no AI model, no network and no Blender."""
import json, os, stat, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "local"))
sys.path.insert(0, str(ROOT / "scripts"))

import comfy, image_gen, planner, scenes, textures  # noqa: E402
from depth_video import depth_heuristic, render  # noqa: E402

SCRIPT = (ROOT / "examples" / "ornek_senaryo.txt").read_text()


def test_body_detection_ignores_comparisons_and_generic_moon():
    assert textures.find_body("fountains higher than any mountain on Earth") is None
    assert textures.find_body("a small white moon called Enceladus") == "enceladus"
    assert textures.find_body("the Moon rises") == "moon"
    assert textures.find_body("reflects the sunlight") is None
    assert textures.find_body("jets of water vapour") is None          # 'io' inside a word


def test_plan_structure_and_tags():
    ep = planner.plan(SCRIPT, "t", {"mix": {"real": 0.5, "3d": 0.3, "ai": 0.2}, "image": {"backend": "mflux"}})
    assert ep["schema_version"] == 2 and len(ep["beats"]) == 3
    s = {x["id"]: x for x in ep["shots"]}
    assert s["S001"]["visual"]["gen"] == {"kind": "3d", "group": "g01", "body": "saturn", "move": "flyby"}
    assert s["S003"]["visual"]["search_query"] == "Enceladus Cassini"      # a tag is used as written
    assert s["S006"]["visual"]["gen"]["kind"] == "ai"
    assert all(b.get("because") for b in ep["beats"][1:])
    for x in ep["shots"]:
        assert 1 <= len(x["voiceover"].split()) <= 30


def test_plan_without_ai_uses_no_ai():
    ep = planner.plan(SCRIPT.replace("[AI:", "[NASA:"), "t", {"image": {"backend": "none"}})
    assert not any(x["visual"].get("gen", {}).get("kind", "").startswith("ai") for x in ep["shots"])


def test_validator_accepts_planned_episode(tmp_path):
    ep = planner.plan(SCRIPT, "t", {"image": {"backend": "mflux"}})
    p = tmp_path / "episode.json"; p.write_text(json.dumps(ep))
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate.py"), str(p)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_three_d_specs(tmp_path):
    sp, credit, real = scenes.blender_spec("saturn", "flyby", 3.0, tmp_path, {"fps": 30, "width": 640, "height": 360},
                                           allow_download=False)
    assert sp["body"]["rings"] and Path(sp["body"]["texture"]).exists() and not real
    s3 = scenes.space3d_spec(sp)
    assert s3["bodies"][0]["radius"] == 100 and len(s3["camera"]["pos"]) == len(sp["camera"]["pos"])


def test_depth_clip(tmp_path):
    img = np.zeros((432, 768, 3), np.uint8)
    cv2.circle(img, (384, 216), 120, (180, 200, 220), -1)
    d = depth_heuristic(img)
    assert d[216, 384] > 0.8 and d[5, 5] < 0.2
    out = render(img, d, tmp_path / "c.mp4", 1.0, 30, 320, 180, "orbit_left", 0.08, 0.03)
    n = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_frames", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip()
    assert int(n) == 30


def test_mflux_command_template(tmp_path):
    stub = tmp_path / "fake-mflux"
    stub.write_text("#!/usr/bin/env python3\nimport sys, cv2, numpy as np\na = sys.argv\n"
                    "o = a[a.index('--output') + 1]; w = int(a[a.index('--width') + 1]); h = int(a[a.index('--height') + 1])\n"
                    "cv2.imwrite(o, np.full((h, w, 3), 90, np.uint8))\n")
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    cfg = {"backend": "mflux", "width": 256, "height": 144,
           "mflux": {"command": [sys.executable, str(stub), "--prompt", "{prompt}", "--width", "{width}", "--height", "{height}",
                                 "--seed", "{seed}", "--output", "{output}"], "name": "stub"}}
    p, name = image_gen.generate("a planet", tmp_path / "a.png", cfg, seed=3)
    assert name == "stub" and cv2.imread(str(p)).shape == (144, 256, 3)
    mtime = p.stat().st_mtime
    image_gen.generate("a planet", tmp_path / "a.png", cfg, seed=3)   # cached: not made again
    assert p.stat().st_mtime == mtime


class Fake(BaseHTTPRequestHandler):
    seen = {}

    def log_message(self, *a):
        pass

    def _send(self, obj, ctype="application/json"):
        data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(200); self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(data)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/upload/image":
            Fake.seen["upload"] = len(body); self._send({"name": "up.png"})
        elif self.path == "/prompt":
            Fake.seen["prompt"] = json.loads(body)["prompt"]; self._send({"prompt_id": "p1"})
        elif self.path == "/sdapi/v1/txt2img":
            import base64
            Fake.seen["dt"] = json.loads(body)
            ok, png = cv2.imencode(".png", np.full((64, 64, 3), 50, np.uint8))
            self._send({"images": [base64.b64encode(png.tobytes()).decode()]})

    def do_GET(self):
        if self.path.startswith("/history/"):
            self._send({"p1": {"status": {"status_str": "success"},
                               "outputs": {"9": {"images": [{"filename": "o.png", "subfolder": "", "type": "output"}]}}}})
        elif self.path.startswith("/view"):
            ok, png = cv2.imencode(".png", np.full((32, 32, 3), 200, np.uint8))
            self._send(png.tobytes(), "image/png")


@pytest.fixture()
def server():
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    th = threading.Thread(target=srv.serve_forever, daemon=True); th.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_comfy_fill_without_placeholders():
    wf = {"3": {"class_type": "KSampler", "inputs": {"seed": 1}},
          "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "old"}, "_meta": {"title": "Positive"}},
          "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "bad"}, "_meta": {"title": "Negative Prompt"}},
          "10": {"class_type": "LoadImage", "inputs": {"image": "x.png"}}}
    out = comfy.fill(wf, "new prompt", 42, "up.png")
    assert out["6"]["inputs"]["text"] == "new prompt" and out["7"]["inputs"]["text"] == "bad"
    assert out["3"]["inputs"]["seed"] == 42 and out["10"]["inputs"]["image"] == "up.png"


def test_comfy_placeholders():
    wf = {"1": {"class_type": "X", "inputs": {"text": "{{PROMPT}}", "seed": "{{SEED}}", "length": "{{FRAMES}}"}}}
    out = comfy.fill(wf, 'say "hi"', 5, frames=49)
    assert out["1"]["inputs"] == {"text": 'say "hi"', "seed": 5, "length": 49}


def test_comfy_roundtrip(server, tmp_path):
    wf = tmp_path / "wf.json"
    wf.write_text(json.dumps({"6": {"class_type": "CLIPTextEncode", "inputs": {"text": ""}},
                              "10": {"class_type": "LoadImage", "inputs": {"image": ""}}}))
    img = tmp_path / "in.png"; cv2.imwrite(str(img), np.zeros((8, 8, 3), np.uint8))
    out = tmp_path / "res.png"
    comfy.run_workflow({"url": server, "workflow": str(wf)}, prompt="p", out=out, seed=1, image=img, log=lambda *a: None)
    assert out.exists() and Fake.seen["prompt"]["10"]["inputs"]["image"] == "up.png"


def test_drawthings_backend(server, tmp_path):
    p, name = image_gen.generate("x", tmp_path / "d.png", {"backend": "drawthings", "width": 64, "height": 64,
                                                             "drawthings": {"url": server}})
    assert p.exists() and Fake.seen["dt"]["width"] == 64


@pytest.mark.skipif(not os.environ.get("BPY_PYTHON") and not Path("/Applications/Blender.app").exists(),
                    reason="no Blender here")
def test_blender_clip(tmp_path):
    from blender_run import find_blender, render_blender
    sp, _, _ = scenes.blender_spec("mars", "approach", 0.2, tmp_path, {"fps": 30, "width": 160, "height": 90,
                                                                       "engine": "CYCLES", "samples": 4}, allow_download=False)
    out = render_blender(sp, tmp_path / "m.mp4", find_blender(), log=lambda *a: None)
    assert out.exists() and out.stat().st_size > 1000


# ---------------------------------------------------------------- Celestia
import celestia_shot  # noqa: E402

MOCK_CELX_API = r"""
shots, pos_log, look_log, printed = 0, {}, {}, {}
local function V(x, y, z) return {x=x, y=y, z=z, getx=function(s) return s.x end, gety=function(s) return s.y end,
                                     getz=function(s) return s.z end} end
local function P(x, y, z)
  local p = {x=x, y=y, z=z}
  function p:addvector(v) return P(self.x + v.x, self.y + v.y, self.z + v.z) end
  function p:vectorto(q) return V(q.x - self.x, q.y - self.y, q.z - self.z) end
  return p
end
local bodypos = P(1000, 0, 0)            -- the body; the Sun sits at the origin, so the Sun is towards -x
local obj = {getposition=function(self, t) return bodypos end}
local sol = {getposition=function(self, t) return P(0, 0, 0) end}
celestia = {}
function celestia:getobserver() return observer end
function celestia:find(n) if n == "Sol" then return sol end if n == "Sol/Saturn" then return obj end return nil end
function celestia:ispaused() return false end
function celestia:pause() end
function celestia:setrenderflags(t) end
function celestia:hidelabel(n) if n == "globulars" then error("unknown label") end end
function celestia:setoverlayelements(t) end
function celestia:newframe(n) return {} end
function celestia:select(o) end
function celestia:gettime() return 2461000.5 end
function celestia:newvector(x, y, z) return V(x, y, z) end
function celestia:print(t, d) printed[#printed + 1] = t end
function celestia:takescreenshot(kind, tag) shots = shots + 1 end
observer = {}
function observer:setframe(f) end
function observer:setfov(f) fov = f end
function observer:setposition(p) pos_log[#pos_log + 1] = p end
function observer:lookat(a, b, u) look_log[#look_log + 1] = b end
function wait(s) end
"""


def _celx(duration=0.5, body="saturn", move="flyby"):
    sp, _, _ = scenes.blender_spec(body, move, duration, Path("/tmp/_t_tex"), {"fps": 30, "width": 1920, "height": 1080},
                                   allow_download=False)
    return sp, celestia_shot.build_script(sp, body, "cstest01")


def test_celestia_script_runs_and_films_every_frame():
    lupa = pytest.importorskip("lupa")
    sp, (text, n) = _celx()
    L = lupa.LuaRuntime()
    L.execute(MOCK_CELX_API)
    fn = L.eval("function(src) local f, err = load(src); if not f then error(err) end; return f() end")
    fn(text)
    g = L.globals()
    assert g.shots == n == 15
    K = 1e6 / 9460730472580.8 * 58232                      # one Saturn radius in micro-light-years
    first = g.pos_log[1]
    d = ((first.x - 1000) ** 2 + first.y ** 2 + first.z ** 2) ** 0.5 / K
    p0 = sp["camera"]["pos"][0]
    assert abs(d - sum(v * v for v in p0) ** 0.5) < 0.05     # same distance from the planet as the planned path
    assert abs(g.fov - 0.5 * 2) < 1.2 and g.fov > 0.3      # a sane vertical field of view in radians


def test_celestia_script_body_missing_is_reported():
    lupa = pytest.importorskip("lupa")
    sp, _ = _celx()
    text, _ = celestia_shot.build_script(sp, "saturn", "cstest02")
    L = lupa.LuaRuntime()
    L.execute(MOCK_CELX_API)
    L.execute('function celestia:find(n) if n == "Sol" then return {getposition=function() return nil end} end return nil end')
    L.eval("function(src) return load(src)() end")(text)
    assert "not found" in L.globals().printed[1] and L.globals().shots == 0


def _fake_launcher(tmp_path, shots_dir, count=None):
    f = tmp_path / "fake_celestia.py"
    f.write_text("import re, sys, cv2, numpy as np\n"
                 "src = open(sys.argv[1]).read()\n"
                 "tag = re.search(r'local TAG = \"(\\w+)\"', src).group(1)\n"
                 "n = src.split('local F = {')[1].split('\\n}')[0].count('{')\n"
                 f"n = {count} if {count!r} is not None else n\n"
                 "for i in range(n):\n"
                 "    img = np.full((900, 1440, 3), (i * 7) % 255, np.uint8)\n"
                 f"    cv2.imwrite('{shots_dir}/screenshot-' + tag + '-%06d.png' % (i + 1), img)\n")
    return [sys.executable, str(f), "{script}"]


def test_celestia_render_with_fake_app(tmp_path):
    shots = tmp_path / "shots"; shots.mkdir()
    sp, _ = _celx(duration=0.4)
    sp.update(width=320, height=180)
    cfg = {"launch": _fake_launcher(tmp_path, shots), "screenshot_dirs": [str(shots)], "first_frame_timeout": 20}
    out = celestia_shot.render(sp, "saturn", tmp_path / "3d_g01.mp4", cfg, log=lambda *a: None)
    probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height,nb_read_frames", "-of", "csv=p=0", str(out)], capture_output=True, text=True)
    assert probe.stdout.strip() == "320,180,12"
    assert not list(shots.glob("*.png"))                   # screenshots were moved out of Celestia's folder


def test_celestia_gives_up_when_nothing_arrives(tmp_path):
    shots = tmp_path / "shots"; shots.mkdir()
    sp, _ = _celx(duration=0.4)
    cfg = {"launch": ["true", "{script}"], "screenshot_dirs": [str(shots)], "first_frame_timeout": 2}
    with pytest.raises(celestia_shot.CelestiaError):
        celestia_shot.render(sp, "saturn", tmp_path / "x.mp4", cfg, log=lambda *a: None)


def test_celestia_unknown_body_goes_to_blender():
    assert not celestia_shot.supported("exoplanet") and celestia_shot.supported("enceladus")
    ep = planner.plan("TITLE: t\nQUESTION: q\n# A\nSaturn rules the outer solar system. [CELESTIA: saturn orbit]\n", "x", {})
    assert ep["shots"][0]["visual"]["gen"]["renderer"] == "celestia"


# ---------------------------------------------------------------- NASA picking (Mac run 2026-12-13: ~1000 px picks failed)
def test_choose_candidates_prefers_large_and_skips_small():
    sys.path.insert(0, str(ROOT))
    import studio
    it = lambda sid, k, w, kind="image": {"id": f"{sid}_c{k}", "shots": [sid], "candidate": k, "status": "ok",
                                         "from_search": True, "orig_width": w, "kind": kind}
    items = [it("S002", 1, 1015), it("S002", 2, 3000), it("S002", 3, 2000),
             it("S003", 1, 1245), it("S003", 2, 1400),
             it("S005", 1, 990), it("S005", 2, 800),
             it("S007", 1, 1280, "video")]
    got = studio.choose_candidates(items, 1920, 1280)
    assert got == {"S002": 2, "S003": 2, "S005": None, "S007": 1}


def test_find_tool_looks_in_local_bin(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    b = tmp_path / ".local" / "bin"; b.mkdir(parents=True)
    f = b / "mflux-generate-flux2"; f.write_text("#!/bin/sh\n"); f.chmod(0o755)
    assert image_gen.find_tool("mflux-generate-flux2") == str(f)
    assert image_gen.find_tool("/x/y") == "/x/y"

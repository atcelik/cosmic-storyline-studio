#!/usr/bin/env python3
"""Cosmic Storyline local studio: one command from a script to a finished mp4, on the Mac itself.

  python studio.py doctor                         which tools are installed and working
  python studio.py new ep02 --script senaryo.txt  plan the shots: episodes/ep02/episode.json (+ plan.txt to read)
  python studio.py make ep02                      voice, visuals, 3D, render, music, captions -> episodes/ep02/build/final.mp4
  python studio.py make ep02 --draft              fast half-size preview (final_draft.mp4)
  python studio.py all ep02 --script senaryo.txt  new + make in one go

Options for make: --jobs N (parallel render processes), --only voice|visuals|render|audio (one stage),
--no-ai (AI images off for this run), --voice dummy (beeps instead of Kokoro, for testing).
Settings: studio.json (copy studio.example.json). Everything is cached: running make again redoes only what changed."""
import argparse, concurrent.futures as cf, json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "local"))
from common import build_timeline, load_config, load_json, save_json  # noqa: E402

PY = sys.executable


def say(*a):
    print(*a, flush=True)


def studio_cfg():
    p = ROOT / "studio.json"
    if not p.exists():
        shutil.copy(ROOT / "studio.example.json", p)
        say("studio.json yoktu, studio.example.json'dan kopyalandı.")
    return merge(load_json(ROOT / "studio.example.json"), load_json(p))


def merge(base, over):
    """Settings: studio.example.json fills in what an older studio.json does not have yet (e.g. new sections)."""
    out = dict(base)
    for k, v in over.items():
        out[k] = merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def run(cmd, what, fatal=True):
    say(f"\n== {what}")
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT)
    if r.returncode:
        if not fatal:
            say(f"UYARI: '{what}' sorun buldu (yukarıda). Taslak olduğu için devam ediliyor; son videodan önce düzeltilmeli.")
            return False
        sys.exit(f"HATA: '{what}' adımı başarısız oldu (çıkış kodu {r.returncode}). Yukarıdaki mesajı okuyun.")
    return True


# ----------------------------------------------------------------- doctor
def doctor(_a=None):
    st = studio_cfg()
    ok = lambda b: "OK  " if b else "YOK "
    say("Araç kontrolü (YOK yazanlar için rehberdeki ilgili adıma bakın):")
    ff = shutil.which("ffmpeg"); say(f"  {ok(ff)} ffmpeg            {ff or 'brew install ffmpeg'}")
    from blender_run import find_blender
    bl = find_blender(st.get("three_d", {}).get("blender_path"))
    say(f"  {ok(bl)} Blender           {bl[0] if bl else 'blender.org > Download > macOS Apple Silicon; yoksa CPU 3D (space3d) kullanılır'}")
    import gaiasky_shot, celestia_shot
    ga = gaiasky_shot.find_app(st.get("gaiasky", {}))
    say(f"  {ok(ga)} Gaia Sky          {ga or 'gaiasky.space > Downloads > macOS dmg (rehber); yoksa 3D sahneler Blender ile çekilir'}")
    try:
        import py4j  # noqa: F401
        pj = True
    except Exception:
        pj = False
    say(f"  {ok(pj)} py4j (Gaia Sky)   {'' if pj else 'pip install py4j'}")
    if st.get("celestia", {}).get("opt_in", False):
        ca = celestia_shot.find_app(st.get("celestia", {}))
        say(f"  {ok(ca)} Celestia          {ca or 'açık ama bulunamadı; studio.json > celestia > enabled: false yapın'}")
    es = shutil.which("espeak-ng"); say(f"  {ok(es)} espeak-ng         {es or 'brew install espeak-ng (Kokoro için)'}")
    try:
        import kokoro  # noqa: F401
        k = True
    except Exception:
        k = False
    say(f"  {ok(k)} Kokoro (ses)      {'' if k else 'pip install kokoro soundfile'}")
    try:
        import piper_tts  # noqa: F401
        pt = True
    except Exception:
        pt = False
    tr = (ROOT / "voices" / "tr_TR-fahrettin-medium.onnx").exists()
    say(f"  {ok(pt)} Piper (Türkçe ses) {'' if pt else 'pip install piper-tts'}"
        f"{'' if not pt or tr else '  (ses modeli ilk Türkçe çalıştırmada iner)'}")
    backend = st.get("image", {}).get("backend", "mflux")
    if backend == "mflux":
        from image_gen import find_tool
        cmd = find_tool((st["image"].get("mflux", {}).get("command") or ["mflux-generate-flux2"])[0])
        m = shutil.which(cmd) or (cmd if Path(cmd).exists() else None); say(f"  {ok(m)} mflux (AI görsel)  {m or 'uv tool install --upgrade mflux'}")
    elif backend == "drawthings":
        say(f"  {ok(_http_ok(st['image'].get('drawthings', {}).get('url', 'http://127.0.0.1:7860')))} Draw Things API")
    else:
        say(f"  --   AI görsel arka ucu: {backend}")
    try:
        import torch
        mps = torch.backends.mps.is_available()
        import transformers  # noqa: F401
        say(f"  {ok(mps)} PyTorch MPS + transformers (derinlik modeli){'' if mps else ' (CPU ile de çalışır, daha yavaş)'}")
    except Exception:
        say("  YOK  torch/transformers: derinlik için basit tahmin kullanılır (pip install torch transformers)")
    if st.get("ai_video", {}).get("enabled"):
        u = st["ai_video"].get("comfyui", {}).get("url", "http://127.0.0.1:8188")
        say(f"  {ok(_http_ok(u))} ComfyUI ({u})")
    f = load_config().get("font_path")
    say(f"  {ok(Path(f).exists())} yazı tipi          {f}")
    say(f"  CPU çekirdeği: {os.cpu_count()}  (render için önerilen --jobs: {max(1, (os.cpu_count() or 4) - 2)})")


def _http_ok(url):
    import urllib.request
    try:
        urllib.request.urlopen(url, timeout=3)
        return True
    except Exception as e:
        return getattr(e, "code", None) is not None


# ----------------------------------------------------------------- new
def new(a):
    from planner import plan
    st = studio_cfg()
    ep_dir = ROOT / "episodes" / a.episode
    ep_dir.mkdir(parents=True, exist_ok=True)
    (ep_dir / "assets").mkdir(exist_ok=True)
    ep_json = ep_dir / "episode.json"
    if ep_json.exists() and not a.replan:
        sys.exit(f"{ep_json} zaten var. Senaryoyu baştan planlamak için --replan ekleyin (elle yaptığınız değişiklikler gider).")
    text = Path(a.script).read_text(encoding="utf-8")
    shutil.copy(a.script, ep_dir / "script.txt")
    if a.no_ai:
        st.setdefault("image", {})["backend"] = "none"
    if getattr(a, "shorts", False):
        st["format"] = "shorts"
    if getattr(a, "lang", None):
        st["lang"] = a.lang
    ep = plan(text, a.episode, st)
    music = _music(st, ep_dir)
    if music:
        ep["music"] = music
    save_json(ep_json, ep)
    write_plan_txt(ep, ep_dir / "plan.txt")
    kinds = {}
    for s in ep["shots"]:
        k = s["visual"].get("gen", {}).get("kind") or ("nasa" if s["visual"].get("search_query") else "file")
        kinds[k] = kinds.get(k, 0) + 1
    est = build_timeline(ep, load_config())["total"]
    fmt = " | dikey 9:16 Shorts (1080x1920)" if ep.get("format", {}).get("name") == "shorts" else ""
    say(f"Plan hazır: {len(ep['shots'])} çekim, yaklaşık {est / 60:.1f} dk ({est:.0f} sn). Dağılım: {kinds}{fmt}")
    if fmt and est > 60:
        say("UYARI: Shorts için 60 saniyeyi geçiyor; senaryoyu kısaltın (YouTube 3 dakikaya kadar Shorts kabul eder, ama 60 sn altı önerilir).")
    say(f"Okumak için: {ep_dir / 'plan.txt'}   Sonraki adım: python studio.py make {a.episode}")


def write_plan_txt(ep, path):
    lines = [f"{ep['episode']['title']}  —  {len(ep['shots'])} shots", ""]
    beats = {b["id"]: b for b in ep["beats"]}
    last = None
    for s in ep["shots"]:
        if s["beat"] != last:
            lines.append(f"\n## {beats[s['beat']].get('chapter') or beats[s['beat']]['name']}")
            last = s["beat"]
        v = s["visual"]
        g = v.get("gen", {})
        what = (f"3D {g['body']} {g['move']}" if g.get("kind") == "3d" else
                f"AI: {g['prompt'][:70]}" if g.get("kind", "").startswith("ai") else
                f"NASA search: {v['search_query']}" if v.get("search_query") else f"file: {v.get('file')}")
        extra = (f"  text: {s['on_screen_text']}" if s.get("on_screen_text") else "") + \
                (f"  pause +{s['pause_after']}s" if s.get("pause_after") else "")
        lines.append(f"{s['id']}  [{what}]{extra}\n      {s['voiceover']}")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def _music(st, ep_dir):
    m = st.get("music") or {}
    if m.get("file"):
        src = Path(m["file"]).expanduser()
        if not src.is_absolute():
            src = ROOT / src
        if src.exists():
            dst = ep_dir / "assets" / f"music{src.suffix}"
            shutil.copy(src, dst)
            return {"file": f"assets/{dst.name}", "credit": m.get("credit", "FILL IN"), "license": m.get("license", "FILL IN"),
                    "gain_db": m.get("gain_db", -20)}
        say(f"UYARI: müzik dosyası bulunamadı: {src}")
    if m.get("generate", True):
        from ambient import make_ambient
        dst = make_ambient(ep_dir / "assets" / "ambient.wav", seconds=90)
        return {"file": f"assets/{dst.name}", "credit": "Ambient pad generated by this pipeline", "license": "own work",
                "gain_db": m.get("gain_db", -22)}
    return None


# ----------------------------------------------------------------- make
def make(a):
    st = studio_cfg()
    cfg = load_config()
    ep_dir = ROOT / "episodes" / a.episode
    ep_json = ep_dir / "episode.json"
    if not ep_json.exists():
        sys.exit(f"{ep_json} yok. Önce: python studio.py new {a.episode} --script senaryo.txt")
    fmt = load_json(ep_json).get("format") or {}
    cfg["width"], cfg["height"] = int(fmt.get("width", cfg["width"])), int(fmt.get("height", cfg["height"]))
    if fmt:
        say(f"Biçim: {fmt.get('name', '')} {cfg['width']}x{cfg['height']}")
    if a.no_ai:
        st.setdefault("image", {})["backend"] = "none"
    only = a.only
    t0 = time.time()
    stage = lambda name: only in (None, name)
    if stage("voice"):
        run([PY, "scripts/validate.py", ep_json], "senaryo kontrolü (yapı)")
        run([PY, "scripts/tts.py", ep_json] + (["--engine", a.voice] if a.voice else []), "seslendirme ve zaman çizelgesi")
    if stage("visuals"):
        visuals(ep_dir, st, cfg, a)
        run([PY, "scripts/validate.py", ep_json, "--assets"], "dosya kontrolü", fatal=not a.draft)
    if stage("render"):
        render_parallel(ep_dir, cfg, a)
    if stage("audio"):
        run([PY, "scripts/audio.py", ep_json] + (["--draft"] if a.draft else []), "ses miksajı (anlatım + müzik, -14 LUFS)")
        run([PY, "scripts/meta.py", ep_json], "altyazı ve açıklama")
    final = ep_dir / "build" / ("final_draft.mp4" if a.draft else "final.mp4")
    if final.exists() and only in (None, "audio"):
        info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate:format=duration",
                               "-of", "compact", str(final)], capture_output=True, text=True).stdout.strip()
        say(f"\nBİTTİ ({(time.time() - t0) / 60:.1f} dk): {final}\n{info}")
        say(f"YouTube açıklaması: {ep_dir / 'build' / 'description.txt'}   Altyazı: {ep_dir / 'build' / 'captions.srt'}")
        unv = [s["id"] for s in load_json(ep_json)["shots"] if s["visual"].get("search_query") and not s["visual"].get("credit_verified")]
        if unv:
            say(f"Not: {len(unv)} NASA görselinin lisansı henüz elle kontrol edilmedi (scripts/mark_verified.py).")


def is_imported(visual):
    """True for a file brought in by scripts/import_visual_batch.py (provenance origin gemini-import)."""
    return (visual.get("provenance") or {}).get("origin") == "gemini-import"


def clear_nasa_bundle(ep_dir):
    """Empty ep/bundle except bundle/gemini (the Gemini intake folder, which a NASA search must never delete)."""
    root = ep_dir / "bundle"
    if not root.exists():
        return
    for child in root.iterdir():
        if child.name == "gemini":
            continue
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child, ignore_errors=True)
        else:
            child.unlink(missing_ok=True)


def visuals(ep_dir, st, cfg, a):
    ep_json = ep_dir / "episode.json"
    ep = load_json(ep_json)
    tl = load_json(ep_dir / "build" / "timeline.json")
    T = {t["id"]: t for t in tl["shots"]}
    need = lambda s: T[s["id"]]["dur"]
    assets = ep_dir / "assets"

    # 1) real NASA pictures for shots that only have a search.
    #    Several candidates per shot; the first one at least `nasa.good_width` wide wins, then the first one that the
    #    validator accepts (config assets.still_min_width_error); a shot with no usable candidate goes to AI/3D below.
    nasa = st.get("nasa", {})
    min_ok = int(cfg["assets"]["still_min_width_error"])
    for s in ep["shots"]:                     # earlier runs may have wired a picture that is too small: search again
        v = s["visual"]
        if v.get("search_query") and v.get("file") and not v.get("credit_verified") and not is_imported(v) and _too_small(ep_dir / v["file"], min_ok):
            say(f"  {s['id']}: önceki NASA görseli çok küçük, yeniden aranıyor")
            v.pop("file", None); v["type"] = "video" if v.get("source_class") == "REAL_VIDEO" else "still"
    save_json(ep_json, ep)
    if nasa.get("search", True) and any(s["visual"].get("search_query") and not s["visual"].get("file") for s in ep["shots"]):
        say(f"\n== NASA görsel araması (images.nasa.gov, çekim başına {int(nasa.get('candidates', 4))} aday)")
        clear_nasa_bundle(ep_dir)                                # never wire candidates from an older search; keeps bundle/gemini
        r = subprocess.run([PY, "scripts/get_assets.py", ep_dir, "--search", "--no-zip", "--top",
                            str(int(nasa.get("candidates", 4)))], cwd=ROOT)
        rep = ep_dir / "bundle" / "report.json"
        if rep.exists():
            picks = choose_candidates(load_json(rep)["items"], int(nasa.get("good_width", 1920)), min_ok)
            wanted = [f"{sid}={k}" for sid, k in picks.items() if k]
            subprocess.run([PY, "scripts/apply_bundle.py", ep_dir, ep_dir / "bundle"] + (["--pick"] + wanted if wanted else []), cwd=ROOT)
            ep = load_json(ep_json)
            for s in ep["shots"]:
                if s["id"] in picks and not picks[s["id"]] and s["visual"].get("search_query"):
                    say(f"  {s['id']}: NASA'da yeterince büyük görsel yok (en az {min_ok} px), başka kaynağa geçiliyor")
                    s["visual"].pop("file", None)
            save_json(ep_json, ep)
        elif r.returncode:
            say("UYARI: NASA araması çalışmadı; bu çekimler AI görsele veya 3D'ye çevrilecek.")
        ep = load_json(ep_json)

    # 2) shots still without a picture: AI image (or a 3D scene if AI is off)
    ai_on = st.get("image", {}).get("backend", "mflux") != "none"
    from textures import find_body
    from planner import MOVE_CYCLE
    for i, s in enumerate(ep["shots"]):
        v = s["visual"]
        is_ai = v.get("gen", {}).get("kind", "").startswith("ai")
        if (v.get("file") or v.get("gen")) and not (is_ai and not ai_on):
            continue
        if ai_on:
            say(f"  {s['id']}: NASA'da bulunamadı -> AI görsel")
            s["visual"] = {"type": "still", "source_class": "GENERATED_VISUAL",
                           "gen": {"kind": "ai", "prompt": v.get("search_query", "") + ", " + s["voiceover"], "seed": 7},
                           "replaced_search": v.get("search_query")}
        else:
            main = [g.get("body") for g in (x["visual"].get("gen", {}) for x in ep["shots"]) if g.get("kind") == "3d"]
            body = find_body(s["voiceover"] + " " + v.get("search_query", "")) or (max(set(main), key=main.count) if main else "exoplanet")
            move = MOVE_CYCLE[(i + 3) % len(MOVE_CYCLE)]
            say(f"  {s['id']}: {'AI kapalı' if is_ai else 'NASA’da bulunamadı'} -> 3D {body} {move}")
            s["visual"] = {"type": "video", "source_class": "OUR_CGI", "credit": "Our 3D visualization",
                           "file": f"assets/3d_fb_{s['id']}.mp4", "gen": {"kind": "3d", "group": f"fb_{s['id']}", "body": body, "move": move}}
    save_json(ep_json, ep)

    # 3) AI images (+ 2.5D motion, or real AI video through ComfyUI)
    from image_gen import STYLE, build_prompt, generate
    from depth_video import get_depth, render as depth_render
    import cv2
    icfg = dict(st.get("image", {}))
    if cfg["height"] > cfg["width"]:                    # vertical video: generate the AI picture upright too
        w0, h0 = int(icfg.get("width", 1536)), int(icfg.get("height", 864))
        icfg["width"], icfg["height"] = min(w0, h0), max(w0, h0)
    mot = st.get("ai_motion", {"mode": "depth"})
    vid = st.get("ai_video", {})
    vid_left = int(vid.get("max_shots", 3))
    moves = ["push_in", "orbit_left", "pull_out", "orbit_right", "rise", "pan_right"]
    ai_shots = [s for s in ep["shots"] if s["visual"].get("gen", {}).get("kind", "").startswith("ai")
                and not is_imported(s["visual"])]     # imported Gemini files are never regenerated
    if ai_shots:
        say(f"\n== AI görseller ({len(ai_shots)} çekim, arka uç: {icfg.get('backend')})")
    for i, s in enumerate(ai_shots):
        v, g = s["visual"], s["visual"]["gen"]
        png = assets / f"ai_{s['id']}.png"
        style = icfg.get("style", STYLE)
        _, name = generate(build_prompt(g["prompt"], style) if style else g["prompt"], png, icfg, seed=int(g.get("seed", 0)), log=say)
        v["generator"] = name
        secs = need(s) + 0.6
        if g["kind"] == "ai_video" and vid.get("enabled") and vid_left > 0:
            out = assets / f"aiv_{s['id']}.mp4"
            if not out.exists():
                from comfy import run_workflow
                say(f"  {s['id']}: ComfyUI ile AI video (yavaş: dakikalar-saatler)")
                try:
                    run_workflow(vid["comfyui"], prompt=g["prompt"], out=out, seed=int(g.get("seed", 0)), image=png, log=say)
                except Exception as e:
                    say(f"  UYARI: AI video olmadı ({e}); 2.5D hareket kullanılıyor")
            if out.exists():
                vid_left -= 1
                d = _duration(out)
                v.update({"type": "video", "file": f"assets/{out.name}", "speed": round(min(1.0, d / secs), 3)})
                s["camera"] = {"move": "push_in", "strength": 0.03, "focus": [0.5, 0.5]}
                continue
        if mot.get("mode", "depth") == "depth":
            out = assets / f"ai_{s['id']}.mp4"
            key = json.dumps([png.stat().st_mtime, round(secs, 3), moves[i % len(moves)], mot, a.draft], sort_keys=True)
            kf = out.with_suffix(".key")
            if not (out.exists() and kf.exists() and kf.read_text() == key):
                img = cv2.imread(str(png))
                d, how = get_depth(img, mot.get("depth", "auto"), log=say)
                W, H = (cfg["width"] // 2, cfg["height"] // 2) if a.draft else (cfg["width"], cfg["height"])
                depth_render(img, d, out, secs, cfg["fps"], W, H, moves[i % len(moves)],
                             float(mot.get("strength", 0.07)), float(mot.get("parallax", 0.022)))
                kf.write_text(key)
                say(f"  {s['id']}: 2.5D hareket ({moves[i % len(moves)]}, derinlik: {how})")
            v.update({"type": "video", "file": f"assets/{out.name}"})
            s["camera"] = {"move": "push_in", "strength": 0.0, "focus": [0.5, 0.5]}
        else:
            v.update({"type": "still", "file": f"assets/{png.name}"})
    save_json(ep_json, ep)

    # 4) 3D scenes (one clip per group of shots, exactly as long as those shots)
    #    order: Gaia Sky (real planets, moons and Gaia star sky, driven from Python) -> [Celestia, only if switched on]
    #           -> Blender -> CPU renderer (space3d)
    from blender_run import find_blender, render_blender, render_space3d
    from scenes import blender_spec, space3d_spec
    td = st.get("three_d", {})
    groups = {}
    for s in ep["shots"]:
        g = s["visual"].get("gen", {})
        if g.get("kind") == "3d":
            groups.setdefault(g["group"], {"gen": g, "shots": []})["shots"].append(s)
    if groups:
        renderer = td.get("renderer", "auto")
        bl = None if renderer == "space3d" else find_blender(td.get("blender_path"))
        live = live_3d_sources(st, renderer)          # [(name, module, cfg)] tried before Blender, in order
        names = [n for n, _, _ in live] + (["Blender"] if bl else ["CPU (space3d)"])
        say(f"\n== 3D sahneler ({len(groups)} klip; sıra: {' > '.join(names)})")
        if renderer == "blender" and not bl:
            sys.exit("studio.json'da renderer=blender ama Blender bulunamadı (three_d.blender_path).")
        sessions = {}
        credits = set()
        try:
            for n, (gid, G) in enumerate(sorted(groups.items())):
                secs = sum(T[s["id"]]["dur"] - T[s["id"]]["trans_d"] for s in G["shots"]) + 1.0
                out = assets / f"3d_{gid}.mp4"
                body = G["gen"]["body"]
                r_cfg = {"fps": cfg["fps"], "width": cfg["width"] // (2 if a.draft else 1),
                         "height": cfg["height"] // (2 if a.draft else 1), "engine": td.get("engine", "EEVEE"),
                         "samples": td.get("samples", 64) // (4 if a.draft else 1)}
                spec, credit, real = blender_spec(body, G["gen"]["move"], secs, ROOT / "textures", r_cfg, seed=n,
                                                  allow_download=td.get("download_textures", True), log=say)
                key = json.dumps(spec, sort_keys=True)
                kf = out.with_suffix(".key")
                cached = out.exists() and kf.exists() and json.loads(kf.read_text()).get("spec") == key
                used = json.loads(kf.read_text()).get("renderer") if cached else None
                if not cached:
                    want = G["gen"].get("renderer")             # [GAIASKY:] / [CELESTIA:] tag: that source first
                    order = sorted(live, key=lambda x: x[0].lower().replace(" ", "") != want)
                    if want == "celestia" and not any(x[0] == "Celestia" for x in order):
                        import celestia_shot
                        if celestia_shot.find_app(st.get("celestia", {})):
                            order = [("Celestia", celestia_shot, st.get("celestia", {}))] + order
                    for name, mod, mcfg in order:
                        if not mod.supported(body):
                            continue
                        try:
                            extra = {}
                            if hasattr(mod, "Session"):          # Gaia Sky: one connection for the whole run
                                if name not in sessions:
                                    sessions[name] = mod.Session(mcfg, log=say)
                                extra["session"] = sessions[name]
                            mod.render(spec, body, out, mcfg, log=say, **extra)
                            used = name.lower().replace(" ", "")
                            break
                        except getattr(mod, "MissingBody", ()) as e:    # only this body is missing: keep the program
                            say(f"  {name}: {e}; bu klip başka kaynakla çekilecek")
                        except Exception as e:   # GaiaSkyError / CelestiaError / anything unexpected
                            say(f"  UYARI: {name} çekimi olmadı ({e}). Bu çalıştırmadaki 3D klipler bundan sonra "
                                f"{'Blender' if bl else 'CPU'} ile yapılacak.")
                            live = [x for x in live if x[0] != name]
                    if not used:
                        if bl:
                            render_blender(spec, out, bl, log=say)
                            used = "blender"
                        else:
                            render_space3d({**space3d_spec(spec), "size": [cfg["width"], cfg["height"]]}, out, a.draft, log=say)
                            used = "space3d"
                    kf.write_text(json.dumps({"spec": key, "renderer": used}))
                credit = SOURCE_CREDITS().get(used, credit)
                credits.add(credit)
                for k, s in enumerate(G["shots"]):
                    s["visual"]["file"] = f"assets/{out.name}"
                    s["visual"]["texture_credit"] = credit
                    if k:
                        s["visual"]["continue"] = True
        finally:
            for s_ in sessions.values():
                s_.close()
        save_json(ep_json, ep)
        for c in sorted(credits):
            say(f"  doku kaynağı: {c}")


def SOURCE_CREDITS():
    import celestia_shot, gaiasky_shot
    return {"gaiasky": gaiasky_shot.CREDIT, "celestia": celestia_shot.CREDIT}


def live_3d_sources(st, renderer="auto"):
    """3D programs tried before Blender, in order. Gaia Sky is on by default; Celestia only when switched on."""
    import celestia_shot, gaiasky_shot
    out = []
    gs, cel = st.get("gaiasky", {}), st.get("celestia", {})
    if renderer in ("auto", "gaiasky") and gs.get("enabled", True) and gaiasky_shot.find_app(gs):
        out.append(("Gaia Sky", gaiasky_shot, gs))
    if renderer == "celestia" or (renderer == "auto" and cel.get("opt_in", False)):
        if celestia_shot.find_app(cel):
            out.append(("Celestia", celestia_shot, cel))
    return out


def _too_small(path, min_w):
    import cv2
    if not path.exists() or path.suffix.lower() in (".mp4", ".mov", ".m4v"):
        return False
    img = cv2.imread(str(path), cv2.IMREAD_REDUCED_GRAYSCALE_2)
    return img is not None and img.shape[1] * 2 < min_w


def choose_candidates(items, good_w=1920, min_w=1280):
    """report.json items -> {shot_id: candidate number or None}. Images: first >= good_w wide, else first >= min_w.
    Videos: first >= 1280 wide, else first >= 960. None = no usable candidate (the shot gets another source)."""
    by = {}
    for it in items:
        if it.get("from_search") and it.get("status") == "ok":
            for sid in it.get("shots", []):
                by.setdefault(sid, []).append(it)
    seen = {sid for it in items if it.get("from_search") for sid in it.get("shots", [])}
    out = {sid: None for sid in seen}
    for sid, cands in by.items():
        cands.sort(key=lambda c: c.get("candidate", 99))
        vid = any(c.get("kind") == "video" for c in cands)
        g, m = (1280, 960) if vid else (good_w, min_w)
        w = lambda c: int(c.get("orig_width") or 0)
        best = next((c for c in cands if w(c) >= g), None) or next((c for c in cands if w(c) >= m), None)
        out[sid] = best.get("candidate") if best else None
    return out


def _duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def render_parallel(ep_dir, cfg, a):
    ep_json = ep_dir / "episode.json"
    tl = load_json(ep_dir / "build" / "timeline.json")
    n = int(round(tl["total"] * cfg["fps"]))
    jobs = a.jobs or max(1, (os.cpu_count() or 4) - 2)
    chunk = max(150, -(-n // (jobs * 2)))
    parts_dir = ep_dir / "build" / ("parts_draft" if a.draft else "parts")
    if parts_dir.exists():
        shutil.rmtree(parts_dir)
    parts_dir.mkdir(parents=True)
    tasks = [(x, min(n, x + chunk)) for x in range(0, n, chunk)]
    say(f"\n== görüntü render: {n} kare, {len(tasks)} parça, {jobs} paralel iş")
    t0 = time.time()

    def one(t):
        out = parts_dir / f"{t[0]:07d}.mp4"
        r = subprocess.run([PY, "scripts/render.py", str(ep_json), "--frames", f"{t[0]}:{t[1]}", "--out", str(out)]
                           + (["--draft"] if a.draft else []), cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"render {t}: {(r.stdout + r.stderr)[-1500:]}")
        return out

    done = 0
    with cf.ThreadPoolExecutor(jobs) as ex:
        futs = [ex.submit(one, t) for t in tasks]
        for f in cf.as_completed(futs):
            f.result()
            done += 1
            el = time.time() - t0
            say(f"  {done}/{len(tasks)} parça  ({el / 60:.1f} dk, kalan ~{el / done * (len(tasks) - done) / 60:.1f} dk)")
    parts = sorted(parts_dir.glob("*.mp4"))
    out = ep_dir / "build" / ("video_draft.mp4" if a.draft else "video_silent.mp4")
    lst = parts_dir / "list.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)
    shutil.rmtree(parts_dir)
    say(f"  görüntü hazır: {out.name} ({n / max(time.time() - t0, 1e-6):.0f} kare/sn)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    for name in ("new", "make", "all"):
        p = sub.add_parser(name)
        p.add_argument("episode")
        if name in ("new", "all"):
            p.add_argument("--script", required=True)
            p.add_argument("--replan", action="store_true")
            p.add_argument("--shorts", action="store_true", help="dikey 9:16 YouTube Shorts (1080x1920)")
            p.add_argument("--lang", help="anlatım dili, ör. tr (Türkçe, yerel Piper sesi)")
        if name in ("make", "all"):
            p.add_argument("--draft", action="store_true")
            p.add_argument("--jobs", type=int, default=0)
            p.add_argument("--only", choices=["voice", "visuals", "render", "audio"])
            p.add_argument("--voice", choices=["kokoro", "piper", "dummy"])
        p.add_argument("--no-ai", action="store_true")
    a = ap.parse_args()
    if a.cmd == "doctor":
        doctor()
    elif a.cmd == "new":
        new(a)
    elif a.cmd == "make":
        make(a)
    else:
        a.only = None
        new(a)
        make(a)


if __name__ == "__main__":
    main()

"""Script text -> episode.json (schema_version 2, the format the render scripts already use).

Script format (plain text, what you ask ChatGPT for; tags are optional):

    TITLE: The Ocean Inside Enceladus
    QUESTION: Could a tiny frozen moon hide the conditions for life?

    # The question
    In 2005, a spacecraft flew past a tiny frozen moon of Saturn. [3D: enceladus flyby]
    What it saw changed where we look for life. [NASA: Enceladus plumes Cassini]

    # The evidence | But the jets were not just ice.
    The jets carried salt, silica and simple organic molecules. [AI: close-up of icy jets lit by the sun]

  # Title | because-line      starts a chapter (the line after | is the "but/therefore" link; optional)
  [NASA: words]                real NASA photo found by search (REAL_PHOTO); [NASA-VIDEO: words] for footage
  [3D: body move]              3D scene, e.g. [3D: saturn flyby]; moves: approach orbit flyby rise pullback drift
                               (filmed in Gaia Sky when it is installed and knows the body, else Blender)
  [GAIASKY: body move]         the same, but always try Gaia Sky first
  [CELESTIA: body move]        the same, but try Celestia first (optional; switch it on in studio.json)
  [AI: prompt]                 text-to-image + 2.5D camera move (internal provenance only)
  [AI-VIDEO: prompt]           real AI video through ComfyUI (slow; only if switched on in studio.json)
  [FILE: assets/x.jpg]         your own file; add a class after a comma: [FILE: assets/sky.mov, OUR_CGI]
  LANG: tr                     (optional) Turkish narration with a local Piper voice; keep tag words in English
  FORMAT: shorts               (optional, near the top) vertical 9:16 YouTube Short, 1080x1920, captions burned in
  [TEXT: 252 km wide]          short on-screen text (a number or a name, <= 6 words) on the shot that holds the
                               sentence just before the tag
  [PAUSE] or [PAUSE: 1.5]      extra silence (seconds, default 1.2) after the sentence just before the tag;
                               a pause also ends the shot there
  SOURCES:                     the source list; it is not narration. Its lines go to the video description
Untagged sentences get a visual automatically, mixed by the shares in studio.json ("mix")."""
import json, re, urllib.request
from pathlib import Path

from textures import BODIES, bodies_in, find_body

TAG = re.compile(r"\[(NASA-VIDEO|NASA|3D|GAIASKY|CELESTIA|AI-VIDEO|AI|FILE)\s*:\s*([^\]]+)\]", re.I)
MARK = re.compile(r"\[(PAUSE|TEXT)(?:\s*:\s*([^\]]*))?\]", re.I)
PAUSE_DEFAULT, PAUSE_MIN, PAUSE_MAX = 1.2, 0.3, 3.0

TERMS = [  # things the NASA library knows well; longest first so "black hole" wins over "hole"
    "james webb", "webb telescope", "hubble", "jwst", "cassini", "voyager", "juno", "galileo probe", "new horizons",
    "perseverance", "curiosity rover", "ingenuity", "apollo", "artemis", "international space station", "iss", "kepler",
    "black hole", "neutron star", "pulsar", "supernova", "nebula", "galaxy", "milky way", "andromeda", "quasar",
    "exoplanet", "comet", "asteroid", "meteor", "aurora", "solar flare", "sunspot", "eclipse", "great red spot",
    "rings", "plume", "geyser", "crater", "volcano", "ice", "ocean", "dust storm", "cosmic microwave background",
    "dark matter", "star cluster", "red giant", "white dwarf", "pillars of creation", "carina", "orion",
]
TERMS += [b for b in BODIES if b != "exoplanet"]
TERMS.sort(key=len, reverse=True)


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'“])", text.strip())
    return [p.strip() for p in parts if p.strip()]


def chunk(sents, max_words=24, min_words=6):
    """Sentences -> shot voice-overs: short sentences join the next one, long ones stay alone."""
    out, cur = [], ""
    for s in sents:
        cand = f"{cur} {s}".strip()
        if cur and len(cand.split()) > max_words:
            out.append(cur); cur = s
        else:
            cur = cand
        if len(cur.split()) >= min_words:
            out.append(cur); cur = ""
    if cur:
        if out and len((out[-1] + " " + cur).split()) <= max_words:
            out[-1] = out[-1] + " " + cur
        else:
            out.append(cur)
    return out


def terms_in(text):
    t = text.lower()
    found = []
    for k in TERMS:
        if re.search(rf"\b{re.escape(k)}\b", t) and not any(k in f for f in found):
            found.append(k)
    return found


def marks(line):
    """Take [PAUSE] and [TEXT: ...] out of a line (visual tags already removed).
    -> (clean text, {words_before: pause_seconds}, [(words_before, text)])"""
    pauses, texts, out, last = {}, [], [], 0
    for m in MARK.finditer(line):
        out.append(line[last:m.start()])
        last = m.end()
        pos = len(" ".join(out).split())
        arg = (m.group(2) or "").strip()
        if m.group(1).upper() == "PAUSE":
            try:
                sec = float(arg.lower().rstrip("s").replace(",", ".")) if arg else PAUSE_DEFAULT
            except ValueError:
                sec = PAUSE_DEFAULT
            pauses[pos] = round(min(max(sec, PAUSE_MIN), PAUSE_MAX), 2)
        elif arg:
            texts.append((pos, arg))
    out.append(line[last:])
    return re.sub(r"\s+", " ", " ".join(out)).strip(), pauses, texts


def parse(text):
    """-> dict(title, question, format, lang, sources=[str],
               chapters=[{title, because, lines:[(text, tag|None, {"pauses": {...}, "texts": [...]})]}])"""
    title, question, fmt, lang, chapters, sources, in_sources = "", "", "", "", [], [], False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if in_sources:
            sources.append(re.sub(r"^[-*•]\s*", "", line))
            continue
        if re.match(r"(SOURCES|KAYNAKLAR)\s*:?\s*$", line, re.I):   # the source list at the end is not narration
            in_sources = True
            continue
        m = re.match(r"(TITLE|QUESTION|FORMAT|LANG|LANGUAGE|DIL|DİL)\s*:\s*(.+)", line, re.I)
        if m:
            k, val = m.group(1).upper(), m.group(2).strip()
            if k == "TITLE": title = val
            elif k == "QUESTION": question = val
            elif k == "FORMAT": fmt = val.lower()
            else: lang = val.lower()[:2]
            continue
        if line.startswith("#"):
            t, _, because = line.lstrip("#").partition("|")
            chapters.append({"title": t.strip(), "because": because.strip(), "lines": []})
            continue
        if not chapters:
            chapters.append({"title": "", "because": "", "lines": []})
        tag = TAG.search(line)
        clean, pauses, texts = marks(TAG.sub("", line))
        if clean:
            chapters[-1]["lines"].append((clean, (tag.group(1).upper(), tag.group(2).strip()) if tag else None,
                                          {"pauses": pauses, "texts": texts}))
    return {"title": title, "question": question, "format": fmt, "lang": lang, "sources": sources,
            "chapters": [c for c in chapters if c["lines"]]}


def line_shots(line, extra):
    """Split one script line into shot voice-overs. A [PAUSE] always ends a shot.
    -> [(voiceover, pause_after_seconds, on_screen_text)]"""
    words = line.split()
    cuts = sorted(p for p in extra["pauses"] if 0 < p < len(words))
    out, start = [], 0
    for end in cuts + [len(words)]:
        if end > start:
            for vo in chunk(sentences(" ".join(words[start:end]))):
                out.append([vo, 0.0, None])
        if out and end in extra["pauses"]:
            out[-1][1] = extra["pauses"][end]
        start = end
    ends, n = [], 0                       # word index where each shot ends
    for vo, _, _ in out:
        n += len(vo.split()); ends.append(n)
    for pos, txt in extra["texts"]:       # the shot holding the word just before the tag (or the first shot)
        i = next((k for k, e in enumerate(ends) if max(pos, 1) <= e), len(out) - 1)
        out[i][2] = txt if out[i][2] is None else out[i][2] + " " + txt
    return [tuple(x) for x in out]


def ask_llm(llm, chapter, vo):
    """Optional: a local model (Ollama) writes a better NASA search and image prompt. Any failure -> None."""
    if not llm.get("enabled"):
        return None
    prompt = ("You plan visuals for a space documentary shot. Narration: \"" + vo + "\" (chapter: " + chapter + "). "
              "Reply only JSON: {\"nasa_query\": \"2-4 words for the NASA Image Library, a real object or mission\", "
              "\"image_prompt\": \"one photorealistic picture that fits, no text\"}")
    try:
        body = json.dumps({"model": llm.get("model", "qwen2.5:7b"), "prompt": prompt, "format": "json", "stream": False}).encode()
        req = urllib.request.Request(llm.get("url", "http://127.0.0.1:11434") + "/api/generate", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            j = json.loads(json.loads(r.read())["response"])
        return {k: str(j[k])[:200] for k in ("nasa_query", "image_prompt") if j.get(k)}
    except Exception:
        return None


CAMERA_CYCLE = [("push_in", [0.5, 0.45]), ("pan_right", [0.5, 0.5]), ("pull_out", [0.5, 0.5]), ("pan_left", [0.5, 0.5]),
                ("push_in", [0.55, 0.5])]
MOVE_CYCLE = ["approach", "flyby", "orbit", "drift", "rise", "pullback"]


def plan(text, ep_id, studio, cfg_tts=None):
    """Return episode dict. studio = studio.json (mix, voice, llm, music)."""
    sc = parse(text)
    if not sc["chapters"]:
        raise ValueError("the script has no narration lines")
    mix = studio.get("mix", {"real": 0.5, "3d": 0.3, "ai": 0.2})
    ai_on = studio.get("image", {}).get("backend", "mflux") != "none"
    if not ai_on:
        mix = dict(mix, ai=0.0)
    llm = studio.get("llm", {})
    beats, shots, used = [], [], {"real": 0, "3d": 0, "ai": 0}
    counts = {}
    for b in bodies_in(sc["title"] + " " + sc["question"]):
        counts[b] = counts.get(b, 0) + 2
    for ch in sc["chapters"]:
        for t, _, _ in ch["lines"]:
            for b in bodies_in(t):
                counts[b] = counts.get(b, 0) + 1
    main = sorted(counts, key=lambda b: -counts[b])          # the episode's subjects, most mentioned first
    group_n, last_body, n = 0, None, 0
    for bi, ch in enumerate(sc["chapters"], 1):
        bid = f"B{bi}"
        b = {"id": bid, "name": ch["title"] or f"Part {bi}", "chapter": ch["title"] or None}
        if bi > 1:
            b["because"] = ch["because"] or "But the story did not end there."
        beats.append({k: v for k, v in b.items() if v is not None})
        chapter_body = find_body(ch["title"] + " " + " ".join(t for t, _, _ in ch["lines"]), main) or (main[0] if main else None)
        for line, tag, extra in ch["lines"]:
            vos = line_shots(line, extra)
            group = None
            for k, (vo, pause, on_text) in enumerate(vos):
                n += 1
                sid = f"S{n:03d}"
                named = find_body(vo, main)
                body = named or last_body or chapter_body
                if named:
                    last_body = named
                kind, arg = (tag if (tag and (k == 0 or tag[0] in ("3D", "GAIASKY", "CELESTIA"))) else (None, None))
                force_renderer = kind.lower() if kind in ("GAIASKY", "CELESTIA") else None
                if force_renderer:
                    kind = "3D"
                if kind in ("AI", "AI-VIDEO") and not ai_on:        # AI switched off: let the mix choose instead
                    kind, arg = None, None
                if kind is None:                              # automatic choice: largest shortfall against the mix
                    total = sum(used.values()) + 1
                    opts = {"real": mix.get("real", 0.5), "3d": mix.get("3d", 0.3) if body else 0.0, "ai": mix.get("ai", 0.2)}
                    if not terms_in(vo) and not body:
                        opts["real"] *= 0.3                   # nothing concrete to search for
                    kind = max(opts, key=lambda x: opts[x] * total - used[x] if opts[x] > 0 else -1e9)
                    kind = {"real": "NASA", "3d": "3D", "ai": "AI"}[kind]
                    arg = None
                hint = ask_llm(llm, ch["title"], vo) if kind in ("NASA", "AI", "NASA-VIDEO") and not arg else None
                cam, focus = CAMERA_CYCLE[n % len(CAMERA_CYCLE)]
                shot = {"id": sid, "beat": bid, "voiceover": vo,
                        "camera": {"move": cam, "strength": 0.06, "focus": focus},
                        "transition_out": {"type": "cut"}}
                if kind in ("NASA", "NASA-VIDEO"):
                    q = arg or (hint or {}).get("nasa_query") or " ".join((terms_in(vo) or ([body] if body else []))[:3]) or "deep space"
                    if not arg and body and body not in q.lower() and len(q.split()) < 3:
                        q = f"{body} {q}"
                    shot["visual"] = {"type": "video" if kind == "NASA-VIDEO" else "still", "search_query": q,
                                      "source_class": "REAL_VIDEO" if kind == "NASA-VIDEO" else "REAL_PHOTO",
                                      "credit": "NASA (filled in by the search)", "source_url": "https://images.nasa.gov",
                                      "credit_verified": False}
                    used["real"] += 1
                elif kind == "3D":
                    if group is None:
                        group_n += 1
                        tb, mv = (arg.lower(), None) if arg else (body or "exoplanet", None)
                        from scenes import parse_tag
                        tbody, tmove = parse_tag(tb)
                        if not arg or not any(m in arg.lower() for m in ("approach", "orbit", "flyby", "rise", "pullback", "drift")):
                            tmove = MOVE_CYCLE[group_n % len(MOVE_CYCLE)]
                        group = {"group": f"g{group_n:02d}", "body": tbody, "move": tmove}
                        if force_renderer:
                            group["renderer"] = force_renderer
                    shot["visual"] = {"type": "video", "source_class": "OUR_CGI", "credit": "Our 3D visualization",
                                      "file": f"assets/3d_{group['group']}.mp4",
                                      "gen": {"kind": "3d", **group}}
                    if k > 0:
                        shot["visual"]["continue"] = True
                    shot["camera"] = {"move": "push_in", "strength": 0.02, "focus": [0.5, 0.5]}
                    used["3d"] += 1
                elif kind in ("AI", "AI-VIDEO"):
                    p = arg or (hint or {}).get("image_prompt") or vo
                    if not arg and body and body not in p.lower():
                        p = f"{p} (the subject is {body.title()})"
                    shot["visual"] = {"type": "still", "source_class": "GENERATED_VISUAL",
                                      "gen": {"kind": "ai_video" if kind == "AI-VIDEO" else "ai", "prompt": p, "seed": 1000 + n}}
                    used["ai"] += 1
                elif kind == "FILE":
                    f, _, cls = (x.strip() for x in arg.partition(","))
                    f = f if f.startswith("assets/") else f"assets/{f}"
                    vid = f.lower().endswith((".mp4", ".mov", ".m4v"))
                    known = ("REAL_PHOTO", "REAL_VIDEO", "PROCESSED_DATA", "SCIENTIFIC_CGI", "ARTIST_CONCEPT", "OUR_CGI", "GENERATED_VISUAL")
                    if cls and cls.upper() not in known:      # no silent fallback: a generated file must not become a photo
                        raise ValueError(f"[FILE: {f}] unknown source class '{cls}'; use one of {', '.join(known)} "
                                         "(AI_GENERATED is retired: generated visuals are GENERATED_VISUAL)")
                    cls = cls.upper() or ("REAL_VIDEO" if vid else "REAL_PHOTO")
                    shot["visual"] = {"type": "video" if vid else "still", "file": f, "source_class": cls,
                                      "credit": "FILL IN: credit" if cls not in ("OUR_CGI", "GENERATED_VISUAL") else "Our own material",
                                      "source_url": "FILL IN: source page", "credit_verified": False}
                    if vid and shots and shots[-1]["visual"].get("file") == f:
                        shot["visual"]["continue"] = True      # same clip as the shot before: pick up where it stopped
                    used["real"] += 1
                if pause:
                    shot["pause_after"] = pause
                if on_text:
                    shot["on_screen_text"] = on_text
                shots.append(shot)
        if shots:
            shots[-1]["transition_out"] = {"type": "crossfade", "duration": 0.6}   # soft change between chapters
    v = studio.get("voice", {})
    ep = {"schema_version": 2,
          "episode": {"id": ep_id, "title": sc["title"] or ep_id, "language": "en",
                      "central_question": sc["question"] or sc["title"] or "What is out there?"},
          "voice": {"engine": v.get("engine", "kokoro"), "voice": v.get("voice", "am_michael"), "speed": v.get("speed", 1.0)},
          "beats": beats, "shots": shots}
    if sc["sources"]:
        ep["sources"] = sc["sources"]
    if shots and shots[-1].get("transition_out"):
        shots[-1]["transition_out"] = {"type": "cut"}
    if (studio.get("format") or sc.get("format") or "").startswith(("short", "9:16", "vertical", "dikey")):
        apply_shorts(ep)
    lang = (studio.get("lang") or sc.get("lang") or "en")[:2]
    if lang != "en":
        apply_language(ep, lang, studio)
    return ep


LANG_VOICES = {"tr": "tr_TR-fahrettin-medium"}   # Piper voices (local, free); Kokoro has no Turkish


def apply_language(ep, lang, studio=None):
    """Narration in another language: Piper voice, captions in that language. NASA searches and AI prompts should
    still be written in English inside the tags ([NASA: ...], [AI: ...])."""
    ep["episode"]["language"] = lang
    pv = ((studio or {}).get("voices") or {}).get(lang) or LANG_VOICES.get(lang)
    if not pv:
        raise ValueError(f"no voice for language '{lang}' (add one under 'voices' in studio.json)")
    ep["voice"] = {"engine": "piper", "voice": pv, "speed": ep.get("voice", {}).get("speed", 1.0)}
    return ep


SHORTS = {"name": "shorts", "width": 1080, "height": 1920}


def apply_shorts(ep):
    """Vertical 9:16 YouTube Short: rendered natively at 1080x1920 (not cropped from 16:9), with burned-in captions
    a few words at a time (render.py), and the Shorts length check (validate.py)."""
    ep["format"] = dict(SHORTS)
    ep["burn_captions"] = True
    ep["caption_words"] = 3
    return ep

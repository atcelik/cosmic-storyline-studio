"""Check a Cosmic Storyline senaryo.txt against the belgesel-senaryo rules.
Usage (from the repo root): python3 skills/belgesel-senaryo/check_script.py senaryo.txt [--short]
--short: a sample or Short of about 1-2 minutes (100-300 words, 1-3 chapters, 2-4 pauses)
Prints FAIL / WARN lines and a summary; exit code 1 when anything FAILs."""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "local"), str(ROOT / "scripts")]
import planner  # noqa: E402
from common import build_timeline, load_config  # noqa: E402
from scenes import MOVES  # noqa: E402
from textures import BODIES  # noqa: E402

HYPE = ["incredible", "incredibly", "mind-blowing", "mind blowing", "shocking", "insane", "terrifying", "mysterious",
        "unbelievable", "you won't believe", "baffled", "jaw-dropping", "astonishing", "epic"]
KNOWN = re.compile(r"\[(NASA-VIDEO|NASA|3D|GAIASKY|CELESTIA|AI-VIDEO|AI|FILE|PAUSE|TEXT)\b", re.I)


def main(path, short=False):
    want_words, want_ch, want_p, want_min = ((100, 300), (1, 3), (2, 4), (0.8, 2.5)) if short else \
        ((1200, 1400), (6, 8), (6, 10), (9.0, 13.0))
    text = Path(path).read_text(encoding="utf-8")
    fails, warns = [], []
    F, W = fails.append, warns.append
    sc = planner.parse(text)
    if not sc["title"]: F("no TITLE: line")
    if not sc["question"]: F("no QUESTION: line")
    if not sc["sources"]: F("no SOURCES: list at the end")
    for s in sc["sources"]:
        if not re.search(r"https?://", s): W(f"source without a URL: {s[:70]}")

    narration = text.split("\nSOURCES:")[0]
    for m in re.finditer(r"\[([^\]]*)\]", narration):
        if not KNOWN.match(m.group(0)):
            F(f"unknown tag {m.group(0)[:40]} (no markers next to claims; sources go in SOURCES)")

    chs = sc["chapters"]
    if not want_ch[0] <= len(chs) <= want_ch[1]: W(f"{len(chs)} chapters (want {want_ch[0]}-{want_ch[1]})")
    words, vis, n_lines, pauses, texts = 0, {}, 0, 0, 0
    real_n, run_key, run_words, uses = 0, None, 0, {}
    for i, ch in enumerate(chs, 1):
        if len(ch["title"].split()) > 5: W(f"chapter {i} title over 5 words: {ch['title']}")
        if i > 1 and not re.match(r"(but|so|therefore)\b", ch["because"], re.I):
            F(f"chapter {i} link must start with But / So / Therefore: '{ch['because'][:50]}'")
        for line, tag, extra in ch["lines"]:
            n_lines += 1
            words += len(line.split())
            pauses += len(extra["pauses"]); texts += len(extra["texts"])
            if not tag:
                F(f"untagged line (every line needs a visual tag): {line[:60]}")
            else:
                vis[tag[0]] = vis.get(tag[0], 0) + 1
                key = (tag[0], tag[1].lower())
                uses[key] = uses.get(key, 0) + 1
                if tag[0] in ("NASA", "NASA-VIDEO") or (tag[0] == "FILE" and re.search(r"REAL_|PROCESSED", tag[1], re.I)):
                    real_n += 1
                lw = len(line.split()) + 3 * len(extra["pauses"])
                run_words = run_words + lw if key == run_key else lw
                run_key = key
                if run_words > 26:            # about 10 s of the same picture
                    W(f"same picture for too long (about {run_words / 2.6:.0f} s): [{tag[0]}: {tag[1]}] - change the view")
                if tag[0] in ("3D", "GAIASKY", "CELESTIA"):
                    t = tag[1].lower().split()
                    if not any(b in t for b in BODIES): F(f"3D body not known: [{tag[0]}: {tag[1]}]")
                    if not any(m in t for m in MOVES): W(f"3D move missing (one is picked for you): [{tag[0]}: {tag[1]}]")
            for _, txt in extra["texts"]:
                if len(txt.split()) > 6: F(f"[TEXT: {txt}] is over 6 words")
            for s in planner.sentences(line):
                if len(s.split()) > 18: W(f"sentence over 18 words ({len(s.split())}): {s[:60]}")
            low = line.lower()
            for h in HYPE:
                if re.search(rf"\b{re.escape(h)}\b", low): W(f"hype word '{h}': {line[:60]}")
            if re.search(r"\bsubscribe\b", low): W("subscribe call: only if the owner asked for it in this video")
            if re.search(r"\bin this video\b", low): W(f"'in this video': {line[:60]}")

    lo, hi = want_words
    if not lo <= words <= hi:
        (F if not lo * 0.8 <= words <= hi * 1.15 else W)(f"{words} narration words (want {lo:,}-{hi:,})")
    tagged = sum(vis.values()) or 1
    ai = vis.get("AI", 0) + vis.get("AI-VIDEO", 0)
    td = vis.get("3D", 0) + vis.get("GAIASKY", 0) + vis.get("CELESTIA", 0)
    real = real_n
    for (k, a), n in uses.items():
        if k != "3D" and n > 2: W(f"[{k}: {a}] used {n} times - each line should show something new")
    if ai / tagged > 0.35: F(f"AI lines {ai}/{tagged} = {ai / tagged:.0%} (max 35 %)")
    elif ai / tagged > 0.20: W(f"AI lines {ai / tagged:.0%} (aim at most 20 %)")
    if td / tagged > 0.6: W(f"3D lines {td / tagged:.0%} (keep about half)")
    if real / tagged < 0.15: F(f"real photo/footage lines {real / tagged:.0%}: a documentary needs real images")
    elif real / tagged < 0.3: W(f"real photo/footage lines {real / tagged:.0%} (keep about half; drawings and AI do not count)")
    if not want_p[0] <= pauses <= want_p[1]: W(f"{pauses} pauses (want {want_p[0]}-{want_p[1]})")
    if texts < (1 if short else 3): W(f"{texts} on-screen texts (about one per chapter)")

    ep = planner.plan(text, "check", {"image": {"backend": "mflux"}})
    est = build_timeline(ep, load_config())["total"] / 60
    if not want_min[0] <= est <= want_min[1]: W(f"estimated {est:.1f} min (want {want_min[0]}-{want_min[1]})")

    for x in fails: print("FAIL ", x)
    for x in warns: print("WARN ", x)
    print(f"\n{words} words, {len(chs)} chapters, {n_lines} lines, {len(ep['shots'])} shots, about {est:.1f} min. "
          f"Visuals: 3D {td}, real {real}, AI {ai} ({ai / tagged:.0%}). Pauses {pauses}, on-screen texts {texts}, "
          f"sources {len(sc['sources'])}.")
    print("Result:", "FAIL" if fails else "PASS", f"({len(fails)} fails, {len(warns)} warnings)")
    return 1 if fails else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(args[0], short="--short" in sys.argv))

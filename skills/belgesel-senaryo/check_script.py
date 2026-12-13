"""Check a Cosmic Storyline senaryo.txt against the belgesel-senaryo rules.
Usage (from the repo root): python3 skills/belgesel-senaryo/check_script.py senaryo.txt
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
KNOWN = re.compile(r"\[(NASA-VIDEO|NASA|3D|CELESTIA|AI-VIDEO|AI|FILE|PAUSE|TEXT)\b", re.I)


def main(path):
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
    if not 6 <= len(chs) <= 8: W(f"{len(chs)} chapters (want 6-8)")
    words, vis, n_lines, pauses, texts = 0, {}, 0, 0, 0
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
                if tag[0] in ("3D", "CELESTIA"):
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

    if not 1200 <= words <= 1400: (F if not 1000 <= words <= 1600 else W)(f"{words} narration words (want 1,200-1,400)")
    tagged = sum(vis.values()) or 1
    ai = vis.get("AI", 0) + vis.get("AI-VIDEO", 0)
    td = vis.get("3D", 0) + vis.get("CELESTIA", 0)
    real = vis.get("NASA", 0) + vis.get("NASA-VIDEO", 0) + vis.get("FILE", 0)
    if ai / tagged > 0.35: F(f"AI lines {ai}/{tagged} = {ai / tagged:.0%} (max 35 %)")
    elif ai / tagged > 0.20: W(f"AI lines {ai / tagged:.0%} (aim at most 20 %)")
    if td / tagged > 0.6: W(f"3D lines {td / tagged:.0%} (keep about half)")
    if real / tagged < 0.3: W(f"real NASA lines {real / tagged:.0%} (keep about half)")
    if not 6 <= pauses <= 10: W(f"{pauses} pauses (want 6-10)")
    if texts < 3: W(f"{texts} on-screen texts (about one per chapter)")

    ep = planner.plan(text, "check", {"image": {"backend": "mflux"}})
    est = build_timeline(ep, load_config())["total"] / 60
    if not 9.0 <= est <= 13.0: W(f"estimated {est:.1f} min (want about 11)")

    for x in fails: print("FAIL ", x)
    for x in warns: print("WARN ", x)
    print(f"\n{words} words, {len(chs)} chapters, {n_lines} lines, {len(ep['shots'])} shots, about {est:.1f} min. "
          f"Visuals: 3D {td}, NASA {real}, AI {ai} ({ai / tagged:.0%}). Pauses {pauses}, on-screen texts {texts}, "
          f"sources {len(sc['sources'])}.")
    print("Result:", "FAIL" if fails else "PASS", f"({len(fails)} fails, {len(warns)} warnings)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

"""Check a Cosmic Storyline senaryo.txt against the single owner-approved writing identity.
Usage: python3 skills/belgesel-senaryo/check_script.py senaryo.txt [--short] [--timeline]
--short: 1-2 minute sample/Short (100-300 words, 1-3 chapters)
--timeline: print estimated timecode for every shot
No visual-source percentage or AI quota is enforced by this checker.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "local"), str(ROOT / "scripts")]
import planner  # noqa: E402
from common import build_timeline, load_config  # noqa: E402
from scenes import MOVES  # noqa: E402
from textures import BODIES  # noqa: E402

HYPE = [
    "incredible", "incredibly", "mind-blowing", "mind blowing", "shocking",
    "insane", "terrifying", "unbelievable", "you won't believe",
    "baffled", "jaw-dropping", "astonishing", "epic",
]
BANNED_OPENING = re.compile(
    r"\b(hello|hi everyone|hey everyone|welcome( back)?|today we|in this video|"
    r"let'?s talk about|merhaba)\b", re.I
)
KNOWN = re.compile(
    r"\[(NASA-VIDEO|NASA|3D|GAIASKY|CELESTIA|AI-VIDEO|AI|FILE|PAUSE|TEXT)\b", re.I
)


def main(path, short=False, timeline=False):
    if short:
        want_words, want_ch, want_p, want_min = (100, 300), (1, 3), (0, 4), (0.8, 2.5)
    else:
        want_words, want_ch, want_p, want_min = (1200, 1400), (6, 8), (4, 12), (8.0, 14.0)

    text = Path(path).read_text(encoding="utf-8")
    fails, warns = [], []
    fail, warn = fails.append, warns.append
    sc = planner.parse(text)

    if not sc["title"]:
        fail("no TITLE: line")
    if not sc["question"]:
        fail("no QUESTION: line")
    if not sc["sources"]:
        fail("no SOURCES: list at the end")
    for source in sc["sources"]:
        if not re.search(r"https?://", source):
            warn(f"source without a URL: {source[:70]}")

    narration = text.split("\nSOURCES:")[0]
    for marker in re.finditer(r"\[([^\]]*)\]", narration):
        if not KNOWN.match(marker.group(0)):
            fail(f"unknown tag {marker.group(0)[:40]} (sources belong in SOURCES)")

    chapters = sc["chapters"]
    if not want_ch[0] <= len(chapters) <= want_ch[1]:
        warn(f"{len(chapters)} chapters (usual range {want_ch[0]}-{want_ch[1]})")

    words = visuals = pauses = texts = lines = 0
    visual_counts = {}
    uses = {}
    last_key = None
    run_words = 0

    for index, chapter in enumerate(chapters, 1):
        if len(chapter["title"].split()) > 5:
            warn(f"chapter {index} title over 5 words: {chapter['title']}")
        if index > 1 and chapter["because"].strip():
            if not re.match(r"(but|so|therefore)\b", chapter["because"], re.I):
                warn(f"chapter {index} link should clarify the transition: {chapter['because'][:60]}")

        for line, tag, extra in chapter["lines"]:
            lines += 1
            words += len(line.split())
            pauses += len(extra["pauses"])
            texts += len(extra["texts"])
            if not tag:
                fail(f"untagged narration line: {line[:70]}")
                continue

            kind, detail = tag[0].upper(), tag[1]
            visuals += 1
            visual_counts[kind] = visual_counts.get(kind, 0) + 1
            key = (kind, detail.lower())
            uses[key] = uses.get(key, 0) + 1
            line_words = len(line.split()) + 3 * len(extra["pauses"])
            run_words = run_words + line_words if key == last_key else line_words
            last_key = key

            if kind in ("3D", "GAIASKY", "CELESTIA"):
                terms = detail.lower().split()
                if not any(body in terms for body in BODIES):
                    fail(f"3D body not known: [{kind}: {detail}]")
                if not any(move in terms for move in MOVES):
                    warn(f"3D move missing (pipeline may choose one): [{kind}: {detail}]")
            if run_words > 26:
                warn(f"same visual for too long (about {run_words / 2.6:.0f}s): [{kind}: {detail}]")

            for _, text_item in extra["texts"]:
                count = len(text_item.split())
                if count > 6:
                    fail(f"[TEXT: {text_item}] is over 6 words")

            for sentence in planner.sentences(line):
                count = len(sentence.split())
                if count > 22:
                    warn(f"sentence over 22 words ({count}): {sentence[:60]}")
            lower = line.lower()
            for hype in HYPE:
                if re.search(rf"\b{re.escape(hype)}\b", lower):
                    warn(f"hype word '{hype}': {line[:60]}")
            if re.search(r"\bsubscribe\b", lower):
                warn("subscribe call: only include it when explicitly requested")
            if re.search(r"\bin this video\b", lower):
                warn(f"'in this video' opening: {line[:60]}")

    if chapters and chapters[0]["lines"]:
        opening = chapters[0]["lines"][0][0]
        if BANNED_OPENING.search(opening):
            fail("opening starts with a greeting or generic introduction; lead with the question, image or contradiction")

    low, high = want_words
    if not low <= words <= high:
        (fail if not low * 0.8 <= words <= high * 1.15 else warn)(
            f"{words} narration words (usual range {low:,}-{high:,})"
        )
    if not want_p[0] <= pauses <= want_p[1]:
        warn(f"{pauses} pauses (flexible guide {want_p[0]}-{want_p[1]})")
    if texts < (1 if short else 3):
        warn(f"{texts} on-screen text moments (use only when they add information)")

    for (kind, detail), count in uses.items():
        if kind not in ("3D", "GAIASKY", "CELESTIA") and count > 2:
            warn(f"[{kind}: {detail}] reused {count} times; consider a new view")

    episode = planner.plan(text, "check", {"image": {"backend": "mflux"}})
    timeline_data = build_timeline(episode, load_config())
    estimated_minutes = timeline_data["total"] / 60
    if not want_min[0] <= estimated_minutes <= want_min[1]:
        warn(f"estimated {estimated_minutes:.1f} min (usual range {want_min[0]}-{want_min[1]})")

    for item in fails:
        print("FAIL ", item)
    for item in warns:
        print("WARN ", item)
    print(
        f"\n{words} words, {len(chapters)} chapters, {lines} narration lines, "
        f"{len(episode['shots'])} shots, about {estimated_minutes:.1f} min. "
        f"Visual methods: {', '.join(f'{k} {v}' for k, v in sorted(visual_counts.items())) or 'none'}. "
        f"Pauses {pauses}, on-screen texts {texts}, sources {len(sc['sources'])}."
    )
    print("Creative identity: Cosmic Storyline unified style")
    print("Result:", "FAIL" if fails else "PASS", f"({len(fails)} fails, {len(warns)} warnings)")

    if timeline:
        beat_names = {beat["id"]: beat.get("chapter") or beat["name"] for beat in episode["beats"]}
        print("\nTIME   LEN   SHOT  VISUAL                               NARRATION")
        last_beat = None
        for shot, timing in zip(episode["shots"], timeline_data["shots"]):
            if shot["beat"] != last_beat:
                print(f"--- {beat_names[shot['beat']]}")
                last_beat = shot["beat"]
            visual = shot["visual"]
            generated = visual.get("gen", {})
            if generated.get("kind") == "3d":
                what = f"3D {generated['body']} {generated['move']}"
            elif generated.get("kind", "").startswith("ai"):
                what = f"Generated visual {generated.get('prompt', '')}"
            elif visual.get("search_query"):
                what = f"NASA {visual['search_query']}"
            else:
                what = f"FILE {visual.get('file')}"
            extra = (f" [TEXT: {shot['on_screen_text']}]" if shot.get("on_screen_text") else "")
            extra += f" [PAUSE {shot['pause_after']}]" if shot.get("pause_after") else ""
            minutes, seconds = divmod(timing["start"], 60)
            print(
                f"{int(minutes)}:{seconds:04.1f} {timing['dur']:4.1f}s {shot['id']}  "
                f"{what[:36]:36} {shot['voiceover'][:60]}{extra}"
            )
    return 1 if fails else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    timeline = "--timeline" in args
    short = "--short" in args
    args = [arg for arg in args if not arg.startswith("--")]
    if not args:
        sys.exit("usage: check_script.py senaryo.txt [--short] [--timeline]")
    sys.exit(main(args[0], short=short, timeline=timeline))

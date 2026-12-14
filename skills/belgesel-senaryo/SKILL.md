---
name: belgesel-senaryo
description: Use when writing, revising or checking an English narration script for a Cosmic Storyline space documentary (about 8-14 minutes, or a 1-2 minute sample), when given a space topic or mystery and asked for a video script, or when a senaryo.txt for studio.py / local/planner.py needs to be written.
---

# Cosmic Storyline documentary script (Barış Özcan style)

Writes an episode in the storytelling style of Barış Özcan: science told through art, design and human
questions, by a curious guide who shares what he found the way you would tell a friend. This is the channel's
only style.

The owner (Ahmet) writes in Turkish. Talk to him in Turkish. The narration is **English** (the channel is
English), unless he asks for a Turkish episode (then add `LANG: tr` at the top).

Owner rules that always hold: AI images at most 35 %; no subscribe or like call unless he asks for it in that
video; nothing next to claims in the narration, sources only in the `SOURCES:` list at the end.

## Core engine

- **Triangle rule:** every topic sits where art + design + science/technology meet. A scientific fact is always
  tied to an artwork, a philosophical question or human psychology. Never bare technical information.
- **Narrator:** not a lecturer. A curious researcher who read, looked and tried things, and tells a friend
  about it with real excitement. The excitement comes from curiosity, never from hype words.
- **Goal:** the viewer feels "what does this have to do with my life and the human story?", not only "what is it".

## Workflow

1. **Plan, then wait.** Show the owner, in Turkish: the topic, the core metaphor (which artwork or everyday
   object is tied to which scientific fact), the hook type, the trigger for phase 2, the cross-discipline bridge,
   the counter-view, the closing image and the concrete action. Wait for his OK unless he said to write straight away.
2. **Research.** Find and open the sources yourself. Order: mission or agency page (NASA, JPL, ESA, ESO, JAXA)
   → peer-reviewed paper → news only to find the first two. Phase 4 needs **two independent sources** for its
   main claim. Read the page itself. A quote (Sagan, Borges, Plato, Emerson, Tolkien…) is used only when you
   found its exact wording on a reliable page; it goes in SOURCES. No source, no fact.
3. **Write** `senaryo.txt` (format below) and `plan.md` (output sections 1, 3 and 4).
4. **Check.** `python3 skills/belgesel-senaryo/check_script.py senaryo.txt --timeline` from the repo root
   (add `--short` for a 1-2 minute sample). Fix every FAIL and fix WARNs unless you can say why. The
   `--timeline` table gives the estimated time codes for `plan.md`.
5. **If you render a draft video,** look at a frame every 2 seconds from start to end before you show it.
6. **Deliver** both files and a short Turkish note: words, estimated minutes, visual shares, and any fact kept
   with softer wording because the source was not exact.

## The five phases (750-1,500 words, about 8-14 minutes)

Each phase is one or more chapters (`# Title | link line`), 5-8 chapters in all.

| Phase | Time | What it does |
|---|---|---|
| 1. Hook | first 30-45 s | One of three openings: a **quote door** (one striking sentence from a writer or thinker, verified); a **micro-moment** (something the viewer did this morning, like switching off an alarm or not looking up at the sky, tied to a universal question); a **body opening** (spread your arms to show one metre, take a deep breath and fill your lungs, as an image of the universe expanding). Never "Hi everyone, today we will look at…", no greeting, no "in this video". |
| 2. Trigger | 45 s - 2 min | Why this story, now: a newly published paper or press release, an anniversary, a real event in the sky, or an experience **the owner** gave you. Never invent a personal experience ("I visited an observatory") the owner did not tell you about. |
| 3. Make the abstract concrete | 2-7 min | **No big number is left bare.** Each one is brought down to a touchable, everyday object (10^-32 s ↔ a grain of rice vs the blink of an eye; the expanding universe ↔ a football rolling on grass). The comparison's own numbers are sourced too. Somewhere in this phase make one **unexpected cultural jump** (The Little Prince's businessman counting stars, the One Ring in The Lord of the Rings, a painting). |
| 4. Two sources and the other side | 7-10 min | The main claim backed by two independent sources; the scientific objections, the history, or a thought experiment ("What if it were the other way round?"). Honest "we don't know yet". Include the narrator's own small questions between sentences: "But what does this have to do with us?", "Wait, did I miss a zero?", "Doesn't that feel strange to you?" |
| 5. Circular ending + action | last 60-90 s | Return to the opening quote, object or question and close the loop. The final words are about human will, curiosity and responsibility, however big the science. End with one small, concrete thing the viewer can do tonight or this week ("Tonight, step outside and find the Big Dipper"). This is not a subscribe call. |

**Short sample or Short (1-2 minutes):** 100-300 words (about 110 for one minute), 1-3 chapters, the same five
phases compressed (hook, one trigger line, one analogy, one honest doubt, loop + action). Check with `--short`.

## Voice and rhythm

- Spoken language, active and warm: "we looked", "let's see", "think about it". No academic passive ("it has been
  observed").
- **Rhythm:** a long, descriptive, literary sentence followed at once by a 2-4 word punch.
  "For billions of years, starlight guided us, set our calendars and showed us the way home. Until now."
  Keep sentences under about 25 words; about one punch per 100 words.
- **Emphasis by slowing down:** before a key fact, a short flat sentence; after it, `[PAUSE]` or `[PAUSE: 1.5]`.
  Use a pause after every big question and every striking number (6-10 per episode).
- Certainty follows the source: measured → "is"; strong evidence → "almost certainly"; possible → "may";
  idea → "one idea is". No hype words (incredible, mind-blowing, shocking, insane, terrifying, unbelievable).

## Output format

### senaryo.txt (what studio.py reads; this is output section 2, the five-phase VO)

```
TITLE: Seven Stars Are Breaking Up
QUESTION: The Big Dipper looks fixed. Is it?

# Look up
"..." a verified quote. [PAUSE] [3D: earth pullback]
...

# Why now | But a new star catalogue changed how I see it.
...

SOURCES:
- Author, book or page: the quote. https://...
- ESA, Gaia DR3: which facts. https://...
```

- `TITLE:`, `QUESTION:`, then chapters `# Title | link`. Title ≤ 5 words (it appears on screen). Every chapter
  after the first has a link line: the natural bridge or question that leads into it.
- Every narration line ends with **exactly one visual tag**. Optional inside a line, right after its sentence:
  `[TEXT: 93 billion ly]` (one number or a 3-4 word label) and `[PAUSE]` / `[PAUSE: 1.5]` (0.3-3 s).
  Write the spec's `[ES 1.5sn]` as `[PAUSE: 1.5]`; that is what the pipeline reads.
- Nothing next to claims. Sources only in `SOURCES:` (publisher, page title, which facts, URL).

### plan.md (output sections 1, 3 and 4)

1. **Title and core metaphor:** which artwork or everyday object is tied to which scientific fact, in two lines.
3. **Time-coded scene plan:** one row per line from `--timeline`: time, visual tag, visual layer (main scene, prop,
   document collage, art/simulation), camera intent (push-in, zoom, profile).
4. **Four-layer audio timeline:** VO; music mood per phase (curiosity: minimal piano or soft electronic pulse;
   tension: slowly rising cello/viola; awe: cinematic piano + strings); SFX per visual (paper rustle, stamp, space
   hum, pen); every silence point. Mark what the pipeline does not do yet (see below).

## Visual direction, adapted to the pipeline

The pipeline has no presenter, camera crew or studio. Translate the spec's visual layers like this:

| Spec layer | What to write |
|---|---|
| Studio, teal & orange | Our 3D (`[3D:]`) and NASA images carry the main scenes. When an `[AI:]` image is needed, put the look in the prompt: "warm amber light in the background, cool blue rim light on the subject, shallow depth of field". |
| Hand holding a prop | An `[AI:]` close-up of a hand holding, folding or pointing at the everyday object of the analogy (no face), or our own drawn prop as `[FILE: assets/x.mp4, OUR_CGI]`. |
| Document collage | Our own still made from a public-domain page or our own text on a dark textured desk, as `[FILE: assets/x.png, OUR_CGI]`. Stamp animations are not in the pipeline yet: plan them in plan.md. |
| Art, cinema, simulation | Public-domain paintings (Van Gogh, Rembrandt…) as `[FILE: assets/x.jpg, REAL_PHOTO]` with the museum and "public domain" in SOURCES. **No film clips** (Interstellar, 2001 and others are copyrighted). Simulations: `[3D:]`. |

| Tag | Use |
|---|---|
| `[3D: body move]` | Our 3D flight (Gaia Sky first, then Blender; `[GAIASKY:]` / `[CELESTIA:]` force one). body: sun mercury venus earth moon mars jupiter saturn uranus neptune europa enceladus titan io pluto exoplanet. move: approach orbit flyby rise pullback drift. Scale journeys: approach / pullback. |
| `[NASA: words]` / `[NASA-VIDEO: words]` | Real photo or footage from images.nasa.gov. 2-5 concrete words: target + mission/instrument. |
| `[AI: prompt]` | AI illustration (disclosed). Props, hands, places nobody photographed. One scene, no text in the image. |
| `[FILE: assets/x, CLASS]` | Our own drawing, collage or a public-domain artwork. |

- **Shot length:** one picture stays 4-6 s, never more than 7 s. Write about one sentence per line (≤ 15 words for
  most lines) so the pipeline cuts often, and give every line a new picture.
- Never the same tag (same words) on more than two lines. Every chapter has at least one real photo or footage.
- Shares: AI ≤ 35 %; real NASA images about half where the topic allows.
- On screen: at most one number or one 3-4 word label per scene (`[TEXT:]`), in the pipeline's clean sans-serif font.
- Camera intent (slow push-in on emotional lines, zoom for scale, profile for data) goes in plan.md; the pipeline
  picks camera moves itself, except 3D moves, which you choose in the tag.

## What the pipeline does not do yet (plan it, do not promise it)

- Music changes per phase: one music bed plays under the whole video (ducked under the voice).
- Cutting the music to silence at a pause: `[PAUSE]` adds silence to the voice only; the bed keeps playing.
- SFX: episode.json takes per-shot sound files, but the script cannot place them; plan them in plan.md.
- Stamp and paper-cut animations, per-line camera choice.

## Common mistakes

| Mistake | Fix |
|---|---|
| "Hi everyone, today we'll look at…" | Open with a quote, a morning moment or a body gesture |
| A personal story the owner never told | Use a real trigger: a new paper, an anniversary, a sky event |
| A big number left bare | Bring it down to an everyday object in the next sentence |
| Pure science with no art, design or human question | Add the bridge (painting, book, design object) |
| Only one source for the main claim | Find the second, independent one, or soften the claim |
| Ending on a fact or "subscribe" | Return to the opening, end on human will, give one small action |
| A film clip or a copyrighted image | Public-domain painting, NASA image, our 3D or our drawing |
| A quote from memory | Find its exact wording on a reliable page, or drop it |

---
name: belgesel-senaryo
description: Use when writing, revising or checking an English narration script for a Cosmic Storyline space documentary (about 11 minutes, or a 1-2 minute sample), when given a space topic or mystery and asked for a video script, when the owner asks for a "Barış Özcan tarzı" script, or when a senaryo.txt for studio.py / local/planner.py needs to be written.
---

# Cosmic Storyline documentary script

Writes `senaryo.txt`: an English narration script for an ~11 minute space-mystery documentary, in the tagged
plain-text format that `python studio.py all epNN --script senaryo.txt` turns into a video (Kokoro voice
`am_michael`, NASA images, Gaia Sky / Celestia / Blender 3D, at most 35 % AI images).

**Core idea:** one big question, one journey to its answer, every big number made human-sized, calm pace with
real silences, and only claims a primary source supports.

The owner (Ahmet) writes in Turkish. Talk to him in Turkish; the script itself is always English.

## Two styles: pick one per episode, never mix

| Owner says | Style | Follow |
|---|---|---|
| nothing about style | **Default** (Xverse base + Bebar Bilim concreteness) | this file |
| "Barış Özcan tarzı" / "Barış Özcan style" | **Barış Özcan** (art + design + science, five phases, 750-1,500 words) | `references/baris-ozcan.md` only; it replaces this file's structure, voice, length and output sections. Check with `--style baris`. |

If it is unclear which style he wants, ask him before planning.

**Rules for both styles:** narration in English (Turkish only when he asks: `LANG: tr`); AI images at most 35 %; no
subscribe or like call unless he asks for it in that video; nothing next to claims, sources only in the `SOURCES:`
list; every line has one visual tag; every chapter has a real photo or footage; no film clips (copyright).

## Workflow

1. **Plan, then wait.** Show the owner, in Turkish, in a few lines: the big question, the spine (scale journey /
   timeline / evidence investigation), 6–8 chapter titles with their But/Therefore links, the three hook moments,
   the Earth connection, and the opening image that returns at the end. Wait for his OK. Skip the wait only when
   he said to write it straight away.
2. **Research.** Find and open the sources yourself (web search + fetch). Order: mission or agency page
   (NASA, JPL, ESA, ESO, JAXA) and press releases → peer-reviewed paper → news only to find the first two, never
   alone. Read the page itself, not a search snippet. Note every number with the page it came from. A fact you
   cannot find on a reliable free page does not go into the script.
3. **Write** `senaryo.txt` in the format below.
4. **Check.** Run `python3 skills/belgesel-senaryo/check_script.py senaryo.txt` (add `--short` for a 1–2 minute
   sample) from the repo root. Fix every
   FAIL; fix WARNs unless there is a reason (say it). Re-run until it passes.
5. **If you render a draft video,** look at a frame every 2 seconds from start to end before you show it, and fix
   repeated or static pictures, jumps and overlapping text first.
6. **Deliver** the file and a short Turkish note: word count, estimated minutes, visual shares, and any fact you
   kept with a softer wording because the source was not exact.

## Output format (what senaryo.txt is, in order)

```
TITLE: The Moon Where It Rains
QUESTION: Titan's methane should have vanished long ago. So why is it still raining?

# A world under orange haze
Line of narration, one to three short sentences. [3D: titan approach]
Next line. [NASA: Titan haze Cassini]

# The landing | But no camera could see through the haze.
...

SOURCES:
- NASA Science, Titan facts: size, temperature, air pressure. https://science.nasa.gov/...
- ESA, Huygens landing: date, descent time. https://www.esa.int/...
```

- `TITLE:` the video title. `QUESTION:` the one big question, as the viewer would ask it.
- `# Chapter title | Link sentence` starts a chapter. Title ≤ 5 words (it appears on screen). From chapter 2 on,
  the link starts with **But**, **So** or **Therefore**, never "And then".
- Each narration line ends with **exactly one visual tag** (table below). Untagged lines are not allowed.
- Optional, inside a line, right after the sentence they belong to:
  - `[TEXT: 5,150 km wide]` on-screen text, one number or one name, ≤ 6 words. Use it for the big numbers,
    about one per chapter.
  - `[PAUSE]` (1.2 s extra silence) or `[PAUSE: 1.5]` (0.3–3 s). After a big reveal or a big scale. 6–10 per video.
- Claims carry **nothing** next to them: no source tags, footnotes or brackets. Sources live only in the
  `SOURCES:` list at the end (it goes to the video description). Each source line: publisher, page title, which
  facts it supports, URL.
- No subscribe/like call unless the owner asked for one in this video.

### Visual tags

| Tag | Use |
|---|---|
| `[3D: body move]` | Our 3D flight (Gaia Sky first, then Blender; `[GAIASKY:]` / `[CELESTIA:]` force one). body: sun mercury venus earth moon mars jupiter saturn uranus neptune europa enceladus titan io pluto exoplanet. move: approach orbit flyby rise pullback drift. Nothing else works. |
| `[NASA: words]` | Real photo searched on images.nasa.gov. 2–5 concrete words: target + mission/instrument (`Titan lakes Cassini radar`, not `beautiful moon`). |
| `[NASA-VIDEO: words]` | Real footage, same rule. |
| `[AI: prompt]` | AI illustration (labelled in the description). Only where no real image or 3D can show it: a surface view nobody photographed, a process. One photorealistic scene, no text in the image. |
| `[FILE: assets/x.jpg, CLASS]` | The owner's own file. Only when he gave one. |

**Every line shows something new.** The same view never stays on screen for more than about 10 seconds; give the
next line a closer look, another angle, a real photo or a diagram. Never reuse one tag (same words) on more than two
lines. Every chapter has at least one real photo or real footage; our own drawings and AI images are not "real".

Shares over the whole script: about half `[3D:]`, about half `[NASA:]`/`[NASA-VIDEO:]`, `[AI:]` ≤ 35 % (aim
≤ 20 %). Put the real photo right after the 3D view of the same thing ("This is the real one.").

## Structure (11 minutes ≈ 1,200–1,400 words)

| Part | Where | What |
|---|---|---|
| Opening | 0–30 s | Strongest image first. First sentence is the big question or what is at stake. By 30 s the viewer knows what will be answered. No greeting, no "in this video". |
| Chapters | 6–8, ~150–220 words each | One step of the journey each. Each ends on a question the next chapter starts answering within 20 s. |
| Hooks | ~25 %, 50 %, 75 % | A reveal, a scale comparison or a surprising sourced number. |
| Earth connection | after the main evidence | Why this matters for life on Earth, for us. |
| Answer | by ~90 % | What we know, what we don't, one new question. Close in ≤ 10 s. The opening image or question returns; the last sentence is a meaning, not a number. |

**Short sample or YouTube Short (1–2 minutes):** 100–300 words (about 110 for one minute), 1–3 chapters,
2–4 pauses, at least one `[TEXT:]`; everything else stays the same (one question, a comparison for each big
number, the opening image returns at the end, sources at the end). Check it with `--short`.

Spines: **scale journey** (near → far, Xverse style), **timeline** (then → now → next), **evidence investigation**
(clue → test → result). Pick one and say which in the plan.

## Voice

Base: calm, flowing, "we" for humanity (Xverse). Explanations: concrete, every big idea tied to an everyday
equivalent or a real moment (Bebar Bilim).

- One idea per sentence, ≤ 18 words, written for the ear. Numbers as they are said ("about 94 degrees above
  absolute zero").
- Every big number gets a human-scale comparison in the next sentence, and that comparison's numbers are sourced too.
- A short, flat sentence before a key fact. Silence (`[PAUSE]`) after it.
- Do not describe what is on screen; add what the picture cannot say.
- At most one descriptive phrase per sentence. No hype words: incredible, mind-blowing, shocking, insane,
  terrifying, mysterious, unbelievable, you won't believe, scientists are baffled.
- Say "we don't know yet" plainly. Speculation is named as speculation and kept to the end. Certainty words
  follow the source: measured → "is"; strong evidence → "almost certainly"; possible → "may"; idea → "one idea is".
- The voice is synthetic: feeling comes from sentence length and pauses, not adjectives.

Good: `Light from the Sun takes about eight minutes to reach us. [PAUSE] So every time we look at it, we see the past.`
Bad: `Incredibly, the mind-blowing light from our star takes a shocking 8.3 minutes to travel 149.6 million km!`

## Turning the script into a video on the Mac

After the script is approved, give the owner these steps **in Turkish**, with the episode name filled in
(a short folder name, lowercase, no spaces, e.g. `kandaki_demir`). The studio lives in `~/cosmic-storyline-studio`
on his MacBook (M1 Pro). Every step runs in Terminal.

1. **Get ready** (every new Terminal window):
   ```
   cd ~/cosmic-storyline-studio
   git checkout script-skill
   source .venv/bin/activate
   ```
2. **Save the script:** copy the whole senaryo.txt text, then
   ```
   mkdir -p episodes/<name>
   pbpaste > episodes/<name>/senaryo.txt
   ```
3. **Check the tools** (optional, once): `python3 studio.py doctor`
4. **Make the video:** `python3 studio.py all <name> --script episodes/<name>/senaryo.txt`
   (add `--draft` for a quick low-resolution draft first). Use `python3`, not `python`.
5. **Result:** `episodes/<name>/build/final.mp4` (the draft: `final_draft.mp4`), with `description.txt`
   (chapters, SOURCES, visual credits) and `captions.srt` in the same folder.

What the studio uses, all on the Mac, free: **Kokoro** voice `am_michael` (Piper for a `LANG: tr` episode);
**NASA** images downloaded by search (needs internet); **mflux** (FLUX.2 klein 4B) for `[AI:]` images;
**Gaia Sky** for `[3D:]` shots (best opened before the run; the studio tries to start it), **Blender** when Gaia Sky
cannot film a shot; ffmpeg for the edit. `FORMAT: shorts` at the top makes a vertical 1080x1920 Short.

**Before publishing:** open `description.txt` and check every NASA image under VISUAL CREDITS on its own page
(credit and licence); some NASA pages carry images owned by others.

**If something fails:**

| Message | Fix |
|---|---|
| `can't open file ... studio.py` | You are in the home folder: `cd ~/cosmic-storyline-studio` |
| `command not found: python` | Use `python3` |
| `pathspec 'script-skill' did not match` | The repo was cloned with one branch: `git remote set-branches origin '*' && git fetch origin`, then `git checkout script-skill` |
| `No module named 'cv2'` (or another module) | The environment is not active: `source .venv/bin/activate` |

## Common mistakes

| Mistake | Fix |
|---|---|
| A fact list with no question driving it | Every chapter must move the one big question forward |
| Numbers without a comparison | Add the everyday equivalent in the next sentence |
| A number from memory or a news site alone | Find it on the agency page or the paper, or cut it |
| A source marker next to a claim | Remove it; the source goes in SOURCES only |
| `[3D: crab nebula flyby]` | Only the listed bodies render; use `[NASA:]` for anything else |
| Ending on "subscribe" or a statistic | End on the returning image and a meaning |
| 1,600+ words | Too fast for this channel; cut to 1,400 |

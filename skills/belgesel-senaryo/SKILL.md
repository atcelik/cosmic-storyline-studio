---
name: belgesel-senaryo
description: Write, research, revise and quality-check English Cosmic Storyline space documentary scripts and Shorts using the single owner-approved Cosmic Storyline creative identity.
---

# Cosmic Storyline — unified documentary writing system

This is the **only** writing identity for every Cosmic Storyline episode. Do not offer style modes, ask the owner to choose a creator, or switch to a separate reference style. Long documentaries and Shorts use the same creative DNA; only their length and structure scale changes.

The owner communicates in Turkish. Discuss plans, research findings and production notes in Turkish. The finished narration is English by default; use Turkish only when the owner explicitly requests `LANG: tr`.

## 1. Creative identity

Cosmic Storyline combines three complementary craft principles into one original identity:

- **Curiosity-led storytelling:** open with a question, image, contradiction or human-scale moment. Build a clear narrative spine, use cause and effect, create emotional meaning, and return to the opening idea for a satisfying payoff.
- **Scientific depth and clarity:** research before writing. Explain difficult ideas with precise, understandable language and useful analogies. Distinguish measurements, established findings, interpretations, hypotheses and unknowns. Never manufacture certainty.
- **Cinematic visual storytelling:** write for a visual journey with scale, atmosphere, purposeful reveals and memorable scene transitions. Every visual beat must deepen the story rather than decorate it.

These are high-level principles, not permission to imitate any channel or creator. Never copy a creator's voice, likeness, persona, signature phrasing, thumbnail, episode structure or shot-by-shot expression. The result must feel unmistakably like Cosmic Storyline.

**Audience promise:** the viewer becomes curious, understands something genuinely difficult, and finishes with a feeling or question that stays with them.

## 2. Non-negotiable writing principles

- One central question and one coherent journey per episode.
- Every chapter advances the question; no disconnected fact lists.
- Every important number receives a comprehensible comparison or explanation. Source the comparison too.
- Narration is natural spoken English, generally using “we” when speaking about humanity.
- Prefer active verbs, concrete images and clear sentences. Vary sentence length deliberately; use short lines and pauses for emphasis without forcing a formula.
- No greetings, “in this video” introductions, empty hype or invented personal anecdotes.
- No subscribe/like call unless the owner explicitly requests one.
- Claims have no inline citations or source markers. Put references only in the final `SOURCES:` block.
- Every narration line has exactly one visual instruction tag.
- Do not describe what the viewer can already see; narration should add meaning, context or tension.
- Keep the difference between what is observed, inferred, simulated and unknown explicit in the research and wording.

## 3. Workflow

1. **Understand the topic.** Identify the central mystery/question, why it matters, the strongest visual opening, the narrative spine, the evidence needed, the human/Earth connection and the closing payoff.
2. **Research before scripting.** Prioritise mission/science agencies (NASA, JPL, ESA, ESO, JAXA), instrument and mission archives, peer-reviewed papers and original datasets. Use news coverage only as a route to primary sources. Open and inspect sources, not just snippets. Record URLs and which claims each source supports. If evidence is weak, soften or remove the claim.
3. **Build the story.** Choose one main structure: a scale journey, a timeline, or an evidence investigation. Use 6–8 chapters for a long documentary; Shorts compress the same story logic into 1–3 chapters.
4. **Plan visuals alongside the narration.** For every line decide what the viewer should see, why that visual is best, what the camera does, and how it connects to adjacent shots. Do not create a pile of images first and retrofit the story afterwards.
5. **Write** `senaryo.txt` in the format below. The owner may ask for the script directly; otherwise provide a concise Turkish story outline for approval before a full script.
6. **Check.** Run `python3 skills/belgesel-senaryo/check_script.py senaryo.txt` from the repository root. Add `--short` for a 1–2 minute sample/Short and `--timeline` to print shot timecodes. Fix every FAIL and review every WARN.
7. **Review visual quality.** If a draft is rendered, inspect the full video and representative frames throughout. Check scientific integrity, visual quality, continuity, camera movement, lighting, composition, pacing, text and sound before delivery.
8. **Deliver.** Provide the script, source list, estimated duration, chapter outline and any uncertainty that affected wording. Do not claim a render or test that was not actually run.

## 4. Script format

```text
TITLE: The Moon Where It Rains
QUESTION: Titan's methane should have vanished long ago. So why is it still raining?

# A world under orange haze
On a moon of Saturn, it rains. [3D: titan approach]
Not water. The rain is methane. [NASA: Titan clouds Cassini]

# The hidden cycle | But the clouds are only the beginning.
...

SOURCES:
- NASA Science, Titan facts: size, temperature and atmosphere. https://science.nasa.gov/...
- ESA, Huygens landing: date and descent. https://www.esa.int/...
```

- `TITLE:` is the video title. `QUESTION:` is the single question the viewer wants answered.
- Start each chapter with `# Chapter title`. A link line may follow the title after `|`; from chapter two onward it should make the causal or narrative connection clear (often “But”, “So” or “Therefore”), without forcing a mechanical template.
- Every narration line ends with exactly one visual tag.
- Optional `[TEXT: ...]` places a short, useful on-screen phrase/number on the relevant shot (maximum 6 words).
- Optional `[PAUSE]` or `[PAUSE: 1.5]` adds silence after a reveal or important thought (0.3–3 seconds). Use silence intentionally, not as a quota.
- Put sources only in `SOURCES:` at the end. Each entry should include publisher, page/paper title, supported facts and URL.
- The planner passes the `SOURCES:` block into the video description.

## 5. Visual instruction tags

| Tag | Purpose |
|---|---|
| `[3D: body move]` | A scene rendered by the existing 3D pipeline. Use supported body names and camera moves from the project. |
| `[GAIASKY: body move]` / `[CELESTIA: body move]` | Explicitly select the named 3D source where supported. |
| `[NASA: words]` | Search for a real still image. Use 2–5 concrete terms including target and mission/instrument where possible. |
| `[NASA-VIDEO: words]` | Search for authentic video footage. |
| `[AI: prompt]` | Request an illustrative generated visual when it is the best way to tell that part of the story. Describe one coherent scene, composition, lighting, lens/camera intent and scientifically relevant details. Do not request text in the image. This is an internal production instruction, not an on-screen label. |
| `[AI-VIDEO: prompt]` | Request generated motion only when the current pipeline supports it and the shot benefits from it. |
| `[FILE: assets/x, CLASS]` | Use an existing supplied/local asset with its correct provenance class. |

There is **no fixed percentage, quota or target** for generated visuals, real archive footage or 3D. Decide shot by shot based on narrative need, scientific integrity, visual quality, licensing and available resources. Do not force a source mix to satisfy a ratio. The existing 3D/real-imagery mix is a flexible creative option, not a mandatory split.

Internal production tags and provenance metadata are not visible labels. Never add an AI-specific badge, watermark or corner label to the finished video. Never present a generated reconstruction, simulation or artist concept as a real telescope/spacecraft photograph or direct observation. Use a neutral contextual description when the audience needs to know a scene is an illustration or reconstruction.

## 6. Cinematic visual quality bar

A shot is not ready merely because an image exists or its resolution is high. Design and review:

- **Composition:** strong focal point, readable silhouette, deliberate framing and foreground/midground/background separation.
- **Lighting:** coherent direction, believable illumination, controlled highlights and visible shadow detail.
- **Depth and scale:** credible scale cues, spatial layers and perspective that help the viewer understand the subject.
- **Camera:** purposeful establishing shots, approaches, fly-throughs, orbits, close-ups and reveals. Motion must serve the story.
- **Continuity:** keep spacecraft, planets, environments, colour, geometry, lighting and scale consistent across connected shots.
- **Scientific plausibility:** do not distort orbital geometry, relative scale, physical behaviour or observed features for spectacle.
- **Photorealism where appropriate:** avoid plastic, toy-like or synthetic-looking output when the scene is meant to read as photographic. Diagrams and concepts should look intentionally designed, not falsely documentary.
- **Shot progression:** avoid slideshow pacing, repetitive framing and unmotivated movement. Each new shot should add information, scale, emotion or a new point of view.

Prefer real mission imagery and data when they provide the strongest evidence. Use scientific CGI, original 3D, artist concepts or generated illustrations when they better explain a process, show an unobservable event, or create a controlled cinematic view. Make the source nature clear in project records and narration context without adding AI-specific on-screen labels.

## 7. Narrative structure and pacing

### Long documentary
- Target roughly 1,200–1,400 narration words for an approximately 11-minute episode; adjust when the story genuinely needs a different length.
- Usually 6–8 chapters. Each chapter adds a new step in the investigation or journey.
- Open with the strongest question, contradiction or image. Establish what is at stake early.
- Place meaningful discoveries and scale comparisons throughout, not all in the opening.
- Connect the science to Earth, life or human understanding where that connection is real and relevant.
- Answer the central question near the end. Separate what is known from what remains uncertain.
- Return to the opening image/question for a memorable payoff. End on meaning or a new question, not a list of facts.

### Short / sample
- Usually 100–300 words, approximately 1–2 minutes, 1–3 chapters.
- Keep the same single-question, evidence-first, cinematic story identity.
- Use one strong opening, one clear discovery/explanation, and a concise payoff.
- Do not compress so aggressively that scientific qualifications become misleading.

## 8. Voice and scientific integrity

- Spoken, clear, warm and confident without sounding like a lecturer or a hype trailer.
- Use an analogy when it genuinely clarifies scale or an abstract process; do not force an analogy for every sentence.
- Certainty follows evidence: measured/observed → “is”; strong evidence → “almost certainly”; possible → “may”; hypothesis → “one possibility is”.
- Say “we do not know yet” when that is the honest answer.
- Avoid unsupported absolutes, false precision and invented quotes.
- Keep claims traceable to the `SOURCES:` block. Do not cite a source that does not support the attached claim.
- No copyrighted film clips or unlicensed artwork. Verify reuse terms for each external asset before publication.

## 9. Mac production handoff

The existing pipeline remains the production route. Do not replace it with a parallel renderer.

After the script is approved, the owner can run from Terminal:

```bash
cd ~/cosmic-storyline-studio
source .venv/bin/activate
python3 skills/belgesel-senaryo/check_script.py episodes/<name>/senaryo.txt --timeline
python3 studio.py all <name> --script episodes/<name>/senaryo.txt
```

Use `--short` for checking a Short. Use `--draft` for a quick draft render. `FORMAT: shorts` in the script selects the existing vertical format. The final output location and active Mac dependencies must be confirmed from the current project runbook; do not assume a command succeeded because it was suggested.

## 10. Common failure modes

| Failure | Correction |
|---|---|
| A fact list with no central question | Rebuild the chapter order around one question and a clear journey. |
| A number with no explanation | Add a useful scale comparison and source it. |
| A dramatic claim supported only by news coverage | Find the agency source, paper or dataset, or soften/remove the claim. |
| Generated imagery presented as archival evidence | Reframe it as an illustration/reconstruction in the story and project records. |
| Visually impressive but scientifically wrong scene | Correct the geometry/physics or choose a different visual method. |
| Repeated shot composition or random camera movement | Redesign the storyboard and motivate each camera move. |
| A separate creator imitation mode | Do not use one. All episodes follow this single Cosmic Storyline identity. |

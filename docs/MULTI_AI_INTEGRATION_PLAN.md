# Cosmic Storyline Multi-AI Integration Plan

Status: discovery baseline; implementation not yet started.
Base branch: `mac-local`
Working branch: `multi-ai-foundation`

## Purpose

Add a controlled multi-AI production coordination layer without replacing the existing local Mac production pipeline. The existing `studio.py`, `local/planner.py`, asset acquisition, validators, renderers, audio and metadata stages remain the production foundation.

## Current repository facts

- The current Mac-local workflow is documented in `docs/MAC_LOCAL.md`.
- The production entry point is `python studio.py all epNN --script senaryo.txt`.
- Existing source classes include real archive media, scientific visualizations, original CGI and `AI_GENERATED`.
- The Mac-local `AGENTS.md` allows AI imagery/video only under `AI_GENERATED`, with disclosure and a 35% validator warning. Real NASA/ESA/ESO/JAXA media remains the first choice.
- The existing project requires source-backed factual claims, per-asset credit verification, owner approval gates and no automatic publication.
- The Mac-local branch is newer than `ep02-scaffold` for the local studio workflow and is the base for this integration branch.

## Existing work that must not be duplicated

- Open PR #1: optional manual private YouTube upload workflow. It is not automatic publishing.
- Open PR #2: documentary script skill, pause/text tags, source-list propagation and Big Dipper sample. Its base is `mac-local`; do not recreate these changes.
- Existing production modules and their tests remain authoritative. New orchestration should call or adapt existing contracts rather than introduce a parallel renderer.

## Target responsibility model

### Claude — production coordinator and implementer
- Coordinate research, approved story/script, storyboard and shot-level asset requirements.
- Prepare structured image briefs and map returned assets to stable shot IDs.
- Run the existing local production stages, report failures and propose scoped fixes.
- Update project documentation only through the change-control process.

### Gemini — image generation operator
- Generate image batches of up to five assets, not forced batches of exactly five.
- Preserve shot IDs and the approved shared visual identity.
- Supply a manifest, prompts and batch report with each package.
- AI-generated imagery must use the existing `AI_GENERATED` class, be disclosed, and remain subject to the existing share limit and source-first policy.
- Scientific diagrams with numeric/geometric meaning must be generated from verified structured data, not treated as factual merely because an image model rendered them.

### ChatGPT — architecture, scientific review and quality oversight
- Handle architecture decisions, high-impact scientific checks, consistency reviews and exceptional arbitration.
- The routine production pipeline must not depend on ChatGPT availability or usage limits.
- The owner retains final approval and publishing authority.

## Confirmed reference channels and their contribution

The owner has confirmed these three references:

1. **Xverse Studios** — https://www.youtube.com/@xverse.studios
   - Contribution: the closest genre and format reference for Cosmic Storyline: cinematic science/space documentaries organized around a strong central question.
   - Borrow as principles: cinematic scale, curiosity-led titles and openings, visualizing engineering/science, and making discoveries feel like a journey.
   - Do not copy its scripts, thumbnails, shot sequences, branding or distinctive creative expression.

2. **Barış Özcan** — https://www.youtube.com/@Bar%C4%B1%C5%9F%C3%96zcan
   - Contribution: story architecture and meaning-making.
   - Borrow as principles: begin with an intriguing question or ordinary detail, connect facts through a coherent narrative, use accessible analogies, and create a memorable realization/payoff.
   - The creator explicitly states that his voice, image, writing style and personality are not licensed for AI cloning or imitation. Do not imitate his voice, likeness, persona, or distinctive writing style. Learn only general storytelling principles.

3. **Bebar Bilim** — https://www.youtube.com/@bebarbilim
   - Contribution: scientific explanation, research discipline and educational clarity.
   - Borrow as principles: explain complex concepts accessibly, connect experiments and scientific history to the question, distinguish evidence from speculation, and provide detailed bibliographies/source trails.
   - Its public channel and website emphasize science-based content, research and bibliographies. These are process principles, not a template to copy.

### Unified Cosmic Storyline synthesis

The channels are not three competing styles. Their complementary strengths become one original identity:

- **Xverse:** cinematic documentary execution and visual scale.
- **Barış Özcan:** narrative curiosity, human meaning and memorable conceptual connections.
- **Bebar Bilim:** scientific depth, explanatory clarity and transparent sourcing.

Cosmic Storyline's own identity remains an English-language global space documentary brand, with NASA/ESA/ESO/JAXA archival material and scientifically grounded 3D/CGI as primary visual foundations. Cinematic AI imagery is a controlled supporting tool, not a replacement for authentic evidence.

### Initial Style DNA — draft for owner review

- Opening: pose one compelling, specific question; establish stakes quickly; avoid generic hype.
- Story: build a causal journey with escalating discoveries, not a disconnected list of facts.
- Explanation: introduce a clear everyday analogy when scale or abstraction makes a concept difficult; state where the analogy breaks.
- Visuals: full-screen cinematic compositions, purposeful camera movement, strong scale cues and varied shot progression; use scientific diagrams/labels only when their geometry and data are verified.
- Evidence: source factual claims, preserve uncertainty, separate established findings from hypotheses and speculation, and maintain a bibliography.
- Emotion: wonder should emerge from the real discovery and its implications, not fabricated drama.
- Originality: synthesize high-level craft principles; never reproduce a reference creator's signature voice, persona, exact wording, thumbnail design or shot-by-shot structure.

This Style DNA is a working draft. It must be validated against the previously performed detailed channel analysis if that artifact is recovered, then versioned before becoming a binding production standard.

## Shared visual identity

The single Cosmic Storyline visual identity combines the three confirmed reference channels as described above. The earlier detailed analysis artifact has not yet been located in the accessible project files or Library search; the current synthesis is based on the channels' public descriptions and accessible video examples, not a claim that the old analysis document was recovered.

The style system should separately define:
- story and emotional pacing;
- camera language and transitions;
- composition, lighting and colour;
- cinematic visual treatment;
- scientific visualization rules;
- AI image prompt constraints.

Style changes must identify their scope (current shot, current episode, or future episodes), list affected modules, preserve scientific integrity and be versioned. Existing episode outputs must not be silently rewritten.

## Implementation sequence

1. Confirm the three reference-channel source analyses and consolidate one Style DNA. **Channel identities are now confirmed; the prior detailed analysis file still needs locating.**
2. Audit existing episode/asset schemas and validator extension points.
3. Define JSON schemas for batch manifests and style configuration.
4. Implement a dry-run asset-batch validator/importer that reuses existing episode paths and source classes.
5. Add a task/approval queue and AI role contracts.
6. Integrate the Claude/Gemini handoff with explicit human checkpoints.
7. Pilot on a non-release episode/sample; run repository tests and inspect rendered output.
8. Open a review PR. Do not merge, deploy, upload or publish without explicit owner approval.

## Known documentation inconsistency to resolve

The Mac-local `AGENTS.md` and `docs/MAC_LOCAL.md` allow disclosed `AI_GENERATED` assets, while the older `docs/VISUAL_STANDARD.md` still says generative-AI images are never allowed and does not list `AI_GENERATED` in its source-class table. Before implementation, align the visual standard with the later owner decision and existing validator behavior. Do not change the underlying scientific-integrity or source-first rules.

## Verification status

- Repository files and open PR metadata were inspected through the connected GitHub integration.
- The three reference channel URLs were supplied by the owner and their public channel descriptions/content were checked.
- No Mac runtime, Gemini account, Claude account, local folder or external model connection was accessed.
- No tests have been run in this environment.
- No images, episodes, credentials or production settings were changed.

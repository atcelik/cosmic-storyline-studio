# Cosmic Storyline Multi-AI Integration Plan

Status: owner-approved creative direction; documentation and implementation alignment in progress.
Base branch: `mac-local`
Working branch: `multi-ai-foundation`

## Purpose

Add a controlled multi-AI production coordination layer without replacing the existing local Mac production pipeline. The existing `studio.py`, `local/planner.py`, asset acquisition, validators, renderers, audio and metadata stages remain the production foundation.

## Current repository facts

- The current Mac-local workflow is documented in `docs/MAC_LOCAL.md`.
- The production entry point is `python studio.py all epNN --script senaryo.txt`.
- Existing source classes include real archive media, scientific visualizations and original CGI; generated illustrative media is tracked internally as `GENERATED_VISUAL`.
- The owner has removed any fixed generated-visual quota and does not want AI-specific labels shown in the video. Generated visual provenance remains internal as `GENERATED_VISUAL`; no generated visual may be represented as archival evidence.
- The existing project requires source-backed factual claims, per-asset credit verification, owner approval gates and no automatic publication.
- The Mac-local branch is newer than `ep02-scaffold` for the local studio workflow and is the base for this integration branch.

## Existing work that must not be duplicated

- Open PR #1: optional manual private YouTube upload workflow. It is not automatic publishing.
- Open PR #2: documentary script skill, unified Cosmic Storyline identity, pause/text tags, source-list propagation and Big Dipper sample. Its base is `mac-local`; do not recreate these changes. The old separate creator mode and fixed 35% AI-image cap have been removed from the PR.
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
- Generated illustrative imagery/video is tracked internally as `GENERATED_VISUAL`; there is no fixed percentage or quota. Select the method per shot based on story, scientific integrity and visual quality.
- Scientific diagrams with numeric/geometric meaning must be generated from verified structured data, not treated as factual merely because an image model rendered them.

### ChatGPT — architecture, scientific review and quality oversight
- Handle architecture decisions, high-impact scientific checks, consistency reviews and exceptional arbitration.
- The routine production pipeline must not depend on ChatGPT availability or usage limits.
- **Owner:** supplies the topic and constraints, resolves genuinely material creative choices, approves the final script/visual review and alone authorizes publication. No need to manually write prompts or move assets between arbitrary folders once the handoff tooling is built.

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

### Owner-approved Style DNA (2026-12-17)

- Opening: pose one compelling, specific question; establish stakes quickly; avoid generic hype.
- Story: build a causal journey with escalating discoveries, not a disconnected list of facts.
- Explanation: introduce a clear everyday analogy when scale or abstraction makes a concept difficult; state where the analogy breaks.
- Visuals: full-screen cinematic compositions, purposeful camera movement, strong scale cues and varied shot progression; use scientific diagrams/labels only when their geometry and data are verified.
- Evidence: source factual claims, preserve uncertainty, separate established findings from hypotheses and speculation, and maintain a bibliography.
- Emotion: wonder should emerge from the real discovery and its implications, not fabricated drama.
- Originality: synthesize high-level craft principles; never reproduce a reference creator's signature voice, persona, exact wording, thumbnail design or shot-by-shot structure.

The owner approved this unified direction on 2026-12-17. The earlier detailed channel-analysis artifact has not been recovered; this approved synthesis is based on the confirmed references and the owner's explicit feedback. It is now the creative baseline for implementation.

## Shared visual identity

The single Cosmic Storyline visual identity combines the three confirmed reference channels as described above. The earlier detailed analysis artifact has not yet been located; this does not block implementation of the owner-approved creative direction.

The style system should separately define:
- story and emotional pacing;
- camera language and transitions;
- composition, lighting and colour;
- cinematic visual treatment;
- scientific visualization rules;
- AI image prompt constraints.

Style changes must identify their scope (current shot, current episode, or future episodes), list affected modules, preserve scientific integrity and be versioned. Existing episode outputs must not be silently rewritten.

## Implementation sequence

1. Confirm the three reference-channel source analyses and consolidate one Style DNA. **DONE:** the owner-approved unified Style DNA is recorded above; the earlier detailed analysis file is still not located.
2. Audit existing episode/asset schemas and validator extension points. **PARTIAL:** generated-visual provenance was aligned in the PR branch and the multi-AI foundation branch; full manifest/batch schema audit remains.
3. Define JSON schemas for batch requests, manifests and shared style configuration. **DONE (draft v1.0.0):** request schema, manifest schema, style schema and `config/visual-style.v1.json` are added. They are not yet runtime-validated.
4. Implement a dry-run asset-batch validator/importer that reuses existing episode paths and source classes. **PARTIAL:** dry-run validator, schema validation and fail-closed importer are authored; runtime tests and Mac pilot are pending.
5. Add a task/approval queue and AI role contracts. **PENDING.**
6. Integrate the Claude/Gemini handoff with explicit human checkpoints. **PENDING; account and shared-folder access not verified.**
7. Pilot on a non-release episode/sample; run repository tests and inspect rendered output. **PENDING.**
8. Open a review PR. Do not merge, deploy, upload or publish without explicit owner approval.

## Status correction — 2026-12-17

- The owner explicitly rejected an AI-specific visible label and any fixed 35% generated-image quota. These are not project rules.
- `GENERATED_VISUAL` is internal provenance metadata only. There is no fixed generated-visual quota; choose visual methods per shot based on story, scientific integrity, quality, rights and availability.
- PR #2 has been revised to one unified Cosmic Storyline writing identity; the separate Barış Özcan style mode and its reference file were removed. `[PAUSE]`, `[TEXT]`, source propagation and the Big Dipper example remain.
- PR #2 is still open and unmerged. Its revised tests have not been run. Do not merge until CI/review checks pass and the owner approves.

## Operational readiness

The role split is defined, but the multi-AI system is **not yet operationally connected**:
- Claude and Gemini accounts have not been connected to the repository or shared Mac workspace by this workflow.
- A shared folder, permissions and a deterministic asset handoff have not been verified.
- Batch manifest/style schemas, validator/importer, task queue and approval checkpoints remain to be implemented.
- The existing Mac pipeline remains the intended renderer; no parallel render pipeline is planned.
- Manual transfer is the initial fallback until secure, reliable handoff is implemented.


## Verification status

- Repository files and open PR metadata were inspected through the connected GitHub integration.
- The three reference channel URLs were supplied by the owner and their public channel descriptions/content were checked.
- No Mac runtime, Gemini account, Claude account, local folder or external model connection was accessed.
- No tests have been run in this environment.
- No images, episodes, credentials or production settings were changed.


## 2026-12-17 implementation checkpoint

- On `multi-ai-foundation`, aligned `AGENTS.md`, `docs/MAC_LOCAL.md`, `docs/EPISODE_FORMAT.md`, `docs/VISUAL_STANDARD.md`, `docs/DECISIONS.md`, `config.json`, `scripts/common.py`, `scripts/validate.py`, `scripts/meta.py` and `local/planner.py` with the owner-approved rule: no fixed generated-visual quota, no AI-specific visible label, internal provenance class `GENERATED_VISUAL`.
- Existing CGI warning (`max_cgi_share`) remains unchanged; it is a separate pre-existing project rule and was not part of the owner's generated-visual quota decision.
- Open PR #2 (`script-skill`) was revised to the unified Cosmic Storyline identity, with no fixed generated-visual quota or separate creator style mode. It remains open and unmerged; revised tests have not been rerun. Preserve its pause/text/source-propagation work and Big Dipper sample.
- This checkpoint is documentation/code alignment only. Runtime tests and Mac validation have not been run.


## 2026-12-17 visual handoff contract checkpoint

- Added `schemas/visual-batch-request.schema.json`, `schemas/visual-batch-manifest.schema.json` and `schemas/visual-style-config.schema.json` (draft v1.0.0).
- Added `config/visual-style.v1.json` as the initial structured representation of the owner-approved unified visual identity.
- Added `docs/AI_VISUAL_HANDOFF.md` describing deterministic shot/asset IDs, batches of 1–5 assets, manifest requirements, SHA-256 verification, safe relative paths, continuity and scientific safeguards.
- The dry-run validator/importer, task queue, automated handoff, schema validation tests and Mac end-to-end pilot remain unimplemented / not tested.


## 2026-12-17 validator checkpoint

- Added `scripts/validate_visual_batch.py`: read-only dry-run checks for request/manifest/episode IDs, beat and shot mapping, complete asset coverage, status consistency, safe in-episode paths, file existence, byte size, SHA-256, image decoding/dimensions and optional ffprobe video metadata.
- Added `tests/test_visual_batch.py` with valid delivery, checksum mismatch, missing manifest item, shot mismatch, path traversal and beat mismatch cases.
- Updated `AGENTS.md` and `docs/AI_VISUAL_HANDOFF.md` with the handoff and validator operating instructions.
- **Not implemented:** automatic file import/mapping, asset replacement flow, task/approval queue and live Claude/Gemini transfer.
- **Test edilmedi:** no runtime test command was available through the connected GitHub app in this session. JSON files were parsed successfully with the integration; Python syntax and pytest results remain unverified.


## Review packaging note — 2026-12-17

- No new PR was opened from `multi-ai-foundation` yet. Its diff overlaps several files changed by open PR #2 (including `AGENTS.md`, `config.json`, `docs/DECISIONS.md`, `docs/VISUAL_STANDARD.md`, `local/planner.py`, `scripts/common.py`, `scripts/meta.py` and `scripts/validate.py`).
- Keep PR #2 and the integration branch separate until their changes are reconciled. Opening a second PR against `mac-local` now would create duplicate/conflicting review scope.
- PR #1 and PR #2 remain open and unmerged. No branch was merged, no deployment was made and nothing was uploaded or published.


## Visual importer implementation checkpoint — 2026-12-17

- Added `scripts/import_visual_batch.py` on the isolated `visual-batch-importer` branch. Dry-run is the default; file copying and `episode.json` mapping require `--apply`.
- The importer validates request, manifest and referenced style config against the checked-in JSON Schemas, then reuses `validate_visual_batch.py` for episode/beat/shot mapping, file integrity and media checks.
- Added fail-closed safeguards: no replacement of an existing shot visual, no ambiguous multiple generated assets mapped to one shot, no target symlink, SHA-256 recheck after staging, and refusal when the episode/request/manifest changes during processing. Video import requires `ffprobe`.
- Added regression tests in `tests/test_visual_batch_import.py` and `jsonschema` to Mac/server setup dependencies.
- Targeted Linux tests on `ai-studio-server`: **13 passed** (`tests/test_visual_batch.py` and `tests/test_visual_batch_import.py`). **Mac runtime test edilmedi.** The importer is not production-verified; run the tests and a sample dry-run on the owner's Mac before any real import.
- PR review is scoped to `multi-ai-foundation`; no merge, Mac file changes, upload or publication occurred.

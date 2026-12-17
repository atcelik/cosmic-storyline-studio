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

## Shared asset handoff contract

Proposed episode-local handoff:

```
episodes/epNN/assets/incoming/
episodes/epNN/assets/approved/
episodes/epNN/assets/rejected/
episodes/epNN/assets/used/
```

A batch may contain 1–5 requested images and must include:
- `manifest.json`: episode ID, batch ID, style version, generator, expected count, per-image ID, shot ID, source class, filename, aspect ratio and validation status.
- `generation_prompts.md`: exact prompt used for each image.
- `batch_report.md`: count, omissions, known defects and review notes.

The importer must reject missing files, duplicate IDs, path traversal, invalid formats, manifest mismatches and unassigned shot IDs. It must never silently overwrite an approved asset. Revisions preserve the previous asset and record the replacement.

## Shared visual identity

The single Cosmic Storyline visual identity will combine the verified strengths of the three previously analysed reference channels. Their names and source analysis have not yet been recovered from the accessible project files or conversation/library search. Do not invent channel names or substitute a fresh analysis without first recovering or confirming the references.

The style system should separately define:
- story and emotional pacing;
- camera language and transitions;
- composition, lighting and colour;
- cinematic visual treatment;
- scientific visualization rules;
- AI image prompt constraints.

Style changes must identify their scope (current shot, current episode, or future episodes), list affected modules, preserve scientific integrity and be versioned. Existing episode outputs must not be silently rewritten.

## Implementation sequence

1. Confirm the three reference-channel source analyses and consolidate one Style DNA.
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
- No Mac runtime, Gemini account, Claude account, local folder or external model connection was accessed.
- No tests have been run in this environment.
- No images, episodes, credentials or production settings were changed.

# Cosmic Storyline — Claude ↔ Gemini Visual Handoff

Status: contract v1.0.0; implementation and runtime validation pending.

## Purpose

This contract removes guesswork when Claude requests visuals and Gemini returns them. Every requested asset is tied to an existing episode and stable shot ID. The manifest is the authoritative mapping between a generated file and its intended shot.

This is a handoff contract, not a new renderer. The existing Mac production pipeline and `episode.json` remain authoritative.

## Files and ownership

| File | Owner | Purpose |
|---|---|---|
| `schemas/visual-batch-request.schema.json` | Claude authors | Defines the assets to generate |
| `schemas/visual-batch-manifest.schema.json` | Gemini returns | Records generated, failed and skipped assets |
| `schemas/visual-style-config.schema.json` | Project owner / coordinator | Defines the versioned shared visual identity |
| `config/visual-style.v1.json` | Project owner | Current approved Cosmic Storyline style configuration |

## Workflow

1. Claude creates a request only after the episode script, beat IDs and shot IDs are stable enough for visual planning.
2. Claude assigns a unique `batch_id` and a unique `asset_id` to every requested output. A batch contains 1–5 assets; do not split or combine requests in a way that loses IDs.
3. Each request includes the existing `shot_id`, `beat_id`, visual intent, full prompt, relevant negative prompt, aspect ratio, camera intent, continuity notes and scientific constraints.
4. Gemini generates only the requested assets. It must not silently rewrite the story, invent scientific labels/data, or substitute a different shot.
5. Gemini returns the files plus one manifest. Every requested `asset_id` must appear exactly once in the manifest, including failed or skipped work. A partial delivery is acceptable only when clearly marked `partial`.
6. Gemini records `source_class: GENERATED_VISUAL` as internal provenance for generated outputs, and supplies the actual prompt used, media type, dimensions, byte size and SHA-256.
7. Claude validates the manifest, verifies file hashes and dimensions, checks shot-ID coverage and continuity, then maps accepted assets into the existing episode asset paths.
8. The owner reviews the assembled visual sequence at the existing approval gate. No upload or publication is authorized by a successful handoff.

## Deterministic file naming

Use this pattern for generated outputs:

```text
assets/generated/{shot_id}__{asset_id}.{ext}
```

Examples:

```text
assets/generated/S003__EP02_S003_A01.webp
assets/generated/S004__EP02_S004_A01.png
```

The manifest's `file` value must be a safe relative path. Absolute paths, parent traversal (`..`), symlinks escaping the episode folder and duplicate destinations are rejected by the importer.

## Batch rules

- Maximum 5 requested assets per batch; fewer are allowed.
- An asset ID is unique within an episode and must not be reused for a different prompt.
- A shot may have more than one requested asset only when each has its own asset ID and a clear purpose (for example, a continuity reference and a final plate).
- No asset may be mapped by filename guessing, array order or visual similarity alone.
- The importer must fail closed on missing, duplicate, unexpected or mismatched IDs.
- Failed/skipped items require a reason; Claude may create a new request for retry with new batch ID while retaining the original asset ID only when the retry is explicitly linked.
- Generated files are not scientific evidence, archival photography or direct observation. They must never be represented as such.

## Style and scientific rules

- All requests reference the same approved, versioned Cosmic Storyline style configuration.
- The shared identity combines cinematic scale, curiosity-led storytelling, clear scientific explanation and transparent evidence handling.
- Do not imitate any reference creator's voice, likeness, persona, signature wording, thumbnails or shot-by-shot expression.
- Choose the visual method per shot. There is no fixed percentage or quota for generated visuals.
- No AI-specific on-screen label, badge or watermark. `GENERATED_VISUAL` is internal provenance only.
- Numeric, geometric, orbital or comparative scientific diagrams must be built from verified structured data and validated geometry, not inferred from an image model's output.
- Where a reconstruction could be mistaken for real imagery, use neutral contextual wording such as “Illustration” or “Digital reconstruction” when a label is genuinely needed.

## Dry-run validation

Run the current validator from the repository root:

```bash
python scripts/validate_visual_batch.py episodes/epNN request.json manifest.json
```

It checks episode/beat/shot mapping, request/manifest ID coverage, status consistency, safe paths, file existence, byte size, SHA-256, image decoding/dimensions and (when `ffprobe` is available) video metadata. It never copies files or edits `episode.json`. Video metadata is reported as a warning when `ffprobe` is unavailable.

## Acceptance checks for the importer

The importer is not implemented yet. When implemented, it must verify:

1. Both JSON documents conform to their schemas.
2. The request contains 1–5 unique asset IDs.
3. Manifest batch and episode IDs match the request.
4. Every requested asset ID appears exactly once; no unrequested asset is accepted.
5. Every generated file exists inside the episode workspace and its SHA-256 and byte size match.
6. File extension, declared MIME type and decoded media type agree.
7. Image dimensions and video duration are readable and meet the shot's requirements.
8. The shot ID exists in the current episode and has not changed since the request was created.
9. The destination does not overwrite an existing approved asset without an explicit replacement action.
10. Import produces a report and a reversible mapping; it does not silently alter script text, claims, camera plan or owner approval state.

## Current limitations

- JSON files parse successfully. The dry-run validator and regression tests have been authored, but no JSON Schema engine or repository test suite has been run in this environment.
- The sample style configuration is a starting point and requires owner review before being treated as final.
- No Gemini or Claude account connection, shared folder or automated transfer has been verified.
- The importer is authored on `visual-batch-importer` but is not runtime-verified. The task queue and end-to-end test remain unimplemented.
- No Mac runtime tests were run as part of this change.


## Safe importer (added on 2026-12-17)

The importer reuses the dry-run validator and additionally validates the request, manifest and referenced style configuration against the checked-in JSON Schemas. It checks that the request's visual identity matches the approved style config.

Dry-run (default; no files are copied and `episode.json` is not changed):

```bash
python scripts/import_visual_batch.py episodes/epNN request.json manifest.json
```

Apply only after reviewing the dry-run report:

```bash
python scripts/import_visual_batch.py episodes/epNN request.json manifest.json --apply
```

Import safeguards:
- A batch must pass schema validation, ID/beat/shot checks, file integrity and media inspection before any write.
- Generated assets are copied to `assets/generated/{shot_id}__{asset_id}.{ext}`.
- A shot that already has any visual (NASA, 3D, AI, or an earlier import) is refused. Re-running the same batch reuses the identical file (same SHA-256 and provenance) and leaves the shot unchanged.
- Imported shots get a clean visual `{type, file, source_class: GENERATED_VISUAL, provenance}`; no leftover search or generation fields.
- Video clips must be at least as long as their shot; codecs other than h264, hevc, vp9 or av1 are refused.
- One import at a time per episode (`.visual-import.lock`). A stale lock is reported and must be removed by a person.
- Multiple generated assets for the same shot are rejected because `episode.json` has one active `visual.file` slot per shot; choose one explicitly before retrying.
- File staging and episode JSON replacement are atomic where the filesystem supports atomic rename. If a copy or mapping step fails, newly created files are removed and `episode.json` remains unchanged.
- Concurrent edits to `episode.json`, request or manifest during validation/import are rejected.
- Video imports require `ffprobe` so dimensions and duration can be verified; if it is unavailable, import is blocked.
- The importer never changes narration, claims, camera instructions, owner approval state, publication state or upload settings.

The importer requires `jsonschema` (added to the Mac and server setup dependencies) and Pillow (already used by the project).

Verification at this checkpoint: targeted Linux tests on the connected `ai-studio-server` passed (**13 passed** across `tests/test_visual_batch.py` and `tests/test_visual_batch_import.py`). **Mac runtime test edilmedi**; the connected machine is Linux, not the owner's Mac. Do not treat the importer as production-ready until the tests and a sample dry-run are executed on the Mac.

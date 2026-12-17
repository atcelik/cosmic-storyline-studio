#!/usr/bin/env python3
"""Safely import a validated Claude -> Gemini visual batch into episode.json.

Dry-run is the default. Pass --apply to copy assets and update episode.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from validate_visual_batch import _inspect_media, validate_batch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import build_timeline, load_config  # noqa: E402

LOCK_NAME = ".visual-import.lock"


IMAGE_EXTENSIONS = {
    "image/png": {".png"},
    "image/jpeg": {".jpg", ".jpeg"},
    "image/webp": {".webp"},
}
VIDEO_EXTENSIONS = {
    "video/mp4": {".mp4"},
    "video/webm": {".webm"},
    "video/quicktime": {".mov"},
}
ID_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9_-]{2,63}$")
SHOT_PATTERN = re.compile(r"^S[0-9]{3,4}$")


class ImportRejected(RuntimeError):
    pass


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ImportRejected(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ImportRejected(f"{path} must contain a JSON object")
    return value


def _validate_schema(document: dict, schema_path: Path, label: str) -> None:
    schema = _read_json(schema_path)
    Draft202012Validator.check_schema(schema)
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(document),
        key=lambda error: list(error.absolute_path),
    )
    if errors:
        details = "; ".join(
            f"{label}{''.join(f'[{part!r}]' for part in error.absolute_path)}: {error.message}"
            for error in errors[:10]
        )
        raise ImportRejected(f"{label} does not match its JSON Schema: {details}")


def _repo_relative_file(repo_root: Path, value: str) -> Path:
    rel = Path(value)
    if rel.is_absolute() or any(part in ("", ".", "..") for part in rel.parts):
        raise ImportRejected(f"unsafe repository-relative style path: {value}")
    candidate = repo_root / rel
    resolved = candidate.resolve(strict=True)
    try:
        resolved.relative_to(repo_root.resolve())
    except ValueError as exc:
        raise ImportRejected(f"style config escapes repository: {value}") from exc
    if not resolved.is_file():
        raise ImportRejected(f"style config is not a file: {value}")
    return resolved


def _validate_style(repo_root: Path, request: dict) -> None:
    identity = request.get("visual_identity")
    if not isinstance(identity, dict):
        raise ImportRejected("request.visual_identity is required")
    style_path = _repo_relative_file(repo_root, identity.get("style_config", ""))
    style_schema_path = repo_root / "schemas" / "visual-style-config.schema.json"
    style = _read_json(style_path)
    _validate_schema(style, style_schema_path, "style_config")
    approved = style.get("identity", {})
    if identity.get("name") != approved.get("name") or identity.get("version") != approved.get("version"):
        raise ImportRejected("request visual identity does not match the referenced approved style config")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _target_path(root: Path, item: dict) -> Path:
    asset_id, shot_id = item.get("asset_id", ""), item.get("shot_id", "")
    if not ID_PATTERN.fullmatch(asset_id) or not SHOT_PATTERN.fullmatch(shot_id):
        raise ImportRejected(f"invalid asset_id or shot_id for {asset_id!r}")
    media_type = item.get("media_type", "")
    suffix = Path(item.get("file", "")).suffix.lower()
    allowed = IMAGE_EXTENSIONS.get(media_type) or VIDEO_EXTENSIONS.get(media_type)
    if not allowed or suffix not in allowed:
        raise ImportRejected(f"{asset_id}: file extension is not valid for {media_type}")
    return root / "assets" / "generated" / f"{shot_id}__{asset_id}{suffix}"


def _assert_no_symlink_path(root: Path, path: Path) -> None:
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise ImportRejected(f"target escapes episode directory: {path}") from exc
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ImportRejected(f"refusing symlink in import target path: {current}")


def _atomic_json_write(path: Path, value: dict) -> None:
    payload = (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=".episode-import-", suffix=".json", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def prepare_import(episode_dir: Path, request_path: Path, manifest_path: Path, repo_root: Path):
    root = episode_dir.resolve(strict=True)
    if not root.is_dir():
        raise ImportRejected(f"episode path is not a directory: {episode_dir}")
    episode_path = root / "episode.json"
    episode_before = episode_path.read_bytes()
    episode = _read_json(episode_path)
    request = _read_json(request_path)
    manifest = _read_json(manifest_path)
    _validate_schema(request, repo_root / "schemas" / "visual-batch-request.schema.json", "request")
    _validate_schema(manifest, repo_root / "schemas" / "visual-batch-manifest.schema.json", "manifest")
    _validate_style(repo_root, request)

    errors, warnings, summary = validate_batch(root, request_path, manifest_path)
    if errors:
        raise ImportRejected("dry-run validator rejected batch: " + " | ".join(errors))
    if _read_json(request_path) != request or _read_json(manifest_path) != manifest:
        raise ImportRejected("request or manifest changed during validation; retry with stable files")
    if episode_path.read_bytes() != episode_before:
        raise ImportRejected("episode.json changed during validation; regenerate the request against the current episode")
    video_assets = [x for x in manifest["assets"] if x.get("status") == "generated" and x.get("media_type", "").startswith("video/")]
    if video_assets and any("ffprobe unavailable" in warning for warning in warnings):
        raise ImportRejected("ffprobe is required to verify generated video metadata before import")

    shots = {shot.get("id"): shot for shot in episode.get("shots", [])}
    timing = {t["id"]: t for t in build_timeline(episode, load_config())["shots"]}
    plan = []
    mapped_shots = set()
    for item in manifest["assets"]:
        if item.get("status") != "generated":
            continue
        source_rel = item["file"]
        source = (root / source_rel).resolve(strict=True)
        try:
            source.relative_to(root)
        except ValueError as exc:
            raise ImportRejected(f"{item['asset_id']}: source escapes episode directory") from exc
        target = _target_path(root, item)
        _assert_no_symlink_path(root, target)
        if item["shot_id"] in mapped_shots:
            raise ImportRejected(
                f"{item['shot_id']}: multiple generated assets target one visual slot; choose one explicitly"
            )
        mapped_shots.add(item["shot_id"])
        shot = shots.get(item["shot_id"])
        if shot is None:
            raise ImportRejected(f"{item['asset_id']}: shot disappeared after validation")
        visual = shot.get("visual")
        if visual is None:
            visual = {}
        if not isinstance(visual, dict):
            raise ImportRejected(f"{item['shot_id']}: visual must be an object")
        existing_file = visual.get("file")
        target_rel = target.relative_to(root).as_posix()
        if existing_file and existing_file != target_rel:
            raise ImportRejected(
                f"{item['shot_id']}: refusing to replace existing visual.file {existing_file!r}"
            )
        reuse = bool(visual) and existing_file == target_rel and \
            (visual.get("provenance") or {}).get("origin") == "gemini-import"
        if visual and not reuse:
            raise ImportRejected(
                f"{item['shot_id']}: shot already has a visual ({sorted(visual)}); refusing to replace "
                "NASA, 3D, AI or approved material"
            )
        if item["media_type"].startswith("video/"):
            _, _, _, duration, _ = _inspect_media(source, item["media_type"])
            if duration is None:
                raise ImportRejected(f"{item['asset_id']}: video duration could not be read")
            need = timing[item["shot_id"]]["dur"]
            if duration + 0.05 < need:
                raise ImportRejected(
                    f"{item['asset_id']}: clip ({duration:.2f}s) is shorter than its shot ({need:.2f}s); it would freeze"
                )
        provenance = {
            "origin": "gemini-import",
            "batch_id": manifest["batch_id"],
            "episode_id": manifest["episode_id"],
            "asset_id": item["asset_id"],
            "producer": manifest.get("producer", {}),
            "sha256": item["sha256"].lower(),
            "media_type": item["media_type"],
            "width": item["width"],
            "height": item["height"],
            "prompt_used": item.get("prompt_used", ""),
            "imported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        if target.exists():
            if target.is_symlink() or not target.is_file():
                raise ImportRejected(f"refusing to overwrite non-regular target: {target_rel}")
            if _sha256(target) != item["sha256"].lower():
                raise ImportRejected(f"target already exists with different content: {target_rel}")
        item = dict(item)                     # keep the manifest's own fields (width, height, prompt_used)
        plan.append({
            "asset_id": item["asset_id"],
            "shot_id": item["shot_id"],
            "source": source,
            "target": target,
            "target_rel": target_rel,
            "sha256": item["sha256"].lower(),
            "media_type": item["media_type"],
            "visual": visual,
            "shot": shot,
            "reuse": reuse,
            "provenance": provenance,
        })

    if not plan:
        raise ImportRejected("manifest contains no generated assets to import")
    return root, episode_path, episode, episode_before, request, manifest, plan, warnings, summary


def import_batch(episode_dir: Path, request_path: Path, manifest_path: Path, repo_root: Path, apply: bool = False):
    prepared = prepare_import(episode_dir, request_path, manifest_path, repo_root)
    root, episode_path, episode, episode_before, request, manifest, plan, warnings, summary = prepared
    report = {
        "result": "DRY_RUN" if not apply else "IMPORTED",
        "batch_id": manifest["batch_id"],
        "episode_id": manifest["episode_id"],
        "assets": [],
        "warnings": warnings,
        "validation": summary,
    }
    for item in plan:
        report["assets"].append({
            "asset_id": item["asset_id"],
            "shot_id": item["shot_id"],
            "source": item["source"].relative_to(root).as_posix(),
            "destination": item["target_rel"],
            "sha256": item["sha256"],
            "action": "reuse" if item["reuse"] else ("copy" if apply else "would_copy"),
        })
    if not apply:
        return report
    lock = _acquire_lock(root)
    try:
        _apply_plan(root, episode_path, episode, episode_before, manifest, plan)
    finally:
        _release_lock(lock)
    report["result"] = "IMPORTED"
    return report


def _acquire_lock(root: Path) -> Path:
    """One import at a time per episode. A stale lock is reported, never removed automatically."""
    lock = root / LOCK_NAME
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise ImportRejected(f"another visual import is running or a stale lock exists: {lock}") from exc
    with os.fdopen(fd, "w") as stream:
        stream.write(f"pid={os.getpid()}\n")
    return lock


def _release_lock(lock: Path) -> None:
    try:
        lock.unlink()
    except FileNotFoundError:
        pass


def _apply_plan(root, episode_path, episode, episode_before, manifest, plan):
    staging = root / "assets" / f".visual-import-{manifest['batch_id']}"
    if staging.exists():
        raise ImportRejected(f"staging directory already exists; inspect before retrying: {staging}")
    _assert_no_symlink_path(root, staging)
    staging.mkdir(parents=True, exist_ok=False)
    created_targets = []
    try:
        staged = []
        for index, item in enumerate(plan):
            target = item["target"]
            if target.exists():
                staged.append((item, None))
                continue
            stage_file = staging / f"{index:02d}{target.suffix}"
            shutil.copyfile(item["source"], stage_file)
            if _sha256(stage_file) != item["sha256"]:
                raise ImportRejected(f"{item['asset_id']}: staged copy SHA-256 mismatch")
            staged.append((item, stage_file))

        for item, stage_file in staged:
            if stage_file is not None:
                item["target"].parent.mkdir(parents=True, exist_ok=True)
                _assert_no_symlink_path(root, item["target"])
                if item["target"].exists():
                    raise ImportRejected(f"target appeared during import; refusing overwrite: {item['target_rel']}")
                os.replace(stage_file, item["target"])
                created_targets.append(item["target"])
            if not item["reuse"]:
                # a clean visual: no leftover NASA, 3D or AI fields, provenance recorded
                item["shot"]["visual"] = {
                    "type": "video" if item["media_type"].startswith("video/") else "still",
                    "file": item["target_rel"],
                    "source_class": "GENERATED_VISUAL",
                    "provenance": item["provenance"],
                }

        if episode_path.read_bytes() != episode_before:
            raise ImportRejected("episode.json changed while assets were being staged; refusing to overwrite newer edits")
        _atomic_json_write(episode_path, episode)
    except Exception:
        for target in reversed(created_targets):
            try:
                target.unlink()
            except FileNotFoundError:
                pass
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode_dir", type=Path)
    parser.add_argument("request", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--apply", action="store_true", help="copy files and update episode.json; otherwise dry-run")
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    try:
        report = import_batch(args.episode_dir, args.request, args.manifest, repo_root, apply=args.apply)
    except (ImportRejected, OSError, ValueError) as exc:
        print(json.dumps({"result": "REJECTED", "error": str(exc)}, indent=2))
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

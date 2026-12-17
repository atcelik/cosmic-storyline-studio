#!/usr/bin/env python3
"""Validate a Claude->Gemini visual batch without importing or modifying files.

Usage:
  python scripts/validate_visual_batch.py EPISODE_DIR REQUEST.json MANIFEST.json

This is deliberately a dry-run validator. It never copies assets or edits episode.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import shutil
import subprocess
import sys
from pathlib import Path


IMAGE_MIME = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "WEBP": "image/webp",
}
VIDEO_MIME = {"video/mp4", "video/webm", "video/quicktime"}


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path}: {exc}") from exc


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _inside_episode(root: Path, relative: str) -> Path:
    p = Path(relative)
    if p.is_absolute() or any(part in ("", ".", "..") for part in p.parts):
        raise ValueError(f"unsafe relative path: {relative}")
    if len(p.parts) < 2 or p.parts[0] not in ("assets", "bundle"):
        raise ValueError(f"asset path must start with assets/ or bundle/: {relative}")
    candidate = root / p
    resolved = candidate.resolve(strict=True)
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"asset path escapes episode directory: {relative}") from exc
    if not resolved.is_file():
        raise ValueError(f"asset is not a regular file: {relative}")
    return resolved


def _inspect_media(path: Path, declared_mime: str):
    """Return (actual_mime, width, height, duration, warning)."""
    if declared_mime.startswith("image/"):
        try:
            from PIL import Image
            with Image.open(path) as im:
                actual = IMAGE_MIME.get(im.format)
                width, height = im.size
                im.verify()
            if not actual:
                return None, None, None, None, f"unsupported image format: {path.name}"
            return actual, width, height, None, None
        except Exception as exc:
            return None, None, None, None, f"cannot decode image {path.name}: {exc}"
    if declared_mime in VIDEO_MIME:
        ffprobe = shutil.which("ffprobe")
        if not ffprobe:
            return None, None, None, None, "ffprobe unavailable; video media metadata not independently verified"
        cmd = [
            ffprobe, "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=codec_name,width,height:format=duration",
            "-of", "json", str(path),
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if r.returncode:
            return None, None, None, None, f"ffprobe failed for {path.name}: {r.stderr.strip()}"
        try:
            data = json.loads(r.stdout)
            stream = data["streams"][0]
            duration = float(data["format"]["duration"])
            # Container sniffing via ffprobe is authoritative for the actual codec/container.
            guessed = mimetypes.guess_type(path.name)[0]
            actual = guessed if guessed in VIDEO_MIME else declared_mime
            return actual, int(stream["width"]), int(stream["height"]), duration, None
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            return None, None, None, None, f"incomplete ffprobe metadata for {path.name}: {exc}"
    return None, None, None, None, f"unsupported declared media type: {declared_mime}"


ALLOWED_VIDEO_CODECS = {"h264", "hevc", "vp9", "av1"}


def _video_codec(path: Path):
    """Codec name from ffprobe (the container's real stream, not the file name). None if it cannot be read."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name",
                        "-of", "json", str(path)], capture_output=True, text=True, timeout=30)
    try:
        return json.loads(r.stdout)["streams"][0]["codec_name"]
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def validate_batch(episode_dir: Path, request_path: Path, manifest_path: Path):
    errors, warnings = [], []
    root = episode_dir.resolve()
    try:
        request = _load(request_path)
        manifest = _load(manifest_path)
        episode = _load(root / "episode.json")
    except ValueError as exc:
        return [str(exc)], warnings, {"accepted": 0, "failed": 0}
    if not isinstance(request, dict) or not isinstance(manifest, dict) or not isinstance(episode, dict):
        return ["request, manifest and episode.json must each contain a JSON object"], warnings, {"accepted": 0, "failed": 0}

    if request.get("schema_version") != "1.0.0":
        errors.append("request.schema_version must be 1.0.0")
    if manifest.get("schema_version") != "1.0.0":
        errors.append("manifest.schema_version must be 1.0.0")
    if request.get("requested_by") != "claude":
        errors.append("request.requested_by must be claude")
    if (manifest.get("producer") or {}).get("agent") != "gemini":
        errors.append("manifest.producer.agent must be gemini")
    if request.get("batch_id") != manifest.get("batch_id"):
        errors.append("batch_id mismatch between request and manifest")
    if request.get("episode_id") != manifest.get("episode_id"):
        errors.append("episode_id mismatch between request and manifest")
    episode_id = (episode.get("episode") or {}).get("id")
    if request.get("episode_id") != episode_id:
        errors.append(f"request episode_id {request.get('episode_id')} does not match episode.json id {episode_id}")

    requested = request.get("asset_requests")
    returned = manifest.get("assets")
    if not isinstance(requested, list) or not 1 <= len(requested) <= 5:
        errors.append("request.asset_requests must contain 1–5 assets")
        requested = requested if isinstance(requested, list) else []
    if not isinstance(returned, list) or not returned:
        errors.append("manifest.assets must be a non-empty array")
        returned = returned if isinstance(returned, list) else []

    shots = {s.get("id"): s for s in episode.get("shots", [])}
    beats = {b.get("id") for b in episode.get("beats", [])}
    req_by_id = {}
    for item in requested:
        if not isinstance(item, dict):
            errors.append("request.asset_requests entries must be objects")
            continue
        aid = item.get("asset_id")
        if not aid:
            errors.append("request contains an asset without asset_id")
            continue
        if aid in req_by_id:
            errors.append(f"duplicate requested asset_id: {aid}")
        req_by_id[aid] = item
        sid, bid = item.get("shot_id"), item.get("beat_id")
        if sid not in shots:
            errors.append(f"{aid}: shot_id does not exist in episode.json: {sid}")
        else:
            if bid not in beats:
                errors.append(f"{aid}: beat_id does not exist in episode.json: {bid}")
            if shots[sid].get("beat") != bid:
                errors.append(f"{aid}: beat_id {bid} does not match shot {sid} beat {shots[sid].get('beat')}")
        if item.get("asset_type") not in ("image", "video"):
            errors.append(f"{aid}: asset_type must be image or video")

    manifest_by_id = {}
    seen_files = set()
    accepted = failed = 0
    for item in returned:
        if not isinstance(item, dict):
            errors.append("manifest.assets entries must be objects")
            continue
        aid = item.get("asset_id")
        if not aid:
            errors.append("manifest contains an asset without asset_id")
            continue
        if aid in manifest_by_id:
            errors.append(f"duplicate manifest asset_id: {aid}")
        manifest_by_id[aid] = item
        if aid not in req_by_id:
            errors.append(f"manifest contains unrequested asset_id: {aid}")
            continue
        req = req_by_id[aid]
        if item.get("shot_id") != req.get("shot_id"):
            errors.append(f"{aid}: returned shot_id does not match request")
        status = item.get("status")
        if status in ("failed", "skipped"):
            failed += 1
            if not item.get("failure_reason"):
                errors.append(f"{aid}: {status} item requires failure_reason")
            continue
        if status != "generated":
            errors.append(f"{aid}: invalid status {status}")
            continue
        accepted += 1
        for field in ("file", "media_type", "width", "height", "byte_size", "sha256", "source_class", "prompt_used"):
            if item.get(field) in (None, ""):
                errors.append(f"{aid}: generated asset missing {field}")
        if item.get("source_class") != "GENERATED_VISUAL":
            errors.append(f"{aid}: generated asset must use internal source_class GENERATED_VISUAL")
        file_name = item.get("file", "")
        if file_name in seen_files:
            errors.append(f"duplicate destination file: {file_name}")
        seen_files.add(file_name)
        try:
            path = _inside_episode(root, file_name)
        except (ValueError, OSError) as exc:
            errors.append(f"{aid}: {exc}")
            continue
        size = path.stat().st_size
        if item.get("byte_size") != size:
            errors.append(f"{aid}: byte_size mismatch (manifest {item.get('byte_size')}, actual {size})")
        actual_hash = _sha256(path)
        if str(item.get("sha256", "")).lower() != actual_hash:
            errors.append(f"{aid}: SHA-256 mismatch")
        actual_mime, width, height, duration, warning = _inspect_media(path, item.get("media_type", ""))
        if str(item.get("media_type", "")).startswith("video/"):
            codec = _video_codec(path)
            if codec and codec not in ALLOWED_VIDEO_CODECS:
                errors.append(f"{aid}: video codec {codec} is not allowed (use one of {sorted(ALLOWED_VIDEO_CODECS)})")
        if warning:
            warnings.append(f"{aid}: {warning}")
        if actual_mime and actual_mime != item.get("media_type"):
            errors.append(f"{aid}: media_type mismatch (manifest {item.get('media_type')}, actual {actual_mime})")
        extension_mime = mimetypes.guess_type(path.name)[0]
        if extension_mime and extension_mime != item.get("media_type"):
            errors.append(f"{aid}: file extension does not match media_type ({extension_mime} vs {item.get('media_type')})")
        if width is not None and width != item.get("width"):
            errors.append(f"{aid}: width mismatch (manifest {item.get('width')}, actual {width})")
        if height is not None and height != item.get("height"):
            errors.append(f"{aid}: height mismatch (manifest {item.get('height')}, actual {height})")
        if duration is not None and item.get("duration_seconds") is not None:
            if abs(duration - float(item["duration_seconds"])) > 0.1:
                errors.append(f"{aid}: duration_seconds mismatch (manifest {item.get('duration_seconds')}, actual {duration:.3f})")
        if req.get("asset_type") == "image" and not str(item.get("media_type", "")).startswith("image/"):
            errors.append(f"{aid}: request expects an image but manifest is not an image")
        if req.get("asset_type") == "video" and not str(item.get("media_type", "")).startswith("video/"):
            errors.append(f"{aid}: request expects video but manifest is not video")

    missing = set(req_by_id) - set(manifest_by_id)
    if missing:
        errors.append("manifest missing requested asset IDs: " + ", ".join(sorted(missing)))
    states = [x.get("status") for x in returned]
    expected_status = "complete" if states and all(x == "generated" for x in states) and not missing else (
        "failed" if states and all(x in ("failed", "skipped") for x in states) else "partial"
    )
    if manifest.get("status") != expected_status:
        errors.append(f"manifest.status should be {expected_status}, got {manifest.get('status')}")

    return errors, warnings, {"accepted": accepted, "failed": failed, "requested": len(req_by_id), "returned": len(manifest_by_id)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("episode_dir", type=Path)
    ap.add_argument("request", type=Path)
    ap.add_argument("manifest", type=Path)
    args = ap.parse_args()
    errors, warnings, summary = validate_batch(args.episode_dir, args.request, args.manifest)
    for msg in warnings:
        print("WARN ", msg)
    for msg in errors:
        print("ERROR", msg)
    print(json.dumps({"result": "FAIL" if errors else "PASS", **summary, "warnings": len(warnings), "errors": len(errors)}, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

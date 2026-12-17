#!/usr/bin/env python3
"""Copy a Gemini batch from the intake folder into an episode's bundle/gemini/<batch_id>/ folder.

  python scripts/intake_gemini_batch.py INCOMING/<batch_dir> episodes/epNN

INCOMING holds manifest.json, request.json and the generated files, as Gemini delivered them. This script
only COPIES: the source is never changed or deleted. Every copied file is checked against its SHA-256 from the
manifest, and the copied manifest points at the copies, so the importer can run on them:
  python scripts/import_visual_batch.py episodes/epNN bundle/gemini/<batch_id>/request.json bundle/gemini/<batch_id>/manifest.json
Nothing is imported here; the import itself stays a separate, reviewed step (dry-run first)."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path


class IntakeRejected(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_name(value: str) -> str:
    p = Path(value)
    if p.is_absolute() or len(p.parts) != 1 or p.name in ("", ".", ".."):
        raise IntakeRejected(f"unsafe file name in manifest: {value!r} (a plain file name is required)")
    return p.name


def intake(incoming: Path, episode_dir: Path) -> Path:
    incoming = incoming.resolve(strict=True)
    episode_dir = episode_dir.resolve(strict=True)
    manifest = json.loads((incoming / "manifest.json").read_text(encoding="utf-8"))
    request = json.loads((incoming / "request.json").read_text(encoding="utf-8"))
    batch = manifest.get("batch_id", "")
    if not batch or batch != request.get("batch_id"):
        raise IntakeRejected("manifest and request batch_id differ or are missing")
    if manifest.get("episode_id") != request.get("episode_id"):
        raise IntakeRejected("manifest and request episode_id differ")
    dest = episode_dir / "bundle" / "gemini" / batch
    if dest.exists():
        raise IntakeRejected(f"{dest} already exists; a batch is copied once (remove it by hand to re-copy)")
    dest.mkdir(parents=True)
    try:
        copied = []
        for item in manifest.get("assets", []):
            if item.get("status") != "generated":
                continue
            name = _safe_name(item["file"])
            src = incoming / name
            if not src.is_file() or src.is_symlink():
                raise IntakeRejected(f"{item['asset_id']}: {name} not found in the intake folder")
            if _sha256(src) != str(item["sha256"]).lower():
                raise IntakeRejected(f"{item['asset_id']}: SHA-256 of {name} does not match the manifest")
            shutil.copyfile(src, dest / name)
            if _sha256(dest / name) != str(item["sha256"]).lower():
                raise IntakeRejected(f"{item['asset_id']}: copy SHA-256 mismatch")
            item["file"] = f"bundle/gemini/{batch}/{name}"
            copied.append(name)
        shutil.copyfile(incoming / "request.json", dest / "request.json")
        (dest / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    print(f"copied {len(copied)} file(s) to {dest.relative_to(episode_dir)}")
    return dest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("incoming", type=Path)
    ap.add_argument("episode_dir", type=Path)
    a = ap.parse_args()
    try:
        intake(a.incoming, a.episode_dir)
    except (IntakeRejected, OSError, ValueError, KeyError) as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

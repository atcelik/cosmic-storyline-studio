#!/usr/bin/env python3
"""Copy a Gemini batch from the intake folder into an episode's bundle/gemini/<batch_id>/ folder.

  python scripts/intake_gemini_batch.py INCOMING/<batch_dir> episodes/epNN

INCOMING holds manifest.json, request.json and the generated files, as Gemini delivered them. This script
only COPIES: the source is read, never changed or deleted. All checks run before any folder is created:
batch_id format, plain file names, real (resolved) paths inside the episode, no symlinks on the target chain,
and every source file's SHA-256 against the manifest. Each copy is verified again after copying.
The copied manifest points at the copies, so the importer can run on them:
  python scripts/import_visual_batch.py episodes/epNN bundle/gemini/<batch_id>/request.json bundle/gemini/<batch_id>/manifest.json
Nothing is imported here; the import is a separate, reviewed step (dry-run first)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

BATCH_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{2,63}$")      # same rule as the request schema
FILE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,199}$")


class IntakeRejected(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_batch_id(value) -> str:
    if not isinstance(value, str) or not BATCH_ID.fullmatch(value):
        raise IntakeRejected(f"batch_id {value!r} is not allowed: use 3-64 chars of a-z, 0-9, '_' or '-', "
                             "starting with a letter or digit (no slashes, dots or absolute paths)")
    return value


def _check_file_name(value) -> str:
    if not isinstance(value, str) or not FILE_NAME.fullmatch(value) or "/" in value or "\\" in value:
        raise IntakeRejected(f"unsafe file name in manifest: {value!r} (a plain file name is required)")
    return value


def _no_symlink(path: Path, label: str) -> None:
    if os.path.lexists(path) and path.is_symlink():
        raise IntakeRejected(f"{label} is a symlink; refusing to write through it: {path}")


def _inside(child: Path, parent: Path) -> None:
    try:
        child.relative_to(parent)
    except ValueError as exc:
        raise IntakeRejected(f"target escapes the episode folder: {child}") from exc


def plan(incoming: Path, episode_dir: Path):
    """Every check, with no writes. Returns (dest, [(asset_item, src_path, dest_name)], manifest, request)."""
    incoming = incoming.resolve(strict=True)
    if not incoming.is_dir():
        raise IntakeRejected(f"intake folder is not a directory: {incoming}")
    if not episode_dir.is_dir() or episode_dir.is_symlink():
        raise IntakeRejected(f"episode folder must be a real directory: {episode_dir}")
    episode = episode_dir.resolve(strict=True)
    manifest = json.loads((incoming / "manifest.json").read_text(encoding="utf-8"))
    request = json.loads((incoming / "request.json").read_text(encoding="utf-8"))
    batch = _check_batch_id(manifest.get("batch_id"))
    if batch != request.get("batch_id"):
        raise IntakeRejected("manifest and request batch_id differ")
    if manifest.get("episode_id") != request.get("episode_id"):
        raise IntakeRejected("manifest and request episode_id differ")

    # target chain: episode/bundle, episode/bundle/gemini, episode/bundle/gemini/<batch>
    bundle = episode / "bundle"
    gemini = bundle / "gemini"
    dest = gemini / batch
    for label, p in (("bundle", bundle), ("bundle/gemini", gemini), ("batch folder", dest)):
        _no_symlink(p, label)
        if os.path.lexists(p) and not p.is_dir():
            raise IntakeRejected(f"{label} exists and is not a folder: {p}")
    if os.path.lexists(dest):
        raise IntakeRejected(f"{dest.relative_to(episode)} already exists; a batch is copied once "
                             "(remove it by hand to re-copy)")
    dest_real = dest.parent.resolve(strict=False) / dest.name
    _inside(dest_real, episode)

    # sources and names: all verified before anything is created
    jobs, names = [], set()
    for item in manifest.get("assets", []):
        if item.get("status") != "generated":
            continue
        name = _check_file_name(item.get("file"))
        if name in names:
            raise IntakeRejected(f"two generated assets use the same file name: {name}")
        names.add(name)
        src = incoming / name
        if not src.is_file() or src.is_symlink():
            raise IntakeRejected(f"{item.get('asset_id')}: {name} is missing or a symlink in the intake folder")
        _inside(src.resolve(strict=True), incoming)
        expected = str(item.get("sha256", "")).lower()
        if _sha256(src) != expected:
            raise IntakeRejected(f"{item.get('asset_id')}: SHA-256 of {name} does not match the manifest")
        jobs.append((item, src, name, expected))
    if not jobs:
        raise IntakeRejected("manifest has no generated assets to copy")
    return dest, jobs, manifest, incoming, episode


def intake(incoming: Path, episode_dir: Path) -> Path:
    dest, jobs, manifest, incoming, episode = plan(incoming, episode_dir)
    batch = manifest["batch_id"]
    # only now: create folders, remembering exactly what this run created
    created = []
    try:
        for folder in (episode / "bundle", episode / "bundle" / "gemini", dest):
            if not folder.exists():
                folder.mkdir()
                created.append(folder)
        for item, src, name, expected in jobs:
            target = dest / name
            if os.path.lexists(target):
                raise IntakeRejected(f"{target.name} appeared during intake; refusing to overwrite")
            shutil.copyfile(src, target)
            created.append(target)
            if _sha256(target) != expected:
                raise IntakeRejected(f"{item.get('asset_id')}: copy SHA-256 mismatch")
            item["file"] = f"bundle/gemini/{batch}/{name}"
        shutil.copyfile(incoming / "request.json", dest / "request.json")
        created.append(dest / "request.json")
        (dest / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        created.append(dest / "manifest.json")
    except Exception:
        # remove only what this run created, deepest first; never a pre-existing folder
        for p in reversed(created):
            try:
                if p.is_dir() and not p.is_symlink():
                    p.rmdir()                  # only if empty: never removes anything we did not create
                elif os.path.lexists(p):
                    p.unlink()
            except OSError:
                pass
        raise
    print(f"copied {len(jobs)} file(s) to {dest.relative_to(episode)}")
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

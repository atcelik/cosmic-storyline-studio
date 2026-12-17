import hashlib, json, sys
from pathlib import Path
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import intake_gemini_batch as ig
from intake_gemini_batch import IntakeRejected, intake


def _batch(tmp_path, batch_id="ep02-b1"):
    inc = tmp_path / "INCOMING" / "b"
    inc.mkdir(parents=True)
    img = inc / "S001__EP02_A1.png"
    Image.new("RGB", (64, 32), (1, 2, 3)).save(img)
    h = hashlib.sha256(img.read_bytes()).hexdigest()
    request = {"batch_id": batch_id, "episode_id": "ep02"}
    manifest = {"batch_id": batch_id, "episode_id": "ep02", "assets": [
        {"asset_id": "EP02_A1", "shot_id": "S001", "status": "generated", "file": "S001__EP02_A1.png", "sha256": h}]}
    (inc / "request.json").write_text(json.dumps(request))
    (inc / "manifest.json").write_text(json.dumps(manifest))
    ep = tmp_path / "ep02"
    ep.mkdir()
    return inc, ep, img


def _set_manifest(inc, **changes):
    m = json.loads((inc / "manifest.json").read_text())
    r = json.loads((inc / "request.json").read_text())
    for k, v in changes.items():
        if k in ("file", "sha256"):
            m["assets"][0][k] = v
        elif k == "request_batch":
            r["batch_id"] = v
        else:
            m[k] = v
    if "batch_id" in changes:
        r["batch_id"] = changes["batch_id"]
    (inc / "manifest.json").write_text(json.dumps(m))
    (inc / "request.json").write_text(json.dumps(r))


def _tree(p):
    return sorted(str(x.relative_to(p)) for x in p.rglob("*")) if p.exists() else []


def test_valid_batch_copies_with_checksum_and_source_is_unchanged(tmp_path):
    inc, ep, img = _batch(tmp_path)
    before = hashlib.sha256(img.read_bytes()).hexdigest()
    dest = intake(inc, ep)
    assert (dest / "S001__EP02_A1.png").read_bytes() == img.read_bytes()
    m = json.loads((dest / "manifest.json").read_text())
    assert m["assets"][0]["file"] == "bundle/gemini/ep02-b1/S001__EP02_A1.png"
    assert hashlib.sha256(img.read_bytes()).hexdigest() == before and img.exists()
    assert (inc / "manifest.json").exists() and (inc / "request.json").exists()


@pytest.mark.parametrize("bad", ["../evil", "..", "a/b", "a\\b", "/tmp/evil", "UPPER", "ab", "x" * 70, "a.b", " sp ace"])
def test_batch_id_traversal_and_bad_forms_are_refused(tmp_path, bad):
    inc, ep, _ = _batch(tmp_path)
    _set_manifest(inc, batch_id=bad)
    outside_before = _tree(tmp_path)
    with pytest.raises(IntakeRejected, match="not allowed"):
        intake(inc, ep)
    assert not (ep / "bundle").exists()
    assert _tree(tmp_path) == outside_before           # nothing created anywhere


@pytest.mark.parametrize("bad_name", ["../../secret.png", "/etc/passwd", "sub/x.png", "..", "a\\b.png"])
def test_file_name_traversal_is_refused_before_any_write(tmp_path, bad_name):
    inc, ep, _ = _batch(tmp_path)
    _set_manifest(inc, file=bad_name)
    with pytest.raises(IntakeRejected, match="unsafe file name|missing|not"):
        intake(inc, ep)
    assert not (ep / "bundle").exists()


def test_bad_checksum_is_refused_and_no_folder_is_created(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    _set_manifest(inc, sha256="0" * 64)
    with pytest.raises(IntakeRejected, match="does not match"):
        intake(inc, ep)
    assert not (ep / "bundle").exists()


def test_symlinked_bundle_is_refused_and_target_stays_empty(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    victim = tmp_path / "victim"; victim.mkdir()
    (ep / "bundle").symlink_to(victim, target_is_directory=True)
    with pytest.raises(IntakeRejected, match="symlink"):
        intake(inc, ep)
    assert list(victim.iterdir()) == []


def test_symlinked_gemini_folder_is_refused(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    victim = tmp_path / "victim"; victim.mkdir()
    (ep / "bundle").mkdir()
    (ep / "bundle" / "gemini").symlink_to(victim, target_is_directory=True)
    with pytest.raises(IntakeRejected, match="symlink"):
        intake(inc, ep)
    assert list(victim.iterdir()) == []


def test_symlinked_batch_folder_is_refused_and_link_target_untouched(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    victim = tmp_path / "victim"; victim.mkdir()
    (ep / "bundle" / "gemini").mkdir(parents=True)
    (ep / "bundle" / "gemini" / "ep02-b1").symlink_to(victim, target_is_directory=True)
    with pytest.raises(IntakeRejected, match="already exists|symlink"):
        intake(inc, ep)
    assert list(victim.iterdir()) == []


def test_second_copy_of_same_batch_is_refused_and_existing_files_kept(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    intake(inc, ep)
    existing = _tree(ep)
    with pytest.raises(IntakeRejected, match="already exists"):
        intake(inc, ep)
    assert _tree(ep) == existing


def test_duplicate_file_names_are_refused(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    m = json.loads((inc / "manifest.json").read_text())
    m["assets"].append(dict(m["assets"][0], asset_id="EP02_A2"))
    (inc / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(IntakeRejected, match="same file name"):
        intake(inc, ep)
    assert not (ep / "bundle").exists()


def test_failure_mid_copy_removes_only_what_this_run_created(tmp_path, monkeypatch):
    inc, ep, _ = _batch(tmp_path)
    (ep / "bundle").mkdir()
    keep = ep / "bundle" / "unrelated.txt"
    keep.write_text("mine")
    real_copy = ig.shutil.copyfile
    def failing(src, dst, *a, **k):
        if str(dst).endswith("request.json"):
            raise OSError("disk full (injected)")
        return real_copy(src, dst, *a, **k)
    monkeypatch.setattr(ig.shutil, "copyfile", failing)
    with pytest.raises(OSError):
        intake(inc, ep)
    assert not (ep / "bundle" / "gemini").exists()     # created by this run, removed
    assert not (ep / "bundle" / "gemini" / "ep02-b1").exists()
    assert keep.read_text() == "mine"                  # pre-existing content untouched
    assert (inc / "S001__EP02_A1.png").exists()       # source untouched

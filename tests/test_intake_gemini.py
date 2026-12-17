import hashlib, json, sys
from pathlib import Path
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import intake_gemini_batch as intake_mod
from intake_gemini_batch import IntakeRejected, intake


def _batch(tmp_path):
    inc = tmp_path / "INCOMING" / "b1"
    inc.mkdir(parents=True)
    img = inc / "S001__EP02_A1.png"
    Image.new("RGB", (64, 32), (1, 2, 3)).save(img)
    h = hashlib.sha256(img.read_bytes()).hexdigest()
    request = {"batch_id": "ep02-b1", "episode_id": "ep02"}
    manifest = {"batch_id": "ep02-b1", "episode_id": "ep02", "assets": [
        {"asset_id": "EP02_A1", "shot_id": "S001", "status": "generated", "file": "S001__EP02_A1.png", "sha256": h}]}
    (inc / "request.json").write_text(json.dumps(request))
    (inc / "manifest.json").write_text(json.dumps(manifest))
    ep = tmp_path / "ep02"
    ep.mkdir()
    return inc, ep, img


def test_copies_with_checksum_and_rewrites_manifest_paths(tmp_path):
    inc, ep, img = _batch(tmp_path)
    dest = intake(inc, ep)
    assert (dest / "S001__EP02_A1.png").read_bytes() == img.read_bytes()
    m = json.loads((dest / "manifest.json").read_text())
    assert m["assets"][0]["file"] == "bundle/gemini/ep02-b1/S001__EP02_A1.png"
    assert img.exists()                                  # the intake source is untouched


def test_bad_checksum_is_refused_and_nothing_is_left(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    m = json.loads((inc / "manifest.json").read_text()); m["assets"][0]["sha256"] = "0" * 64
    (inc / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(IntakeRejected, match="does not match"):
        intake(inc, ep)
    assert not (ep / "bundle" / "gemini" / "ep02-b1").exists()


def test_path_traversal_in_manifest_is_refused(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    m = json.loads((inc / "manifest.json").read_text()); m["assets"][0]["file"] = "../../secret.png"
    (inc / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(IntakeRejected, match="unsafe"):
        intake(inc, ep)


def test_second_copy_of_same_batch_is_refused(tmp_path):
    inc, ep, _ = _batch(tmp_path)
    intake(inc, ep)
    with pytest.raises(IntakeRejected, match="already exists"):
        intake(inc, ep)

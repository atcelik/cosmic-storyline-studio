import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_visual_batch import validate_batch


def _fixture(tmp_path):
    ep = tmp_path / "ep02"
    (ep / "assets" / "generated").mkdir(parents=True)
    (ep / "episode.json").write_text(json.dumps({
        "episode": {"id": "ep02"},
        "beats": [{"id": "B1"}],
        "shots": [{"id": "S001", "beat": "B1"}]
    }))
    media = ep / "assets" / "generated" / "S001__EP02_S001_A01.png"
    Image.new("RGB", (64, 32), (10, 20, 30)).save(media)
    digest = hashlib.sha256(media.read_bytes()).hexdigest()
    request = {
        "schema_version": "1.0.0", "batch_id": "ep02-batch-001", "episode_id": "ep02",
        "requested_by": "claude",
        "asset_requests": [{
            "asset_id": "EP02_S001_A01", "shot_id": "S001", "beat_id": "B1",
            "asset_type": "image", "visual_intent": "A cinematic establishing view of the subject.",
            "prompt": "A detailed cinematic view of a scientifically plausible planetary environment."
        }]
    }
    manifest = {
        "schema_version": "1.0.0", "batch_id": "ep02-batch-001", "episode_id": "ep02",
        "producer": {"agent": "gemini"}, "status": "complete",
        "assets": [{
            "asset_id": "EP02_S001_A01", "shot_id": "S001", "status": "generated",
            "file": "assets/generated/S001__EP02_S001_A01.png", "media_type": "image/png",
            "width": 64, "height": 32, "byte_size": media.stat().st_size,
            "sha256": digest, "source_class": "GENERATED_VISUAL",
            "prompt_used": "A detailed cinematic view of a scientifically plausible planetary environment."
        }]
    }
    req_p, man_p = tmp_path / "request.json", tmp_path / "manifest.json"
    req_p.write_text(json.dumps(request)); man_p.write_text(json.dumps(manifest))
    return ep, req_p, man_p, manifest


def test_valid_visual_batch_passes_without_modifying_episode(tmp_path):
    ep, req, man, _ = _fixture(tmp_path)
    before = (ep / "episode.json").read_bytes()
    errors, warnings, summary = validate_batch(ep, req, man)
    assert errors == []
    assert summary["accepted"] == 1
    assert (ep / "episode.json").read_bytes() == before


def test_manifest_checksum_mismatch_fails(tmp_path):
    ep, req, man, manifest = _fixture(tmp_path)
    manifest["assets"][0]["sha256"] = "0" * 64
    man.write_text(json.dumps(manifest))
    errors, _, _ = validate_batch(ep, req, man)
    assert any("SHA-256 mismatch" in x for x in errors)


def test_missing_manifest_asset_fails(tmp_path):
    ep, req, man, manifest = _fixture(tmp_path)
    manifest["assets"] = []
    manifest["status"] = "failed"
    man.write_text(json.dumps(manifest))
    errors, _, _ = validate_batch(ep, req, man)
    assert any("manifest.assets must be a non-empty array" in x for x in errors)
    assert any("manifest missing requested asset IDs" in x for x in errors)


def test_manifest_cannot_map_asset_to_different_shot(tmp_path):
    ep, req, man, manifest = _fixture(tmp_path)
    manifest["assets"][0]["shot_id"] = "S999"
    man.write_text(json.dumps(manifest))
    errors, _, _ = validate_batch(ep, req, man)
    assert any("returned shot_id does not match request" in x for x in errors)


def test_path_traversal_is_rejected(tmp_path):
    ep, req, man, manifest = _fixture(tmp_path)
    manifest["assets"][0]["file"] = "assets/generated/../../outside.png"
    man.write_text(json.dumps(manifest))
    errors, _, _ = validate_batch(ep, req, man)
    assert any("unsafe relative path" in x for x in errors)


def test_request_shot_must_match_episode_beat(tmp_path):
    ep, req, man, manifest = _fixture(tmp_path)
    request = json.loads(req.read_text())
    request["asset_requests"][0]["beat_id"] = "B2"
    req.write_text(json.dumps(request))
    errors, _, _ = validate_batch(ep, req, man)
    assert any("beat_id does not exist" in x for x in errors)

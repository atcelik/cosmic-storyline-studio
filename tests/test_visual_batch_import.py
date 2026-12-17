import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from import_visual_batch import ImportRejected, import_batch


def _fixture(tmp_path):
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    (repo / "schemas").mkdir()
    (repo / "config").mkdir()
    for name in ("visual-batch-request.schema.json", "visual-batch-manifest.schema.json", "visual-style-config.schema.json"):
        source = ROOT / "schemas" / name
        (repo / "schemas" / name).write_bytes(source.read_bytes())
    style = {
        "schema_version": "1.0.0",
        "identity": {"name": "Cosmic Storyline", "version": "1.0.0", "language": "en", "description": "test"},
        "creative_principles": ["curiosity", "science", "cinema"],
        "visual_language": {
            "composition": [], "lighting": [], "depth_and_scale": [],
            "camera": [], "continuity": [], "quality_bar": []
        },
        "scientific_integrity": ["no invented data"],
        "prohibited": ["no creator imitation"],
        "on_screen_label_policy": "No AI-specific labels, badges or watermarks. Use neutral context labels only when the scene requires them.",
        "visual_method_policy": "Choose the visual method per shot. No fixed percentage or quota for generated visuals."
    }
    (repo / "config" / "visual-style.v1.json").write_text(json.dumps(style))
    ep = tmp_path / "ep02"
    (ep / "assets" / "generated").mkdir(parents=True)
    episode = {
        "schema_version": 2,
        "episode": {"id": "ep02", "title": "Test", "central_question": "What happens?"},
        "beats": [{"id": "B1", "name": "Hook"}],
        "shots": [{"id": "S001", "beat": "B1"}]
    }
    (ep / "episode.json").write_text(json.dumps(episode))
    media = ep / "bundle" / "visual.png"
    media.parent.mkdir()
    Image.new("RGB", (64, 32), (10, 20, 30)).save(media)
    digest = hashlib.sha256(media.read_bytes()).hexdigest()
    request = {
        "schema_version": "1.0.0", "batch_id": "ep02-batch-001", "episode_id": "ep02",
        "requested_by": "claude",
        "visual_identity": {"name": "Cosmic Storyline", "version": "1.0.0", "style_config": "config/visual-style.v1.json"},
        "asset_requests": [{
            "asset_id": "EP02_S001_A01", "shot_id": "S001", "beat_id": "B1",
            "asset_type": "image", "visual_intent": "A cinematic establishing view.",
            "prompt": "A scientifically plausible cinematic view of a planetary environment."
        }]
    }
    manifest = {
        "schema_version": "1.0.0", "batch_id": "ep02-batch-001", "episode_id": "ep02",
        "producer": {"agent": "gemini"}, "status": "complete",
        "assets": [{
            "asset_id": "EP02_S001_A01", "shot_id": "S001", "status": "generated",
            "file": "bundle/visual.png", "media_type": "image/png", "width": 64, "height": 32,
            "byte_size": media.stat().st_size, "sha256": digest, "source_class": "GENERATED_VISUAL",
            "prompt_used": "A scientifically plausible cinematic view of a planetary environment."
        }]
    }
    req_path, manifest_path = tmp_path / "request.json", tmp_path / "manifest.json"
    req_path.write_text(json.dumps(request))
    manifest_path.write_text(json.dumps(manifest))
    return repo, ep, req_path, manifest_path, episode, manifest


def test_default_is_dry_run_and_does_not_modify_episode(tmp_path):
    repo, ep, req, manifest, episode, _ = _fixture(tmp_path)
    before = (ep / "episode.json").read_bytes()
    result = import_batch(ep, req, manifest, repo)
    assert result["result"] == "DRY_RUN"
    assert not (ep / "assets/generated/S001__EP02_S001_A01.png").exists()
    assert (ep / "episode.json").read_bytes() == before


def test_apply_copies_asset_and_maps_existing_shot(tmp_path):
    repo, ep, req, manifest, _, _ = _fixture(tmp_path)
    result = import_batch(ep, req, manifest, repo, apply=True)
    target = ep / "assets/generated/S001__EP02_S001_A01.png"
    updated = json.loads((ep / "episode.json").read_text())
    visual = updated["shots"][0]["visual"]
    assert result["result"] == "IMPORTED"
    assert target.exists()
    assert visual["file"] == "assets/generated/S001__EP02_S001_A01.png"
    assert visual["type"] == "still"
    assert visual["source_class"] == "GENERATED_VISUAL"


def test_existing_visual_is_never_replaced(tmp_path):
    repo, ep, req, manifest, episode, _ = _fixture(tmp_path)
    episode["shots"][0]["visual"] = {"type": "still", "file": "assets/approved.png", "source_class": "REAL_PHOTO"}
    (ep / "episode.json").write_text(json.dumps(episode))
    try:
        import_batch(ep, req, manifest, repo, apply=True)
    except ImportRejected as exc:
        assert "refusing to replace existing visual.file" in str(exc)
    else:
        raise AssertionError("expected existing visual replacement to be rejected")
    assert not (ep / "assets/generated/S001__EP02_S001_A01.png").exists()


def test_duplicate_request_asset_ids_are_rejected(tmp_path):
    repo, ep, req, manifest, _, _ = _fixture(tmp_path)
    request = json.loads(req.read_text())
    request["asset_requests"].append(request["asset_requests"][0])
    req.write_text(json.dumps(request))
    try:
        import_batch(ep, req, manifest, repo)
    except ImportRejected as exc:
        assert "duplicate requested asset_id" in str(exc)
    else:
        raise AssertionError("expected duplicate asset request to be rejected")


def test_checksum_mismatch_prevents_all_writes(tmp_path):
    repo, ep, req, manifest, _, data = _fixture(tmp_path)
    data["assets"][0]["sha256"] = "0" * 64
    manifest.write_text(json.dumps(data))
    try:
        import_batch(ep, req, manifest, repo, apply=True)
    except ImportRejected as exc:
        assert "SHA-256 mismatch" in str(exc)
    else:
        raise AssertionError("expected checksum mismatch to be rejected")
    assert not (ep / "assets/generated/S001__EP02_S001_A01.png").exists()


def test_style_identity_must_match_approved_config(tmp_path):
    repo, ep, req, manifest, _, _ = _fixture(tmp_path)
    request = json.loads(req.read_text())
    request["visual_identity"]["version"] = "9.9.9"
    req.write_text(json.dumps(request))
    try:
        import_batch(ep, req, manifest, repo)
    except ImportRejected as exc:
        assert "does not match" in str(exc)
    else:
        raise AssertionError("expected style mismatch to be rejected")


def test_two_generated_assets_cannot_ambiguously_target_same_shot(tmp_path):
    repo, ep, req, manifest, _, data = _fixture(tmp_path)
    second = dict(data['assets'][0])
    second['asset_id'] = 'EP02_S001_A02'
    second['file'] = 'bundle/visual-2.png'
    media = ep / 'bundle' / 'visual-2.png'
    Image.new('RGB', (64, 32), (30, 20, 10)).save(media)
    second['byte_size'] = media.stat().st_size
    second['sha256'] = hashlib.sha256(media.read_bytes()).hexdigest()
    data['assets'].append(second)
    manifest.write_text(json.dumps(data))
    request = json.loads(req.read_text())
    extra = dict(request['asset_requests'][0])
    extra['asset_id'] = 'EP02_S001_A02'
    request['asset_requests'].append(extra)
    req.write_text(json.dumps(request))
    try:
        import_batch(ep, req, manifest, repo)
    except ImportRejected as exc:
        assert 'multiple generated assets target one visual slot' in str(exc)
    else:
        raise AssertionError('expected ambiguous shot mapping to be rejected')


def test_shot_with_existing_nasa_visual_is_refused(tmp_path):
    repo, ep, req, manifest, episode, _ = _fixture(tmp_path)
    episode["shots"][0]["visual"] = {"type": "still", "search_query": "saturn rings", "credit": "NASA"}
    (ep / "episode.json").write_text(json.dumps(episode))
    try:
        import_batch(ep, req, manifest, repo, apply=True)
    except ImportRejected as exc:
        assert "refusing to replace" in str(exc)
    else:
        raise AssertionError("expected NASA visual to be refused")
    assert not (ep / "assets/generated/S001__EP02_S001_A01.png").exists()


def test_shot_with_planned_ai_visual_is_refused(tmp_path):
    repo, ep, req, manifest, episode, _ = _fixture(tmp_path)
    episode["shots"][0]["visual"] = {"type": "still", "source_class": "GENERATED_VISUAL", "gen": {"kind": "ai", "prompt": "x", "seed": 1}}
    (ep / "episode.json").write_text(json.dumps(episode))
    try:
        import_batch(ep, req, manifest, repo, apply=True)
    except ImportRejected as exc:
        assert "already has a visual" in str(exc)
    else:
        raise AssertionError("expected planned AI visual to be refused")


def test_apply_writes_clean_visual_with_provenance(tmp_path):
    repo, ep, req, manifest, _, _ = _fixture(tmp_path)
    import_batch(ep, req, manifest, repo, apply=True)
    visual = json.loads((ep / "episode.json").read_text())["shots"][0]["visual"]
    assert set(visual) == {"type", "file", "source_class", "provenance"}
    prov = visual["provenance"]
    assert prov["origin"] == "gemini-import" and prov["batch_id"] == "ep02-batch-001"
    assert prov["asset_id"] == "EP02_S001_A01" and prov["sha256"] and prov["imported_at"]
    assert prov["producer"] == {"agent": "gemini"}


def test_second_apply_reuses_the_same_import(tmp_path):
    repo, ep, req, manifest, _, _ = _fixture(tmp_path)
    import_batch(ep, req, manifest, repo, apply=True)
    report = import_batch(ep, req, manifest, repo, apply=True)
    assert report["assets"][0]["action"] == "reuse"


def test_failure_after_copy_rolls_back_asset_and_episode(tmp_path, monkeypatch):
    import import_visual_batch as ivb
    repo, ep, req, manifest, _, _ = _fixture(tmp_path)
    before = (ep / "episode.json").read_bytes()
    def boom(path, value):
        raise OSError("disk full (injected)")
    monkeypatch.setattr(ivb, "_atomic_json_write", boom)
    try:
        import_batch(ep, req, manifest, repo, apply=True)
    except OSError:
        pass
    else:
        raise AssertionError("expected the injected failure")
    assert not (ep / "assets/generated/S001__EP02_S001_A01.png").exists()
    assert (ep / "episode.json").read_bytes() == before
    assert not (ep / ".visual-import.lock").exists()


def test_concurrent_import_is_refused_by_lock(tmp_path):
    repo, ep, req, manifest, _, _ = _fixture(tmp_path)
    (ep / ".visual-import.lock").write_text("pid=999\n")
    try:
        import_batch(ep, req, manifest, repo, apply=True)
    except ImportRejected as exc:
        assert "another visual import" in str(exc)
    else:
        raise AssertionError("expected lock refusal")
    assert (ep / ".visual-import.lock").exists()


def _video_fixture(tmp_path, seconds):
    import shutil as _sh, subprocess as _sp, hashlib as _h
    if not _sh.which("ffmpeg"):
        import pytest
        pytest.skip("ffmpeg not installed")
    repo, ep, req, manifest, episode, data = _fixture(tmp_path)
    media = ep / "bundle" / "clip.mp4"
    media.parent.mkdir(exist_ok=True)
    _sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size=64x36:rate=30:duration={seconds}",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", str(media)], check=True)
    request = json.loads(req.read_text()); request["asset_requests"][0]["asset_type"] = "video"
    req.write_text(json.dumps(request))
    asset = data["assets"][0]
    asset.update({"file": "bundle/clip.mp4", "media_type": "video/mp4", "width": 64, "height": 36,
                  "byte_size": media.stat().st_size, "sha256": _h.sha256(media.read_bytes()).hexdigest()})
    manifest.write_text(json.dumps(data))
    return repo, ep, req, manifest


def test_video_shorter_than_its_shot_is_refused(tmp_path):
    repo, ep, req, manifest = _video_fixture(tmp_path, 1)
    try:
        import_batch(ep, req, manifest, repo)
    except ImportRejected as exc:
        assert "shorter than its shot" in str(exc)
    else:
        raise AssertionError("expected a short clip to be refused")


def test_video_with_disallowed_codec_is_refused(tmp_path, monkeypatch):
    import validate_visual_batch as vvb
    repo, ep, req, manifest = _video_fixture(tmp_path, 8)
    monkeypatch.setattr(vvb, "_video_codec", lambda path: "mpeg4")
    try:
        import_batch(ep, req, manifest, repo)
    except ImportRejected as exc:
        assert "codec mpeg4 is not allowed" in str(exc)
    else:
        raise AssertionError("expected codec refusal")

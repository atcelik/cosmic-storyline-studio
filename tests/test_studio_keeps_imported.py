"""The studio's visuals step must keep a Gemini file that was imported (no NASA search, no AI redo)."""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "local"))
sys.path.insert(0, str(ROOT))


def test_imported_visual_survives_visuals_step(tmp_path, monkeypatch):
    import studio
    from common import build_timeline, load_config, save_json
    from PIL import Image

    ep_dir = tmp_path / "ep"
    (ep_dir / "assets" / "generated").mkdir(parents=True)
    (ep_dir / "build").mkdir()
    media = ep_dir / "assets" / "generated" / "S001__EP_A1.png"
    Image.new("RGB", (1920, 1080), (5, 5, 20)).save(media)
    visual = {"type": "still", "file": "assets/generated/S001__EP_A1.png", "source_class": "GENERATED_VISUAL",
              "provenance": {"origin": "gemini-import", "batch_id": "b1", "asset_id": "EP_A1", "sha256": "0" * 64}}
    ep = {"schema_version": 2, "episode": {"id": "ep", "title": "t", "language": "en", "central_question": "q"},
          "beats": [{"id": "B1", "name": "Hook"}],
          "shots": [{"id": "S001", "beat": "B1", "voiceover": "A short line here about space.", "visual": visual}]}
    save_json(ep_dir / "episode.json", ep)
    cfg = load_config()
    save_json(ep_dir / "build" / "timeline.json", build_timeline(ep, cfg))

    def no_network(*a, **k):
        raise AssertionError("imported shot must not trigger a NASA search")
    monkeypatch.setattr(studio.subprocess, "run", no_network)
    st = studio.merge(studio.load_json(ROOT / "studio.example.json"), {"image": {"backend": "none"}})
    studio.visuals(ep_dir, st, cfg, argparse.Namespace(draft=False))

    after = json.loads((ep_dir / "episode.json").read_text())["shots"][0]["visual"]
    assert after == visual

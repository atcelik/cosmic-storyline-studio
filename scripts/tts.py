#!/usr/bin/env python3
"""Generate voice-over per shot, measure real durations, write build/timeline.json.
Usage: tts.py episodes/ep01/episode.json [--engine kokoro|piper|dummy]
'piper' is a local, free voice for languages Kokoro lacks (Turkish: tr_TR-fahrettin-medium, -fettah-, -dfki-);
the voice model is downloaded once into voices/ (about 60 MB).
'dummy' makes tone bursts so the rest of the pipeline can be tested without a TTS install.
Optional lexicon: episodes/epXX/lexicon.json  {"Enceladus": "en-sell-uh-dus"}  (plain-text replacements, check by ear)."""
import argparse, hashlib, json, sys, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from common import *

SR = 24000


def write_wav(path, x, sr=SR):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def dummy(text, sr=SR):
    rng = np.random.default_rng(abs(hash(text)) % (2**32))
    out = []
    for _ in text.split():
        n = int(sr * 0.17)
        f = rng.uniform(150, 260)
        tt = np.arange(n) / sr
        out.append(0.15 * np.sin(2 * np.pi * f * tt) * np.hanning(n))
        out.append(np.zeros(int(sr * 0.2 * (0.8 + 0.4 * rng.random()))))
    return np.concatenate(out) if out else np.zeros(1)


class Kokoro:
    def __init__(self, cfg):
        from kokoro import KPipeline  # pip install kokoro soundfile ; apt install espeak-ng
        self.p = KPipeline(lang_code=cfg["tts"]["lang_code"])
        self.voice, self.speed = cfg["tts"]["voice"], cfg["tts"]["speed"]

    def __call__(self, text):
        chunks = []
        for _, _, audio in self.p(text, voice=self.voice, speed=self.speed):
            a = audio.detach().cpu().numpy() if hasattr(audio, "detach") else np.asarray(audio)
            chunks.append(a.astype(np.float32))
        return np.concatenate(chunks)


VOICES = ROOT / "voices"
SAME_LANGUAGE = {"tr_TR": ["tr_TR-fahrettin-medium", "tr_TR-fettah-medium", "tr_TR-dfki-medium"]}
VOICE_URLS = ["https://huggingface.co/rhasspy/piper-voices/resolve/{rev}/{fam}/{code}/{name}/{q}/{code}-{name}-{q}{ext}"]
REVISIONS = ["main", "v1.0.0"]


def fetch_voice(voice):
    """voices/<voice>.onnx (+ .onnx.json), downloaded once from the rhasspy/piper-voices repository.
    Mac run 2026-12-13: piper-tts's own downloader got HTTP 404; this one tries the main branch and the v1.0.0
    release, sends a normal User-Agent, and names every address it tried when it fails."""
    import urllib.request, urllib.error
    model = VOICES / f"{voice}.onnx"
    if model.exists() and model.with_suffix(".onnx.json").exists():
        return model
    code, name, q = voice.split("-", 2)
    fam = code.split("_")[0]
    VOICES.mkdir(exist_ok=True)
    tried = []
    for rev in REVISIONS:
        ok = True
        for ext in (".onnx.json", ".onnx"):
            dest = VOICES / f"{voice}{ext}"
            if dest.exists() and dest.stat().st_size > 0:
                continue
            url = VOICE_URLS[0].format(rev=rev, fam=fam, code=code, name=name, q=q, ext=ext)
            print(f"  Piper sesi indiriliyor: {voice}{ext} ({rev})")
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (cosmic-local-studio)"})
                with urllib.request.urlopen(req, timeout=120) as r, open(str(dest) + ".part", "wb") as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b:
                            break
                        f.write(b)
                Path(str(dest) + ".part").replace(dest)
            except (urllib.error.URLError, OSError) as e:
                Path(str(dest) + ".part").unlink(missing_ok=True)
                tried.append(f"{url} -> {getattr(e, 'code', '') or e}")
                ok = False
                break
        if ok:
            return model
    raise IOError("; ".join(tried))



class Piper:
    """Piper (piper-tts, GPL; the Turkish voices are trained on free data sets). Runs on the CPU, faster than real time."""

    def __init__(self, cfg):
        try:
            from piper_tts import PiperVoice
            from piper_tts.config import SynthesisConfig
        except ImportError:
            from piper import PiperVoice  # older name of the package
            from piper.config import SynthesisConfig
        name = cfg["tts"].get("voice") or "tr_TR-fahrettin-medium"
        if "_" not in name:                           # a Kokoro voice name left in the settings
            name = "tr_TR-fahrettin-medium"
        model = None
        tried = []
        for cand in [name] + [v for v in SAME_LANGUAGE.get(name[:5], []) if v != name]:
            try:
                model = fetch_voice(cand)
                if cand != name:
                    print(f"  UYARI: {name} indirilemedi; onun yerine {cand} sesi kullanılıyor")
                break
            except IOError as e:
                tried.append(str(e))
        if model is None:
            raise SystemExit("Piper sesi indirilemedi:\n  " + "\n  ".join(tried) +
                             f"\nDosyaları elle indirip {VOICES}/ klasörüne koyabilirsiniz (.onnx ve .onnx.json).")
        self.voice = PiperVoice.load(str(model))
        speed = float(cfg["tts"].get("speed", 1.0)) or 1.0
        self.syn = SynthesisConfig(length_scale=1.0 / speed)

    def __call__(self, text):
        parts, sr = [], SR
        for ch in self.voice.synthesize(text, syn_config=self.syn):
            parts.append(np.asarray(ch.audio_float_array, dtype=np.float32))
            sr = ch.sample_rate
        x = np.concatenate(parts) if parts else np.zeros(1, np.float32)
        if sr != SR:                                  # Piper voices are 22.05 kHz; the pipeline works at 24 kHz
            n = int(round(len(x) * SR / sr))
            x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
        return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--engine", default=None)
    a = ap.parse_args()
    cfg = load_config()
    base, build = ep_dirs(a.episode)
    ep = load_json(a.episode)
    engine = a.engine or ep.get("voice", {}).get("engine") or cfg["tts"]["engine"]
    if ep.get("voice"):
        cfg["tts"].update({k: v for k, v in ep["voice"].items() if k != "engine"})
    lex = load_json(base / "lexicon.json") if (base / "lexicon.json").exists() else {}
    (build / "audio").mkdir(exist_ok=True)
    cache_f = build / "audio" / "_cache.json"
    cache = load_json(cache_f) if cache_f.exists() else {}
    synth = None
    durs = {}
    for s in ep["shots"]:
        text = (s.get("voiceover") or "").strip()
        if not text:
            continue
        spoken = text
        for k, v in lex.items():
            spoken = spoken.replace(k, v)
        key = hashlib.sha1(f"{engine}|{cfg['tts']}|{spoken}".encode()).hexdigest()
        wav = build / "audio" / f"{s['id']}.wav"
        if cache.get(s["id"], {}).get("key") != key or not wav.exists():
            if engine == "dummy":
                x = dummy(spoken)
            else:
                synth = synth or (Piper(cfg) if engine == "piper" else Kokoro(cfg))
                x = synth(spoken)
            write_wav(wav, x)
            cache[s["id"]] = {"key": key, "dur": len(x) / SR}
            print(f"  {s['id']}: {len(x) / SR:.2f}s")
        durs[s["id"]] = cache[s["id"]]["dur"]
    save_json(cache_f, cache)
    tl = build_timeline(ep, cfg, durs)
    save_json(build / "timeline.json", tl)
    print(f"Timeline: {tl['total'] / 60:.2f} min, {len(tl['shots'])} shots -> build/timeline.json")


if __name__ == "__main__":
    main()

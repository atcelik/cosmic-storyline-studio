"""A quiet space ambience made from scratch (own work, no licence questions): slow detuned drones + filtered noise.
It loops cleanly, so audio.py can repeat it under a video of any length. Replace it with real music in studio.json."""
import wave
from pathlib import Path

import numpy as np


def make_ambient(out, seconds=90, sr=48000, seed=5, root=55.0):
    out = Path(out)
    if out.exists():
        return out
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * sr)) / sr
    L = np.zeros_like(t); R = np.zeros_like(t)
    # partials of a minor-ish chord, each slightly detuned left/right, slowly swelling (periods divide `seconds`: clean loop)
    for k, (ratio, amp) in enumerate([(1, 0.5), (1.5, 0.28), (2, 0.22), (2.4, 0.12), (3, 0.1), (4, 0.05)]):
        f = root * ratio
        swell = 0.55 + 0.45 * np.sin(2 * np.pi * t * (k + 1) / seconds + rng.uniform(0, 6.28))
        L += amp * swell * np.sin(2 * np.pi * (f - 0.07) * t)
        R += amp * swell * np.sin(2 * np.pi * (f + 0.07) * t + 0.5)
    # airy noise, low-passed with a moving average
    for ch in (L, R):
        n = rng.standard_normal(len(t))
        k = 400
        n = np.convolve(n, np.ones(k) / k, mode="same")
        ch += 0.6 * n * (0.6 + 0.4 * np.sin(2 * np.pi * t / seconds))
    x = np.stack([L, R], 1)
    fade = int(0.05 * sr)                      # tiny fades at the loop point, no click
    x[:fade] *= np.linspace(0, 1, fade)[:, None]; x[-fade:] *= np.linspace(1, 0, fade)[:, None]
    x = 0.5 * x / np.abs(x).max()
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    return out

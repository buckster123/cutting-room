#!/usr/bin/env python3
"""cutting-room SFX — a numpy-synthesized event track, no samples needed.

Reads events from the timeline's `sfx` list and bakes one stereo WAV the
assembler muxes under the music bed. Seeded RNG (timeline `sfx_seed`):
renders reproduce exactly. Palette:
  typebar  — filtered noise click with a hard attack (caption reveals)
  typeline — a line of text typing (one typebar per char step)
  stamp    — low thud + brief ring (verdicts, arrivals)
  swell    — sub sine rising into a beat boundary
  zap      — one bright descending zap (the signature moment; use once)
  wind     — soft low noise bed (long quiet beats)
Extend by adding pure functions of (rng, params) to PALETTE.
Usage: synth_sfx.py <timeline.json> <out.wav>
"""
import json
import sys
import wave

import numpy as np

SR = 48000


def _env(n, a, d):
    """Attack-decay envelope, n samples total."""
    e = np.ones(n)
    na, nd = int(a * SR), int(d * SR)
    if na > 0:
        e[:na] = np.linspace(0, 1, na)
    if nd > 0 and nd < n:
        e[-nd:] = np.linspace(1, 0, nd)
    return e


def typebar(rng):
    n = int(0.06 * SR)
    x = rng.standard_normal(n)
    # crude bandpass via diff+smooth: metallic click
    x = np.diff(x, prepend=0.0)
    x = np.convolve(x, np.ones(8) / 8, mode="same")
    return 0.9 * x * _env(n, 0.001, 0.05)


def stamp(rng):
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 62 * t) * np.exp(-t * 18)
    knock = rng.standard_normal(n) * np.exp(-t * 90) * 0.4
    return 1.2 * (body + knock)


def swell(dur=1.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 34 + 14 * (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.linspace(0, 1, n) ** 2 * 0.9


def zap(rng):
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    f = 1800 * np.exp(-t * 9) + 90
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.3 * rng.standard_normal(n) * np.exp(-t * 24)
    return 0.7 * x * _env(n, 0.002, 0.3)


def wind(dur, rng):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    x = np.convolve(x, np.ones(220) / 220, mode="same")  # low rumble-ish
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * np.arange(n) / SR)
    return 0.5 * x * lfo * _env(n, 0.8, 0.8)


PALETTE = {"typebar": typebar, "stamp": stamp, "zap": zap}


def main(timeline_path, out_path):
    tl = json.load(open(timeline_path))
    rng = np.random.default_rng(tl.get("sfx_seed", 1949))
    total = tl["duration_s"] + 1.0
    mix = np.zeros(int(total * SR))

    def place(sig, t):
        i = int(t * SR)
        j = min(i + len(sig), len(mix))
        if i < len(mix):
            mix[i:j] += sig[: j - i]

    for cue in tl.get("sfx", []):
        kind, t = cue["kind"], cue["t"]
        if kind in PALETTE:
            place(PALETTE[kind](rng), t)
        elif kind == "swell":
            place(swell(cue.get("dur", 1.6)), t)
        elif kind == "wind":
            place(wind(cue.get("dur", 8.0), rng), t)
        elif kind == "typeline":
            # a line of text typing: one typebar per char step
            nch = cue.get("chars", 20)
            step = cue.get("step", 0.045)
            for k in range(nch):
                place(PALETTE["typebar"](rng) * (0.8 + 0.2 * ((k * 7) % 3) / 2), t + k * step)

    peak = np.max(np.abs(mix)) or 1.0
    mix = (mix / peak * 0.7 * 32767).astype(np.int16)
    stereo = np.repeat(mix[:, None], 2, axis=1)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(stereo.tobytes())
    print(f"sfx: {out_path} ({total:.1f}s, {len(tl.get('sfx', []))} cues)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

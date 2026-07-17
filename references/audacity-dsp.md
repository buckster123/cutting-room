# Audacity as a headless effects rack (optional layer)

The synth palette *generates*; ffmpeg *mixes and masters*; Audacity fills
the gap between them: real DSP — reverb, EQ, compression, noise reduction,
paulstretch, pitch/tempo — scriptable over a named pipe. No GUI interaction
needed once enabled; the app just has to be running.

## Setup (once)

1. Install Audacity 3.x. Launch it once, quit.
2. Enable the scripting module in `~/.config/audacity/audacity.cfg`:
   change `mod-script-pipe=4` (new) or `=0` to `mod-script-pipe=1`.
3. Launch Audacity (a desktop session must exist; background it).
4. Pipes appear at `/tmp/audacity_script_pipe.to.<uid>` and `.from.<uid>`.

An MCP wrapper exists (github.com/An-3/an3-audacity-mcp) if you want it as
MCP tools; the raw pipe needs no registration and is the leaner path.

## Protocol

Write one command per line to the `.to` pipe, read the `.from` pipe until
`BatchCommand finished: OK` (or `Failed!`). Commands are
`Name: Param=Value Param2="quoted value"`.

```python
def do(cmd, timeout=15):
    with open(TO, "w") as f:
        f.write(cmd + "\n"); f.flush()
    out, t0 = [], time.time()
    with open(FROM) as f:
        while time.time() - t0 < timeout:
            line = f.readline()
            if not line: time.sleep(0.05); continue
            out.append(line.rstrip())
            if line.startswith("BatchCommand finished"): break
    return out
```

## The proven chain (import → effect → export)

```
New:
Import2: Filename="/abs/path/in.wav"
SelectAll:
Reverb: RoomSize=68 Reverberance=42 WetGain=-9 DryGain=0 HfDamping=60
Export2: Filename="/abs/path/out.wav" NumChannels=2
TrackClose:
```

`Export2` is silent (no dialog) and confirms with `Exported to WAV format:`.
Always `TrackClose:` (or `Close:`) between jobs so projects don't stack.

## Effects worth knowing (same param grammar)

- `Reverb:` — RoomSize, Reverberance, WetGain, DryGain, HfDamping, StereoWidth
- `Compressor:` — Threshold, NoiseFloor, Ratio, AttackTime, ReleaseTime
- `Normalize:` — PeakLevel, ApplyGain, RemoveDcOffset
- `FilterCurve:` / `GraphicEq:` — EQ (f0..f_n/v0..v_n point params)
- `NoiseReduction:` — two-step: select noise-only region, `GetNoiseProfile`,
  then select all and run — THE tool for screen-recording hum and room hiss
- `PaulStretch:` — extreme time-stretch for drones from any source
- `ChangePitch:` / `ChangeTempo:` / `ChangeSpeed:`
- `NyquistPrompt: Command="(nyquist code)"` — arbitrary synthesis/DSP escape
  hatch when the built-ins run out
- `GetInfo: Type=Commands Format=JSON` — the full self-documenting surface

## Gotchas

- The pipe only exists while Audacity runs; check before driving.
- Absolute paths only in Filename params.
- Reads can hang if you open the `.from` pipe before sending — send first,
  then read; always timeout.
- Effects apply to the SELECTION — `SelectAll:` first, or select a region
  (`Select: Start=1.0 End=2.5`) for surgical work (e.g. reverb only a tail).
- Headless-ish, not headless: a display session must exist for the app.
  On a server, xvfb-run works.
```

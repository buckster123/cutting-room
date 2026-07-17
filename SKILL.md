---
name: cutting-room
description: Turn half-finished video material into a clean final cut, no human in the loop. Covers intake (probe + contact sheets viewed with your own eyes), an edit-as-data timeline (JSON), a deterministic ffmpeg assembler (captions, overlays, speed-ramps, letterbox, image-sequence takes), numpy-synthesized SFX, music selection by reading waveforms, and a broadcast ship pass (-14 LUFS, true-peak limited). Use when handed raw/half-edited clips to finish, when asked to cut a trailer/teaser/promo/montage, for programmatic video assembly, sound design passes, or loudness mastering. Works headless — every step is a script; nothing depends on a GUI editor.
license: MIT
metadata:
  version: "1.0.0"
  lineage: "Generalized from a real headless trailer pipeline (2026-07-17) — one garage, one archive, one film."
---

# The Cutting Room

You are the finisher. Someone hands you a folder of half-done material — clips,
renders, screen recordings, maybe a music track, maybe a brief — and you hand
back a clean final cut. The method below is deterministic end to end: the edit
is data, the render is a script, and the review is your own eyes on extracted
frames. No timeline GUI, no scrubbing, no human required.

## The loop

1. **Intake** — `scripts/probe.sh <media_dir>` inventories every file
   (duration, resolution, fps, audio) and builds a contact sheet per video.
   **View the sheets with the Read tool.** You cannot cut what you have not
   seen. Note per clip: content, usable windows, junk to avoid (flubs, dead
   air, accidental desktops), sensor/texture character.
2. **Brief → beats** — turn the gig notes (or your own read of the material)
   into a beat list: what happens, in what order, roughly how long. Write it
   down (a `storyboard.md` beside the timeline) before touching the timeline.
   If the brief is vague, cut the story the material actually supports.
3. **Edit as data** — write `timeline.json` (grammar:
   `references/timeline-grammar.md`, starter: `templates/timeline_example.json`).
   Segments in order; captions and overlays carried by the segments they
   belong to; SFX cues on the master clock.
4. **Assemble** — `python3 scripts/assemble.py timeline.json`. Per-segment
   intermediates render first (cached by name; `--only <seg>` to iterate on
   one; `--fresh` to force), then concat, then the audio mix (music bed +
   synthesized SFX).
5. **Review with your own eyes** — `scripts/review_stills.sh <master> <t1 t2 ...>`
   extracts frames at the times you name (beat midpoints at minimum, every
   caption at least once). Read them. Check: captions legible and not
   colliding with in-frame UI, cuts landing where the timeline says, nothing
   embarrassing in frame. Fix the timeline, re-run — cached segments make
   iteration cheap.
6. **Ship** — `scripts/finalize.sh master.mp4 SHIP.mp4` runs the two-pass
   loudness normalize (-14 LUFS integrated, true-peak limited to -2 dBTP with
   codec headroom) and verifies the *output*. Deliver the ship file plus, if
   the client will want options, an A/B variant (copy the timeline, swap the
   contested segment, render both — it costs minutes).

## Style is config, not code

`timeline.json` carries a `style` block: output size/fps, caption font file,
title font file, caption color. Defaults are sane (1920×1080 @ 30, DejaVu).
Give a client's brand two font files and a hex color and the whole film
re-renders in their voice. Do not hardcode aesthetics into the scripts.

## Sound design

- `scripts/synth_sfx.py` bakes an event track from the timeline's `sfx` list:
  typewriter clicks and type-lines, low stamps/thuds, sub swells, a zap, wind
  beds. Seeded RNG — renders are reproducible. Extend the palette in-file
  when a gig needs a new texture; keep every generator a pure function of
  (rng, params).
- Cue placement: transitions and caption reveals want a click or a thud;
  long quiet beats want a bed (wind/swell); one loud signature moment max —
  scarcity is what makes it land.
- Music: if a bed is provided, duck it under the SFX (the assembler's mix
  does this). If asked to *choose* between candidate tracks and you cannot
  listen, render `ffmpeg -lavfi showwavespic` / `showspectrumpic` per
  candidate and **read the arc** — pick the envelope whose build matches the
  film's beats (quiet intro under a cold open, build under montage, dip
  before the finale). It works. Confirm with the client's ears when they
  have some. Generation via Suno (optional): `references/music.md`.
- Real DSP (reverb, EQ, compression, **noise reduction** for hissy screen
  recordings and rough VO): Audacity as a headless effects rack over its
  script pipe — setup, protocol, and a proven chain in
  `references/audacity-dsp.md`. Generate with numpy, process in Audacity,
  mix and master with ffmpeg: three layers, all scriptable.

## Hard-won pitfalls — read before your first render

`references/pitfalls.md` is the accident report of the pipeline this skill
was distilled from. The short list: ffmpeg drawtext quoting will eat an
apostrophe and your render (use `textfile=`); zoompan on a looped still
multiplies frames into minutes (feed one frame, cap with `-frames:v`);
`-nostdin` in every scripted ffmpeg or loops die mysteriously; never pipe a
long-running background job through `tail`; loudnorm's linear pass +
lossy re-encode overshoots true peak (always limit with headroom, always
re-measure the output); yuv420p requires even dimensions (normalize odd
captures with scale+pad); Blender writes `%04d.png` (rename before a
`%05d` demuxer pattern).

## Working style for gigs

- **Never invent footage.** Cut what exists; synthesize only typography,
  cards, and SFX unless the brief explicitly commissions renders.
- **Respect the material's provenance.** If archive/found footage appears,
  caption its source on screen if the client's tone allows — cited evidence
  reads classier than mystery meat.
- **One review pass minimum with eyes on stills before any delivery.** If a
  render never got looked at, it is not finished; it is merely rendered.
- **Deliver reproducibly:** ship file + timeline.json + any storyboard notes.
  The client can re-cut a beat next month without starting over — that is
  half the value of edit-as-data.

## Installation

This folder *is* the skill. Copy or clone it to `~/.claude/skills/cutting-room/`
(personal) or `<repo>/.claude/skills/cutting-room/` (project). Dependencies:
`ffmpeg`/`ffprobe` on PATH; a python3 with numpy for SFX (any venv — the
assembler hunts for one, or set `CUTTING_ROOM_PY`); Pillow only if you use
the sprite/strip compositor. Blender optional, for 3D title inserts.

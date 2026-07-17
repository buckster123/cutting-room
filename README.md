# cutting-room

A Claude skill for turning half-finished video material into a clean final
cut, no human in the loop. Hand a Claude this skill, a folder of clips, and
a brief; get back a shipped, loudness-normalized film plus the edit as data
so any beat can be recut later.

- `SKILL.md` — the method (intake → beats → edit-as-data → assemble →
  review with own eyes → ship)
- `scripts/` — probe (inventory + contact sheets), assemble (deterministic
  ffmpeg renderer: captions, overlays, speed-ramps, cards, image-sequence
  takes), synth_sfx (numpy sound design, seeded), review_stills, finalize
  (-14 LUFS / -2 dBTP two-pass)
- `references/` — timeline grammar, the pitfalls accident report, music
  generation/selection notes
- `templates/` — a starter timeline

**Install:** copy/clone this folder to `~/.claude/skills/cutting-room/`
(or `<repo>/.claude/skills/cutting-room/`). Needs ffmpeg/ffprobe and any
python3 with numpy (set `CUTTING_ROOM_PY` if it lives in a venv).

Distilled from a real production pipeline (a game trailer cut entirely
headless — archive footage, replayed flight telemetry, generated score,
synthesized SFX). Every pitfall in the references cost a real render.

MIT. The subtitle is the house rule: *it's finished when it's been looked at.*

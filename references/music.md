# Music — optional generation and selection

## If a track is provided
Duck it under the SFX (the assembler's mix does this), fade in ~1.2 s,
fade out ~3 s into the tail. Check its loudness arc against the beats
before accepting placement: `ffmpeg -i track.mp3 -lavfi
showwavespic=s=1600x220 arc.png` and look.

## If asked to generate (Suno via hermes-sonus or similar)
- One generation returns two candidates — treat it as a built-in A/B and
  pick by arc (above), then confirm with the client's ears.
- Instrumental prompting: put a symbol-score in the lyrics field with
  `[Section]` tags pacing your beats; styles field carries genre + BPM +
  texture words; exclude_styles is the strongest negative lever.
- Slider gotcha (sunoapi.org wrappers): weirdness/style params may expect
  **0.0–1.0 fractions**, not percentages — 68 errors, 0.68 works.
- Latency: generation can exceed 10 minutes. Submit, save the task id,
  poll patiently or re-query later; credits spend at submit-success.
- MIDI reference trick (from the house's resident Suno operator): feeding
  a MIDI-rendered reference at **10–15% audio influence** makes the model
  upscale the midi's *vibe* into real synths; above ~15% it clones the
  midi timbre instead. Compose the skeleton, let the model dress it.
- Familiarity hooks work: a texture that reminds listeners of something
  beloved (analog 80s synth, tape hiss) buys instant warmth. If one
  arrives uninvited in a good candidate, keep it.

# Pitfalls — the accident report

Every entry below cost a real render. Read once before your first cut.

## ffmpeg

- **drawtext quoting eats apostrophes.** `text='PILOT'S'` detonates the
  filter graph in ways the error message will not explain. Never inline
  text: write it to a file and use `textfile=`. The assembler does this.
- **zoompan multiplies looped stills.** `-loop 1 -t 8` into
  `zoompan=d=240` renders 240 output frames *per input frame* — an 8-second
  push becomes 32 minutes of paper. Feed zoompan ONE input frame and cap
  output with `-frames:v`.
- **`-nostdin` in every scripted call.** ffmpeg eats the loop's stdin
  otherwise; your `for` loop mysteriously runs once.
- **yuv420p needs even dimensions.** Screen captures under fractional
  scaling arrive at sizes like 1920×1033; libx264 refuses. Always normalize:
  `scale=W:H:force_original_aspect_ratio=decrease,pad=W:H:(ow-iw)/2:(oh-ih)/2`.
- **`-ss` before `-i` is fast but keyframe-sparse files still decode
  slowly.** Long archive MP4s can take minutes per seek; run segment
  builds in the background with generous timeouts, never in a 2-minute
  foreground window.
- **Concat with `-c:v copy` needs identical codec/size/fps** across
  intermediates — which is the whole point of normalizing per segment.

## Loudness / ship pass

- **Linear loudnorm + lossy re-encode overshoots true peak.** A -1.5 dBTP
  target measured +0.46 after AAC. Chain a limiter with codec headroom
  (`alimiter=limit=0.7943` ≈ -2 dB, attack 3, release 60) after loudnorm,
  then **re-measure the OUTPUT file**, not the filter's own report.
  `finalize.sh` encodes the whole two-pass recipe.
- Target -14 LUFS integrated for social/web. Music beds usually arrive hot
  (~-9 to -16); the pass exists so you never trust that.

## Process

- **Never pipe a long-running background job through `tail`/`head`.** The
  pipe buffers until EOF; the log looks empty while the job runs and you
  will misdiagnose a healthy render as hung.
- **Background anything slow, then poll a file, not a feeling.** Renders,
  music generation, batch encodes: `run_in_background`, then check
  the output path.
- **Blender writes `filepath + %04d.png`.** Your demuxer pattern is
  probably `frame_%05d.png`. Rename after render, or set the pattern.
- **Music generation is slower than your poller.** Suno-class services can
  take >10 min; a 600 s poll gives up while credits are already spent. The
  task id is durable — re-query and download late rather than re-submit.
- **Choose between music candidates by reading waveforms** when you cannot
  listen (`showwavespic`, `showspectrumpic`): match the loudness arc to the
  film's beats. Confirm with human ears when available.

## Review discipline

- Extract stills at every beat midpoint and every caption window; view them.
  Check caption collisions with in-frame UI, cut points, embarrassing
  frames (cursors, desktops, notifications in screen recordings).
- Contact-sheet every source clip before cutting; note usable windows and
  junk (flubs, dead air) per clip. Telemetry beats memory: if the material
  has sidecar data (flight logs, game replays), trust it over recollection
  of what was flown/played.

# timeline.json — the edit as data

Top level:

```jsonc
{
  "master": "my_film.mp4",       // filename under out/
  "duration_s": 62.0,            // hard master length (sum your segments)
  "style": {                     // optional; defaults shown
    "width": 1920, "height": 1080, "fps": 30,
    "caption_color": "0xF2E8CF",
    "fonts": {                   // paths relative to the timeline
      "caption": "assets/MyMono.ttf",
      "title":   "assets/MyDisplay.ttf"
    }
  },
  "music_bed": "media/track.mp3",  // optional; faded in/out, ducked
  "music_in": 0, "music_vol": 0.75,
  "sfx_seed": 1949,
  "segments": [ ... ],           // in playback order
  "sfx": [ ... ]                 // cues on the MASTER clock
}
```

Segment kinds (all take `"name"`, optional `"captions"`, `"overlays"`, `"bars"`):

```jsonc
// A clip: dur is OUTPUT seconds; with speed, reads dur*speed of source.
{ "name": "hook", "kind": "video", "src": "media/clip.mp4",
  "in": 12.5, "dur": 6, "speed": 1.0 }

// An image sequence (renders, frame dumps): frame_%05d.png by default.
// take.json beside the frames with {"prefix": "X_"} prefixes the segment
// file — provenance marks travel with filenames.
{ "name": "render", "kind": "frames", "src": "takes/shot01", "dur": 4 }

// A still with a slow push (Ken Burns): single-frame input, frame-capped.
{ "name": "document", "kind": "pan", "src": "media/page.png",
  "dur": 8, "zoom": [1.1, 1.3], "ypos": 0.4 }

// A solid card; letterbox animates a bright bar collapsing to a slit.
{ "name": "title", "kind": "card", "dur": 8, "color": "black",
  "letterbox": false }
```

Captions (per segment, times are segment-local):

```jsonc
"captions": [
  { "text": "WHAT THE VIEWER READS", "t0": 0.5, "t1": 4.0,
    "size": 40, "y": "h-170", "x": "(w-text_w)/2",
    "font": "caption", "color": "0xF2E8CF" }
]
```

Overlays (PNG with alpha — logos, strips, badges):

```jsonc
"overlays": [
  { "src": "media/logo.png", "t0": 1.0, "t1": 6.0,
    "w": 820, "x": "(W-w)/2", "y": "H/2+64" }
]
```

`"bars": 0.28` letterboxes a segment with black bars (fraction per side).

SFX cues (master clock):

```jsonc
"sfx": [
  { "kind": "typeline", "t": 1.5, "chars": 28, "step": 0.045 },
  { "kind": "typebar",  "t": 31.2 },
  { "kind": "stamp",    "t": 4.2 },
  { "kind": "swell",    "t": 18.4, "dur": 1.6 },
  { "kind": "wind",     "t": 55.6, "dur": 9.0 },
  { "kind": "zap",      "t": 83.0 }
]
```

Workflow notes: name segments like shots, keep `duration_s` equal to the sum
of segment durations, and iterate with `--only <name>` — everything else
stays cached. A/B a contested beat by copying the timeline, swapping one
segment, and changing `master`.

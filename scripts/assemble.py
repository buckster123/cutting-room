#!/usr/bin/env python3
"""cutting-room assembler — timeline.json in, master mp4 out.

Every segment renders to a uniform intermediate (style block sets size/fps)
in out/segments/ beside the timeline, then the master concatenates them and
lays the audio: optional music bed (faded, ducked) + the synthesized SFX
track from synth_sfx.py.

Segment kinds:
  video  — src file with in/dur (dur = OUTPUT seconds; speed reads speed×
           as much source), optional speed (setpts)
  frames — an image-sequence dir (frame_%05d.png); an optional take.json
           with {"prefix": "..."} (or {"simulated_sensor": true}) prefixes
           the segment file name — provenance marks travel with the file
  pan    — a still image with a slow zoompan (single-frame input,
           -frames:v capped; looping the input first multiplies frames)
  card   — solid color card; "letterbox": true animates a bar opening
Captions ride segments (drawtext via textfile= — never inline text).
Overlays ride segments (PNG strips/logos, scaled, enable-windowed).

Usage: assemble.py <timeline.json> [--only seg_name] [--fresh]
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

TL_PATH = None
ROOT = None
OUT = None
SEGS = None
STYLE = {}


def sh(cmd):
    print("  $", " ".join(str(c) for c in cmd[:12]), "..." if len(cmd) > 12 else "")
    subprocess.run(cmd, check=True, capture_output=True)


def style(key, default):
    return STYLE.get(key, default)


def font(kind):
    f = STYLE.get("fonts", {}).get(kind)
    if f:
        return os.path.join(ROOT, f) if not os.path.isabs(f) else f
    dejavu = "/usr/share/fonts/truetype/dejavu/"
    return dejavu + ("DejaVuSans-Bold.ttf" if kind == "title" else "DejaVuSans.ttf")


def norm_filter():
    w, h, fps = style("width", 1920), style("height", 1080), style("fps", 30)
    return (f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps={fps},format=yuv420p")


def captions_filter(caps):
    capdir = os.path.join(OUT, "captions")
    os.makedirs(capdir, exist_ok=True)
    parts = []
    for c in caps:
        size = c.get("size", 34)
        x = c.get("x", "(w-text_w)/2")
        y = c.get("y", "h-170")
        col = c.get("color", style("caption_color", "0xF2E8CF"))
        fnt = font(c.get("font", "caption"))
        tf = os.path.join(capdir, hashlib.sha1(c["text"].encode()).hexdigest()[:12] + ".txt")
        with open(tf, "w") as f:
            f.write(c["text"])
        parts.append(
            f"drawtext=fontfile={fnt}:textfile={tf}:fontsize={size}"
            f":fontcolor={col}:x={x}:y={y}:borderw=2:bordercolor=black@0.55"
            f":enable='between(t,{c['t0']},{c['t1']})'"
        )
    return parts


def resolve(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def seg_path(seg):
    return os.path.join(SEGS, f"{seg.get('prefix', '')}{seg['name']}.mp4")


def sniff_prefix(seg):
    if seg["kind"] != "frames":
        return
    meta = os.path.join(resolve(seg["src"]), "take.json")
    if os.path.exists(meta):
        m = json.load(open(meta))
        seg["prefix"] = m.get("prefix", "SIMULATED_" if m.get("simulated_sensor") else "")


def build_segment(seg):
    os.makedirs(SEGS, exist_ok=True)
    kind = seg["kind"]
    fps = style("fps", 30)
    w, h = style("width", 1920), style("height", 1080)
    vf = [norm_filter()]
    inp = []

    if kind == "frames":
        pat = os.path.join(resolve(seg["src"]), seg.get("pattern", "frame_%05d.png"))
        if "dur" in seg:
            inp += ["-t", str(seg["dur"])]
        inp += ["-framerate", str(fps), "-i", pat]
    elif kind == "video":
        if "in" in seg:
            inp += ["-ss", str(seg["in"])]
        speed = seg.get("speed", 1.0)
        if "dur" in seg:
            inp += ["-t", str(seg["dur"] * speed)]
        inp += ["-i", resolve(seg["src"])]
        if speed != 1.0:
            vf.insert(0, f"setpts=PTS/{speed}")
    elif kind == "pan":
        dur = seg["dur"]
        frames = int(dur * fps)
        z0, z1 = seg.get("zoom", (1.1, 1.28))
        vf = [
            f"scale=3840:-2,zoompan=z='{z0}+({z1}-{z0})*on/{frames}'"
            f":x='iw/2-(iw/zoom/2)':y='ih*{seg.get('ypos', 0.2)}'"
            f":d={frames}:s={w}x{h}:fps={fps}",
            "format=yuv420p",
        ]
        inp = ["-i", resolve(seg["src"])]
        seg["_frames_cap"] = frames
    elif kind == "card":
        inp = ["-f", "lavfi", "-t", str(seg["dur"]), "-i",
               f"color=c={seg.get('color', 'black')}:s={w}x{h}:r={fps}"]
        if seg.get("letterbox"):
            vf.insert(0,
                "drawbox=x=0:y='ih/2-ih*0.42*(1-min(t/1.2,1))-2'"
                ":w=iw:h='max(4,ih*0.84*(1-min(t/1.2,1)))'"
                f":color={style('caption_color', '0xF2E8CF')}@0.92:t=fill")
    else:
        raise ValueError(f"unknown kind {kind}")

    if "bars" in seg:
        b = seg["bars"]
        vf.append(f"drawbox=x=0:y=0:w=iw:h=ih*{b}:color=black:t=fill")
        vf.append(f"drawbox=x=0:y=ih*(1-{b}):w=iw:h=ih*{b}:color=black:t=fill")
    vf += captions_filter(seg.get("captions", []))

    overlays = seg.get("overlays", [])
    if overlays:
        parts = [f"[0:v]{','.join(vf)}[v0]"]
        for i, ov in enumerate(overlays):
            inp += ["-i", resolve(ov["src"])]
            parts.append(f"[{i + 1}:v]scale={ov.get('w', 800)}:-1[ov{i}]")
            parts.append(
                f"[v{i}][ov{i}]overlay={ov.get('x', '(W-w)/2')}:{ov.get('y', 'H/2+70')}"
                f":enable='between(t,{ov['t0']},{ov['t1']})'[v{i + 1}]"
            )
        cmd = ["ffmpeg", "-y", "-v", "error", "-nostdin", *inp,
               "-filter_complex", ";".join(parts), "-map", f"[v{len(overlays)}]", "-an"]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-nostdin", *inp,
               "-vf", ",".join(vf), "-an"]
    if "dur" in seg and kind == "video":
        cmd += ["-t", str(seg["dur"])]
    if "_frames_cap" in seg:
        cmd += ["-frames:v", str(seg["_frames_cap"])]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", seg_path(seg)]
    sh(cmd)


def numpy_python():
    for cand in [os.environ.get("CUTTING_ROOM_PY"), sys.executable,
                 shutil.which("python3")]:
        if cand and subprocess.run([cand, "-c", "import numpy"],
                                   capture_output=True).returncode == 0:
            return cand
    raise SystemExit("no python with numpy found — pip install numpy in a "
                     "venv and set CUTTING_ROOM_PY to its interpreter")


def main():
    global TL_PATH, ROOT, OUT, SEGS, STYLE
    TL_PATH = os.path.abspath(sys.argv[1])
    ROOT = os.path.dirname(TL_PATH)
    OUT = os.path.join(ROOT, "out")
    SEGS = os.path.join(OUT, "segments")
    tl = json.load(open(TL_PATH))
    STYLE = tl.get("style", {})
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    fresh = "--fresh" in sys.argv

    for seg in tl["segments"]:
        if only and seg["name"] != only:
            continue
        sniff_prefix(seg)
        if not fresh and not only and os.path.exists(seg_path(seg)):
            print(f"== segment {seg['name']} (cached)")
            continue
        print(f"== segment {seg['name']}")
        build_segment(seg)
    if only:
        return

    sfx_wav = os.path.join(OUT, "sfx.wav")
    subprocess.run([numpy_python(),
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), "synth_sfx.py"),
                    TL_PATH, sfx_wav], check=True)

    concat = os.path.join(OUT, "concat.txt")
    with open(concat, "w") as f:
        for seg in tl["segments"]:
            sniff_prefix(seg)
            f.write(f"file '{seg_path(seg)}'\n")

    bed = tl.get("music_bed")
    master = os.path.join(OUT, tl.get("master", "master.mp4"))
    dur = tl["duration_s"]
    cmd = ["ffmpeg", "-y", "-v", "error", "-nostdin",
           "-f", "concat", "-safe", "0", "-i", concat, "-i", sfx_wav]
    if bed:
        cmd += ["-ss", str(tl.get("music_in", 0)), "-i", resolve(bed)]
        fc = (f"[2:a]atrim=0:{dur},afade=t=in:d=1.2,afade=t=out:st={dur - 3}:d=3,"
              f"volume={tl.get('music_vol', 0.75)}[bed];"
              f"[1:a][bed]amix=inputs=2:duration=first:normalize=0[a]")
        cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-t", str(dur), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", master]
    sh(cmd)
    print("master:", master)


if __name__ == "__main__":
    main()

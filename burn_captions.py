#!/usr/bin/env python3
"""Burn captions into a finished vertical clip and upscale to 720x1280.

Usage:
    burn_captions.py --clip <vertical mp4 from generator> --start <abs start s>
        --end <abs end s> --srt <SRT with absolute timestamps> --out <output mp4>

Extracts the SRT segments overlapping [start, end], shifts them to be
relative to the clip start, and burns them with ffmpeg + libass
(Noto Sans Bold, white with black outline, bottom-centre).
"""
import argparse
import os
import re
import subprocess
import sys


def parse_ts(value: str) -> float:
    m = re.fullmatch(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})", value.strip())
    h, mi, s, ms = map(int, m.groups())
    return h * 3600 + mi * 60 + s + ms / 1000.0


def fmt_ts(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    ms_part = ms % 1000
    total_s = ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms_part:03d}"


def load_srt(path: str):
    with open(path, encoding="utf-8-sig") as f:
        content = f.read().strip()
    segments = []
    for block in re.split(r"\n\s*\n", content):
        lines = [ln.strip("\ufeff") for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        if "-->" not in lines[0] and len(lines) > 1 and "-->" in lines[1]:
            lines = lines[1:]
        if not lines or "-->" not in lines[0]:
            continue
        start_raw, end_raw = [p.strip() for p in lines[0].split("-->", 1)]
        text = " ".join(lines[1:]).strip()
        if text:
            segments.append((parse_ts(start_raw), parse_ts(end_raw), text))
    return segments


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", required=True)
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--end", type=float, required=True)
    ap.add_argument("--srt", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    segs = load_srt(args.srt)
    clip_segs = []
    for s, e, t in segs:
        if e < args.start - 0.5 or s > args.end + 0.5:
            continue
        clip_segs.append((max(0.0, s - args.start), max(0.0, e - args.start), t))
    if not clip_segs:
        print("WARNING: no caption segments overlap this clip; copying without captions")
        subprocess.run(["cp", args.clip, args.out], check=True)
        return 0

    tmp_srt = args.out + ".caps.srt"
    lines = []
    for idx, (s, e, t) in enumerate(clip_segs, 1):
        lines += [str(idx), f"{fmt_ts(s)} --> {fmt_ts(e)}", t, ""]
    with open(tmp_srt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"burning {len(clip_segs)} caption lines into {args.out}")

    style = (
        "FontName=Noto Sans,FontSize=28,PrimaryColour=&HFFFFFF,"
        "OutlineColour=&H000000,BorderStyle=1,Outline=2,Shadow=0,"
        "Alignment=2,MarginV=90"
    )
    vf = f"scale=720:1280:flags=lanczos,subtitles={tmp_srt}:force_style='{style}'"
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", args.clip,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        args.out,
    ]
    subprocess.run(cmd, check=True)
    os.remove(tmp_srt)
    print(f"captioned clip written: {args.out} ({os.path.getsize(args.out)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

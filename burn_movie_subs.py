#!/usr/bin/env python3
"""Burn MOVIE-STYLE subtitles into a finished vertical clip.

Movie style (per Braham 2026-12-06, supersedes the no-captions rule):
  - small white text, black outline, BOTTOM of the screen only (lower third),
    like cinema subtitles — never large, never centred in the middle.
  - max 2 lines per cue; long Whisper segments are split into short cues
    (<= 42 chars/line) with time split proportionally by word count.

Writes a real .ass file (not SRT + force_style) so PlayResX/PlayResY match
the 720x1280 output — with SRT + force_style, libass defaults to a
384x288 play resolution and the font renders ~2x too big, centred
mid-screen (the exact failure seen in the first test render).

Usage:
    burn_movie_subs.py --clip <vertical mp4> --start <abs start s>
        --end <abs end s> --srt <SRT with absolute timestamps> --out <mp4>
        [--font-size 26] [--margin-v 70]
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


def fmt_ass(seconds: float) -> str:
    ms = max(0, int(round(seconds * 100)))
    cs = ms % 100
    total_s = ms // 100
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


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


def wrap_words(words, max_chars=42):
    """Greedy word wrap into lines of <= max_chars."""
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def split_segment(start, end, text, max_chars=42):
    """Split one Whisper segment into <=2-line cues, time split by words."""
    words = text.split()
    if not words:
        return []
    lines = wrap_words(words, max_chars)
    if len(lines) <= 2:
        return [(start, end, lines)]
    cues = []
    total_words = len(words)
    t = start
    dur = end - start
    while lines:
        group = lines[:2]
        lines = lines[2:]
        n = sum(len(g.split()) for g in group)
        frac = n / total_words
        t_end = t + dur * frac if lines else end
        cues.append((t, t_end, group))
        t = t_end
    return cues


def ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", required=True)
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--end", type=float, required=True)
    ap.add_argument("--srt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--font-size", type=int, default=26)
    ap.add_argument("--margin-v", type=int, default=70)
    ap.add_argument("--max-chars", type=int, default=42)
    args = ap.parse_args()

    segs = load_srt(args.srt)
    cues = []
    for s, e, t in segs:
        if e < args.start - 0.5 or s > args.end + 0.5:
            continue
        cs, ce = max(0.0, s - args.start), max(0.0, e - args.start)
        cues.extend(split_segment(cs, ce, t, args.max_chars))
    if not cues:
        print("WARNING: no subtitle segments overlap this clip; copying without subtitles")
        subprocess.run(["cp", args.clip, args.out], check=True)
        return 0

    tmp_ass = args.out + ".subs.ass"
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 720\n"
        "PlayResY: 1280\n"
        "WrapStyle: 0\n"
        "\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Movie,Noto Sans,{args.font_size},&HFFFFFF,&HFFFFFF,&H000000,&H000000,"
        f"0,0,0,0,100,100,0,0,1,2,0,2,40,40,{args.margin_v},1\n"
        "\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
        "Effect, Text\n"
    )
    events = []
    for s, e, lines in cues:
        text = "\\N".join(ass_escape(ln) for ln in lines)
        events.append(f"Dialogue: 0,{fmt_ass(s)},{fmt_ass(e)},Movie,,0,0,0,,{text}")
    with open(tmp_ass, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events) + "\n")
    print(f"burning {len(cues)} movie-style subtitle cues into {args.out}")

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", args.clip,
        "-vf", f"ass={tmp_ass}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        args.out,
    ]
    subprocess.run(cmd, check=True)
    os.remove(tmp_ass)
    print(f"subtitled clip written: {args.out} ({os.path.getsize(args.out)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

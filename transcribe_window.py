#!/usr/bin/env python3
"""Transcribe one 60s window with local faster-whisper base, write an SRT
with ABSOLUTE VOD timestamps (offset by --start), for burn_movie_subs.py.

Usage: transcribe_window.py --window <mp4> --start <abs start s> --out <srt>
"""
import argparse
import os
import sys

BASE = os.path.expanduser("~/workspace/gta6-clips")
MODEL_DIR = f"{BASE}/models/faster-whisper-base"


def fmt_ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", required=True)
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    from faster_whisper import WhisperModel
    model = WhisperModel(MODEL_DIR, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(args.window, language="en", vad_filter=True)
    segs = list(segments)
    with open(args.out, "w", encoding="utf-8") as f:
        for i, s in enumerate(segs, 1):
            f.write(f"{i}\n{fmt_ts(args.start + s.start)} --> "
                    f"{fmt_ts(args.start + s.end)}\n{s.text.strip()}\n\n")
    print(f"wrote {args.out}: {len(segs)} segments")
    return 0


if __name__ == "__main__":
    sys.exit(main())

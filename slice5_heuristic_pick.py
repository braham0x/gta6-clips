#!/usr/bin/env python3
"""Slice-4 heuristic highlight picker (NO Gemini calls).

Gemini 503'd "high demand" on the quota test 2026-11-24 ~16:40 WAT, so
highlights are picked from the slice-5 transcript (VOD hours 14-16h26m,
chunks 28-32) by speech energy: exclamations, caps, laughter, emphasis
words, quotable lines. Slides a 60s window over the slice and ranks
windows by summed segment energy, requiring a minimum speech density so
dead-air / music-only stretches are skipped. Prints the top candidate
windows with their highest-energy lines so a human can pick 3 spread
across the slice.

Usage: .venv/bin/python slice4_heuristic_pick.py
"""
import json
import os
import re

BASE = os.path.expanduser("~/workspace/gta6-clips")
START = 50399.216
END = 59184.0
WIN = 60.0
STEP = 5.0
MIN_SEP = 600.0  # seconds between picked windows

LAUGH = re.compile(r"\b(haha|hehe|lmao|lol|hahaha)\b", re.I)
EMPHASIS = re.compile(
    r"\b(fuck|fucking|shit|damn|crazy|insane|wild|no way|oh my god|let'?s go|"
    r"bro|what the|holy|jesus|goddamn)\b",
    re.I,
)

def seg_score(text):
    s = 0.0
    s += 3.0 * text.count("!")
    s += 1.0 * text.count("?")
    s += 3.0 * len(LAUGH.findall(text))
    s += 1.0 * len(EMPHASIS.findall(text))
    caps = [w for w in re.findall(r"[A-Za-z']+", text) if len(w) >= 3 and w.isupper()]
    s += 2.0 * len(caps)
    return s

segs = []
for i in range(28, 33):
    with open(f"{BASE}/transcribe_scratch/chunk_{i:02d}.json") as f:
        segs.extend(json.load(f))
segs.sort(key=lambda s: s["start"])
kept = []
for sg in segs:
    s, e = sg["start"], sg["end"]
    if e <= START or s >= END:
        continue
    kept.append({"start": max(s, START), "end": min(e, END), "text": sg["text"]})
print(f"{len(segs)} segments in chunks 28-32, {len(kept)} overlap slice 5")

for sg in kept:
    sg["score"] = seg_score(sg["text"])
    sg["words"] = len(sg["text"].split())

# Slide 60s windows, step 5s
windows = []
t = START
while t + WIN <= END:
    inside = [sg for sg in kept if sg["end"] > t and sg["start"] < t + WIN]
    words = sum(sg["words"] for sg in inside)
    score = sum(sg["score"] for sg in inside)
    if len(inside) >= 8 and words >= 80 and score > 0:
        top = max(inside, key=lambda sg: sg["score"])
        windows.append({"start": t, "end": t + WIN, "score": score,
                        "words": words, "nseg": len(inside), "top": top})
    t += STEP
windows.sort(key=lambda w: w["score"], reverse=True)
print(f"{len(windows)} candidate windows (density + energy filters)")

picked = []
for w in windows:
    if all(abs(w["start"] - p["start"]) >= MIN_SEP for p in picked):
        picked.append(w)
    if len(picked) >= 8:
        break

def fmt(s):
    s = int(round(s))
    return f"{s//3600}:{(s%3600)//60:02d}:{s%60:02d}"

print("\nTop candidate windows (absolute VOD time):")
for i, w in enumerate(picked, 1):
    print(f"\n#{i} score={w['score']:.0f} words={w['words']} segs={w['nseg']} "
          f"{fmt(w['start'])} -> {fmt(w['end'])} "
          f"(slice-rel {w['start']-START:.1f}-{w['end']-START:.1f}s)")
    print(f"    best line [{fmt(w['top']['start'])}, +{w['top']['score']:.0f}]: "
          f"{w['top']['text'].strip()!r}")

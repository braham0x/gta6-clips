#!/usr/bin/env python3
"""Nov 20 VOD heuristic highlight picker (NO Gemini calls).

Adapted from slice5_heuristic_pick.py for Dom's Nov 20 VOD
("thanksgiving. GTA 6 STREAM!", 6h53m, 24,818s).

SAFE gameplay regions ONLY (frame survey 2026-12-02):
  Region A: 14300-18900s  (gameplay; IRL/Omegle ends ~14200s)
  Region B: 21000-24600s  (gameplay; IRL kitchen break ~18900-21000s,
                           Xbox idle screen at the very end ~24600s)
Cutting outside these regions repeats the Nov 18 gym-clips disaster.

Slides a 60s window over the merged transcript, ranks by speech energy
(exclamations, caps, laughter, emphasis words), requires speech density.
Prints top candidate windows with their highest-energy lines so a human
can frame-verify before cutting.

Usage: .venv/bin/python nov20_heuristic_pick.py
"""
import json
import os
import re

BASE = os.path.expanduser("~/workspace/gta6-clips")
REGIONS = [(14300.0, 18900.0), (21000.0, 24600.0)]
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
for i in range(14):
    with open(f"{BASE}/transcribe_scratch_nov20/chunk_{i:02d}.json") as f:
        segs.extend(json.load(f))
segs.sort(key=lambda s: s["start"])
print(f"{len(segs)} segments total in Nov 20 transcript")

def in_safe(s, e):
    return any(s >= rs and e <= re_ for rs, re_ in REGIONS)

kept = []
for sg in segs:
    s, e = sg["start"], sg["end"]
    if in_safe(s, e):
        kept.append({"start": s, "end": e, "text": sg["text"]})
print(f"{len(kept)} segments inside safe gameplay regions")

for sg in kept:
    sg["score"] = seg_score(sg["text"])
    sg["words"] = len(sg["text"].split())

windows = []
for rs, re_ in REGIONS:
    t = rs
    while t + WIN <= re_:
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
          f"{fmt(w['start'])} -> {fmt(w['end'])} (VOD {w['start']:.0f}-{w['end']:.0f}s)")
    print(f"    best line [{fmt(w['top']['start'])}, +{w['top']['score']:.0f}]: "
          f"{w['top']['text'].strip()!r}")
    # also print the 3 highest-energy lines in the window for context
    inside = [sg for sg in kept if sg["end"] > w["start"] and sg["start"] < w["end"]]
    top3 = sorted(inside, key=lambda sg: sg["score"], reverse=True)[:3]
    for sg in top3:
        if sg is not w["top"]:
            print(f"    line [{fmt(sg['start'])}, +{sg['score']:.0f}]: {sg['text'].strip()!r}")

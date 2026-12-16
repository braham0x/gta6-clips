#!/usr/bin/env python3
"""Dec 8-12 batch: cut 5 frame-verified clips, no captions.

Windows (all frame-verified on the VOD 2026-12-04, 4 frames each):
  Dec 8  Nov 20 VOD 15040-15100  van shootout       score 9
  Dec 9  Nov 20 VOD 16090-16150  dirt bike jump    score 20
  Dec 10 Nov 20 VOD 17805-17865  propane explosion score 21
  Dec 11 Nov 20 VOD 16390-16450  bank balance      score 14
  Dec 12 Nov 18 VOD 30305-30365  seaplane sunset   (first-death window re-cut)
Rejected same day, NOT built: 22915 strip club, 16825 dark interior,
23435 bedroom/BDSM props + CHAPTER III card, 14305 black screen,
21735 slow story cutscene, 15345 weapon wheel + dark warehouse (weak),
15695 armored-car setup (pause menu mid-clip).
Fresh win names win_07..win_10 (win_01..win_06 already exist in output9);
seaplane uses output4/win_11_seaplane.mp4. Never reuse win_01..win_06.
"""
import json
import os
import subprocess
import sys

BASE = os.path.expanduser("~/workspace/gta6-clips")
VOD20 = f"{BASE}/footage/dom-gta6-2026-11-20-720p60.mp4"
VOD18 = f"{BASE}/footage/dom-gta6-2026-11-18-720p60.mp4"
OUT9 = f"{BASE}/shorts-gen/output9"
OUT4 = f"{BASE}/shorts-gen/output4"
CLIPS = f"{BASE}/clips"

sys.path.insert(0, f"{BASE}/shorts-gen")
from shorts_generator.local.clipper import crop_highlights_local

CLIPS_TO_BUILD = [
    dict(win="win_07", vod=VOD20, start=15040, dur=60, outdir=OUT9,
         title="Dom's work van job turns into a shootout", score=9,
         hook="How do I get in here?",
         slug="thevicevault-gta6-van-shootout.mp4"),
    dict(win="win_08", vod=VOD20, start=16090, dur=60, outdir=OUT9,
         title="Dom jumps a dirt bike over the cops in GTA 6", score=20,
         hook="Fuck fuck fuck fuck absolutely not",
         slug="thevicevault-gta6-dirt-bike-jump.mp4"),
    dict(win="win_09", vod=VOD20, start=17805, dur=60, outdir=OUT9,
         title="Dom blows up a propane tank in GTA 6", score=21,
         hook="Holy fucking shit out of all things I hit I hit a fucking propane tank",
         slug="thevicevault-gta6-propane-explosion.mp4"),
    dict(win="win_10", vod=VOD20, start=16390, dur=60, outdir=OUT9,
         title="Dom checks his bank balance mid-escape in GTA 6", score=14,
         hook="I think we're good now wait no what the fuck how do I money in the fucking bank?",
         slug="thevicevault-gta6-bank-balance.mp4"),
    dict(win="win_11_seaplane", vod=VOD18, start=30305, dur=60, outdir=OUT4,
         title="Dom escapes by seaplane at sunset in GTA 6", score=43,
         hook="Woo-ooh! Now keep on fucking climbing.",
         slug="thevicevault-gta6-seaplane-escape.mp4"),
]


def run(cmd):
    print("+ " + " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], flush=True)
        print(r.stderr[-2000:], flush=True)
        raise SystemExit(f"FAILED: {' '.join(cmd)}")
    return r


results = []
for c in CLIPS_TO_BUILD:
    win_path = os.path.join(c["outdir"], c["win"] + ".mp4")
    if not os.path.exists(win_path) or os.path.getsize(win_path) == 0:
        run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(c["start"]),
             "-i", c["vod"], "-t", str(c["dur"]),
             "-c:v", "libx264", "-preset", "fast", "-crf", "20",
             "-c:a", "aac", "-b:a", "128k", win_path])
        print(f"extracted {c['win']}: {os.path.getsize(win_path)} bytes", flush=True)
    else:
        print(f"reuse existing {win_path}", flush=True)

    r = crop_highlights_local(win_path,
        [{"title": c["title"], "start_time": 0.0, "end_time": float(c["dur"]),
          "score": c["score"], "hook_sentence": c["hook"]}],
        aspect_ratio="9:16", out_dir=c["outdir"])
    got = r[0].get("clip_url")
    print(f"-> clip_url={got} error={r[0].get('error')}", flush=True)
    if not got or not os.path.exists(got):
        raise SystemExit(f"clipper failed for {c['win']}: {r}")
    dest = os.path.join(CLIPS, c["slug"])
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", got,
         "-vf", "scale=720:1280:flags=lanczos",
         "-c:v", "libx264", "-preset", "fast", "-crf", "20",
         "-c:a", "aac", "-b:a", "128k", dest])
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-show_entries", "stream=width,height,codec_name",
         "-of", "json", dest], capture_output=True, text=True)
    info = json.loads(probe.stdout)
    print(f"BUILT {dest}: {info}", flush=True)
    results.append({"title": c["title"], "vod_start": c["start"],
                    "vod_end": c["start"] + c["dur"], "score": c["score"],
                    "hook_sentence": c["hook"], "clip_url": dest,
                    "probe": info})

with open(f"{CLIPS}/dec8-12-batch-result.json", "w") as f:
    json.dump(results, f, indent=2)
print("ALL 5 BUILT", flush=True)

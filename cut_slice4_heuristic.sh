#!/bin/bash
# Heuristic cut of 3 gameplay clips from slice 4 (NO Gemini calls).
# Gemini 503'd "high demand" on the quota test 2026-11-24 ~16:40 WAT, so
# these highlights were picked from the slice-4 transcript by energy scoring
# (exclamations, caps, laughter, emphasis words) — see
# slice4_heuristic_pick.py. Slice start keyframe K=43199.216; ranked times
# below are SLICE-relative.
#
# Picks (verified gameplay on screen by frame check before cutting):
#  - 12:07:24 police highway chase (frame: police sedan on highway, SOUTHWIND)
#  - 12:37:09 night burning street fight (frame: burning car, police lights)
#  - 13:09:59 Jason's house at night (frame: stilt house, yard, interior)
# REJECTED: 13:32:19 window (score 34, 2nd highest) — frame check showed
# an in-game strip-club scene (topless NPC dancing at a pole). Not safe
# for YT Shorts / IG. Do not cut it.
# Also passed over: 12:22:54 static interior dialogue (score 30, no action),
# 13:21:09 phone-screen first half (score 22), 12:53:34 blur/shop mix
# (score 17), 13:43:14 black frame at mid-window (score 17).
#
# NO burned-in captions (Braham 2026-11-24): finals are the raw generator
# cuts upscaled to 720x1280 H.264 + AAC (same encode settings
# burn_captions.py used, minus the subtitles filter).
#
# Usage: bash cut_slice4_heuristic.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
SLICE=$BASE/footage/dom-gta6-2026-11-18-part4-gameplay.mp4
OUTDIR=$BASE/shorts-gen/output7
K=43199.216
LOG=$BASE/slice4-heuristic-run.log

exec >> "$LOG" 2>&1
echo "=== heuristic cut started $(date -u +%FT%TZ) ==="

mkdir -p "$OUTDIR"
"$BASE/.venv/bin/python" - "$SLICE" "$OUTDIR" <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/gta6-clips/shorts-gen"))
from shorts_generator.local.clipper import crop_highlights_local

slice_path, out_dir = sys.argv[1], sys.argv[2]
# slice-relative times; VOD = K + slice time
highlights = [
    {"title": "Cops chase Dom down the highway in GTA 6", "start_time": 445.0, "end_time": 505.0,
     "score": 28, "hook_sentence": "Stop the fucking vehicle now!"},
    {"title": "Dom fights through a burning street in GTA 6", "start_time": 2230.0, "end_time": 2290.0,
     "score": 38, "hook_sentence": "Bitch! Ow!"},
    {"title": "Dom renovates Jason's house in GTA 6", "start_time": 4200.0, "end_time": 4260.0,
     "score": 14, "hook_sentence": "we really made it a GTA 6 boys"},
]
for h in highlights:
    print(f"clipping: {h['title']} {h['start_time']:.1f}-{h['end_time']:.1f}s score={h['score']}", flush=True)

results = crop_highlights_local(slice_path, highlights, aspect_ratio="9:16", out_dir=out_dir)
for r in results:
    print(f"-> {r.get('title')}: clip_url={r.get('clip_url')} error={r.get('error')}", flush=True)

with open(os.path.expanduser("~/workspace/gta6-clips/clips/slice4-heuristic-result.json"), "w") as f:
    json.dump(results, f, indent=2)
print("heuristic results written to clips/slice4-heuristic-result.json")
PYEOF
RC=$?
echo "crop exit: $RC"

# Upscale raw cuts (404x720 mpeg4) to 720x1280 H.264 + AAC, NO captions.
if [ $RC -eq 0 ]; then
  for pair in "short_01.mp4:thevicevault-gta6-cop-chase-highway.mp4" \
              "short_02.mp4:thevicevault-gta6-burning-street-fight.mp4" \
              "short_03.mp4:thevicevault-gta6-jasons-house-renovation.mp4"; do
    src="${pair%%:*}"; dst="${pair#*:}"
    ffmpeg -y -loglevel error -i "$OUTDIR/$src" \
      -vf scale=720:1280:flags=lanczos -c:v libx264 -preset fast -crf 20 \
      -c:a aac -b:a 128k "$BASE/clips/$dst"
    echo "upscaled $src -> clips/$dst"
  done
  echo "upscale done"
fi

echo "=== heuristic cut finished $(date -u +%FT%TZ) rc=$RC ==="
exit $RC

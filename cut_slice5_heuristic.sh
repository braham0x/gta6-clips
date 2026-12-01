#!/bin/bash
# Heuristic cut of 3 gameplay clips from slice 5 (NO Gemini calls).
# Slice 5: VOD hours 14-16h26m (50399.216 -> 59184), chunks 28-32.
# Picks (frame-verified gameplay before cutting, 2026-11-25):
#  - 14:17:19 Lucia meets Matia, bar/street dialogue (frames: street
#    dialogue + bar scene with Lucia behind the bar)
#  - 14:28:14 bar job hunt (frames: bar dialogue throughout)
#  - 15:35:39 night car grab, cops closing in (frames: police car,
#    night street chase throughout)
# REJECTED: 14:06:14 window (score 24) — mid-window frame is black/dead.
# REJECTED: 14:40:19 window (score 23) — frame shows a shirtless man
# reclining on a bed with sexual dialogue ("that pussy fucking smells
# good"); not safe for YT Shorts / IG. Do not cut it.
# REJECTED: 15:54:19 window (score 23) — mid-window frame is a blurred
# transition, not gameplay. 16:14:44 window (score 16) — frame shows
# Dom's IRL bedroom (pink shirt, Christmas wreath, Minions), i.e. the
# stream's IRL outro, not GTA 6. Do not cut it.
# 14:55:49 dock scene (score 25) was passed over — quiet dialogue, weaker
# than the three picked.
#
# NO burned-in captions (Braham 2026-11-24): finals are the raw generator
# cuts upscaled to 720x1280 H.264 + AAC.
#
# Usage: bash cut_slice5_heuristic.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
SLICE=$BASE/footage/dom-gta6-2026-11-18-part5-gameplay.mp4
OUTDIR=$BASE/shorts-gen/output8
K=50399.216
LOG=$BASE/slice5-heuristic-run.log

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
    {"title": "Lucia introduces Dom to Matia in GTA 6", "start_time": 1040.0, "end_time": 1100.0,
     "score": 31, "hook_sentence": "Get the fuck out of your bro!"},
    {"title": "Dom looks for work in a GTA 6 bar", "start_time": 1695.0, "end_time": 1755.0,
     "score": 43, "hook_sentence": "Fuck a fun, bro!"},
    {"title": "Dom grabs the car as the cops close in GTA 6", "start_time": 5740.0, "end_time": 5800.0,
     "score": 39, "hook_sentence": "Grab the fucking car!"},
]
for h in highlights:
    print(f"clipping: {h['title']} {h['start_time']:.1f}-{h['end_time']:.1f}s score={h['score']}", flush=True)

results = crop_highlights_local(slice_path, highlights, aspect_ratio="9:16", out_dir=out_dir)
for r in results:
    print(f"-> {r.get('title')}: clip_url={r.get('clip_url')} error={r.get('error')}", flush=True)

with open(os.path.expanduser("~/workspace/gta6-clips/clips/slice5-heuristic-result.json"), "w") as f:
    json.dump(results, f, indent=2)
print("heuristic results written to clips/slice5-heuristic-result.json")
PYEOF
RC=$?
echo "crop exit: $RC"

# Upscale raw cuts (404x720 mpeg4) to 720x1280 H.264 + AAC, NO captions.
if [ $RC -eq 0 ]; then
  for pair in "short_01.mp4:thevicevault-gta6-lucia-meets-matia.mp4" \
              "short_02.mp4:thevicevault-gta6-bar-job-hunt.mp4" \
              "short_03.mp4:thevicevault-gta6-grab-the-car.mp4"; do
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

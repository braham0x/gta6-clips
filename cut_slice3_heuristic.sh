#!/bin/bash
# Heuristic cut of 3 gameplay clips from slice 3 (NO Gemini calls).
# Gemini free tier is exhausted for today (429 RESOURCE_EXHAUSTED, retry in
# ~15.5h) plus 503 high-demand errors on the slice-3 generator run, so these
# highlights were picked from the slice-3 transcript by energy scoring
# (exclamations, caps, laughter, emphasis words) — see slice3_heuristic_pick.py.
# Slice start keyframe K=35999.216; ranked times below are SLICE-relative,
# caption burn uses ABSOLUTE VOD times (K + slice time).
#
# Picks (verified gameplay on screen by frame check before cutting):
#  - 10:51:59 beach fight with NPCs (frame: Jason vs NPCs on beach gym)
#  - 11:15:34 getaway goes wrong (frame: Jason driving pickup, chase)
#  - 11:42:54 underwater panic (frame: Jason scuba diving, fish/coral)
# REJECTED: 10:33:34 window (score 51) — frame check showed an in-game
# strip-club scene (topless NPC). Not safe for YT Shorts / IG. Do not cut.
#
# Usage: bash cut_slice3_heuristic.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
SLICE=$BASE/footage/dom-gta6-2026-11-18-part3-gameplay.mp4
OUTDIR=$BASE/shorts-gen/output6
ABS_SRT=$BASE/clips/slice3-absolute.srt
K=35999.216
LOG=$BASE/slice3-heuristic-run.log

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
    {"title": "Dom starts a beach fight in GTA 6", "start_time": 3120.0, "end_time": 3180.0,
     "score": 38, "hook_sentence": "Beat my fucking ass, nigga!"},
    {"title": "Dom's GTA 6 getaway goes completely wrong", "start_time": 4535.0, "end_time": 4595.0,
     "score": 62, "hook_sentence": "Oh shit! What the fuck?"},
    {"title": "Dom panics underwater in GTA 6", "start_time": 6175.0, "end_time": 6235.0,
     "score": 48, "hook_sentence": "Something got me! It's got me!"},
]
for h in highlights:
    print(f"clipping: {h['title']} {h['start_time']:.1f}-{h['end_time']:.1f}s score={h['score']}", flush=True)

results = crop_highlights_local(slice_path, highlights, aspect_ratio="9:16", out_dir=out_dir)
for r in results:
    print(f"-> {r.get('title')}: clip_url={r.get('clip_url')} error={r.get('error')}", flush=True)

with open(os.path.expanduser("~/workspace/gta6-clips/clips/slice3-heuristic-result.json"), "w") as f:
    json.dump(results, f, indent=2)
print("heuristic results written to clips/slice3-heuristic-result.json")
PYEOF
RC=$?
echo "crop exit: $RC"

# Burn captions (absolute VOD timestamps) into final clip files.
if [ $RC -eq 0 ]; then
  "$BASE/.venv/bin/python" "$BASE/burn_captions.py" \
    --clip "$OUTDIR/short_01.mp4" --start 39119 --end 39179 \
    --srt "$ABS_SRT" --out "$BASE/clips/thevicevault-gta6-beach-fight.mp4"
  "$BASE/.venv/bin/python" "$BASE/burn_captions.py" \
    --clip "$OUTDIR/short_02.mp4" --start 40534 --end 40594 \
    --srt "$ABS_SRT" --out "$BASE/clips/thevicevault-gta6-getaway-goes-wrong.mp4"
  "$BASE/.venv/bin/python" "$BASE/burn_captions.py" \
    --clip "$OUTDIR/short_03.mp4" --start 42174 --end 42234 \
    --srt "$ABS_SRT" --out "$BASE/clips/thevicevault-gta6-underwater-panic.mp4"
  echo "caption burn done"
fi

echo "=== heuristic cut finished $(date -u +%FT%TZ) rc=$RC ==="
exit $RC

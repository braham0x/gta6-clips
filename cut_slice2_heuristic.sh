#!/bin/bash
# Heuristic cut of 3 gameplay clips from slice 2 (NO Gemini calls).
# Gemini gemini-3.5-flash is 503-ing on every ranking call, so these
# highlights were picked from the slice-2 transcript by energy scoring
# (exclamations, laughter, caps, quotable lines) — see slice2-run.log.
# Slice start keyframe K=28199.216; ranked times below are SLICE-relative,
# caption burn uses ABSOLUTE VOD times (K + slice time).
#
# Usage: bash cut_slice2_heuristic.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
SLICE=$BASE/footage/dom-gta6-2026-11-18-part2-gameplay.mp4
OUTDIR=$BASE/shorts-gen/output4
ABS_SRT=$BASE/clips/slice2-absolute.srt
K=28199.216
LOG=$BASE/slice2-heuristic-run.log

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
    {"title": "Lucia body-slams her way out of prison", "start_time": 509.784, "end_time": 569.784,
     "score": 59, "hook_sentence": "Damn! Body slamming niggas and shit!"},
    {"title": "Dom loses it in a GTA 6 shootout", "start_time": 1709.784, "end_time": 1769.784,
     "score": 70, "hook_sentence": "Die! Die! Die! Die! Die! Die! Die! Die!"},
    {"title": "Dom tries for the first death in GTA 6", "start_time": 2069.784, "end_time": 2129.784,
     "score": 43, "hook_sentence": "I was trying to have the first death on GTA."},
]
for h in highlights:
    print(f"clipping: {h['title']} {h['start_time']:.1f}-{h['end_time']:.1f}s score={h['score']}", flush=True)

results = crop_highlights_local(slice_path, highlights, aspect_ratio="9:16", out_dir=out_dir)
for r in results:
    print(f"-> {r.get('title')}: clip_url={r.get('clip_url')} error={r.get('error')}", flush=True)

with open(os.path.expanduser("~/workspace/gta6-clips/clips/slice2-heuristic-result.json"), "w") as f:
    json.dump(results, f, indent=2)
print("heuristic results written to clips/slice2-heuristic-result.json")
PYEOF
RC=$?
echo "crop exit: $RC"

# Burn captions (absolute VOD timestamps) into final clip files.
if [ $RC -eq 0 ]; then
  "$BASE/.venv/bin/python" "$BASE/burn_captions.py" \
    --clip "$OUTDIR/short_01.mp4" --start 28709 --end 28769 \
    --srt "$ABS_SRT" --out "$BASE/clips/thevicevault-gta6-lucia-prison-fight.mp4"
  "$BASE/.venv/bin/python" "$BASE/burn_captions.py" \
    --clip "$OUTDIR/short_02.mp4" --start 29909 --end 29969 \
    --srt "$ABS_SRT" --out "$BASE/clips/thevicevault-gta6-die-die-die-shootout.mp4"
  "$BASE/.venv/bin/python" "$BASE/burn_captions.py" \
    --clip "$OUTDIR/short_03.mp4" --start 30269 --end 30329 \
    --srt "$ABS_SRT" --out "$BASE/clips/thevicevault-gta6-first-death-gta6.mp4"
  echo "caption burn done"
fi

echo "=== heuristic cut finished $(date -u +%FT%TZ) rc=$RC ==="
exit $RC

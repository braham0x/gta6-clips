#!/bin/bash
# RESUME of cut_slice3_heuristic.sh after a VM/runtime restart killed it
# mid-clip-2. Clip 1 (short_01.mp4) is complete; clip 2 was killed during
# _reframe_vertical (leftover .cut.mp4 + .silent.mp4 are overwritten on
# re-run); clip 3 never started. This script redoes clips 2-3 only, then
# burns captions for all three. Same times/titles as cut_slice3_heuristic.sh.
set -u
BASE=~/workspace/gta6-clips
SLICE=$BASE/footage/dom-gta6-2026-11-18-part3-gameplay.mp4
OUTDIR=$BASE/shorts-gen/output6
ABS_SRT=$BASE/clips/slice3-absolute.srt
LOG=$BASE/slice3-heuristic-resume-run.log

exec >> "$LOG" 2>&1
echo "=== heuristic resume started $(date -u +%FT%TZ) ==="

"$BASE/.venv/bin/python" - "$SLICE" "$OUTDIR" <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/gta6-clips/shorts-gen"))
from shorts_generator.local.clipper import crop_clip_local

slice_path, out_dir = sys.argv[1], sys.argv[2]
# (out_name, title, start, end) — slice-relative times
jobs = [
    ("short_02.mp4", "Dom's GTA 6 getaway goes completely wrong", 4535.0, 4595.0),
    ("short_03.mp4", "Dom panics underwater in GTA 6", 6175.0, 6235.0),
]
for name, title, s, e in jobs:
    print(f"resuming: {title} {s:.1f}-{e:.1f}s -> {name}", flush=True)
    try:
        out = crop_clip_local(slice_path, s, e, "9:16", os.path.join(out_dir, name))
        print(f"-> {title}: {out}", flush=True)
    except Exception as ex:
        print(f"-> {title} FAILED: {ex}", flush=True)
print("resume crop done")
PYEOF
RC=$?
echo "crop exit: $RC"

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

echo "=== heuristic resume finished $(date -u +%FT%TZ) rc=$RC ==="
exit $RC

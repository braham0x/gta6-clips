#!/bin/bash
# Re-clip highlights ranked 4-6 from clips/slice1-result.json.
# NO Gemini calls — uses only the already-ranked highlights.
# (reclip_saved.sh does ranks 1-3, already cut. This does ranks 4-6.)
#
# Usage: bash reclip_saved2.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
SLICE=$BASE/footage/dom-gta6-2026-11-18-part1-2h.mp4
OUTDIR=$BASE/shorts-gen/output2
LOG=$BASE/reclip2-run.log

exec >> "$LOG" 2>&1
echo "=== reclip2 started $(date -u +%FT%TZ) ==="

# Pause background full-VOD transcription while clipping (CPU contention).
TRAN_PID=$(pgrep -f '^\.venv/bin/python transcribe_chunks\.py --all$' | head -1)
if [ -n "$TRAN_PID" ]; then kill -STOP "$TRAN_PID"; echo "paused transcription pid $TRAN_PID"; fi

"$BASE/.venv/bin/python" - "$SLICE" "$OUTDIR" <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/gta6-clips/shorts-gen"))
from shorts_generator.local.clipper import crop_highlights_local

slice_path, out_dir = sys.argv[1], sys.argv[2]
with open(os.path.expanduser("~/workspace/gta6-clips/clips/slice1-result.json")) as f:
    result = json.load(f)

# Ranks 4-6 by score — the three NOT cut by reclip_saved.sh.
highlights = sorted(result["highlights"], key=lambda h: h.get("score", 0), reverse=True)[3:6]
for h in highlights:
    print(f"clipping: {h['title']} {h['start_time']:.1f}-{h['end_time']:.1f}s score={h.get('score')}", flush=True)

results = crop_highlights_local(slice_path, highlights, aspect_ratio="9:16", out_dir=out_dir)
for r in results:
    print(f"-> {r.get('title')}: clip_url={r.get('clip_url')} error={r.get('error')}", flush=True)

with open(os.path.expanduser("~/workspace/gta6-clips/clips/reclip2-result.json"), "w") as f:
    json.dump(results, f, indent=2)
print("reclip2 results written to clips/reclip2-result.json")
PYEOF
RC=$?
echo "reclip2 exit: $RC"

if [ -n "${TRAN_PID:-}" ]; then kill -CONT "$TRAN_PID" 2>/dev/null; echo "resumed transcription pid $TRAN_PID"; fi
echo "=== reclip2 finished $(date -u +%FT%TZ) rc=$RC ==="
exit $RC

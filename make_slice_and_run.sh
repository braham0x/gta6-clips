#!/bin/bash
# Build the first-2-hours slice of the Dom VOD, build its SRT cache from
# transcribed chunks 0-3, then run the AI-Youtube-Shorts-Generator on it.
# Pauses the background full-VOD transcription while the generator clips
# (CPU contention), then resumes it.
#
# Usage: bash make_slice_and_run.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
VOD=$BASE/footage/dom-gta6-2026-11-18-720p60.mp4
SLICE=$BASE/footage/dom-gta6-2026-11-18-part1-2h.mp4
OUTDIR=$BASE/shorts-gen/output
SLICE_SRT=$OUTDIR/dom-gta6-2026-11-18-part1-2h.srt
KEYFILE=~/.config/gta6-clips/gemini.key
LOG=$BASE/slice1-run.log

exec >> "$LOG" 2>&1
echo "=== slice run started $(date -u +%FT%TZ) ==="

# 1. Wait for chunks 0-3 to be transcribed (max 60 min)
for i in 0 1 2 3; do
  waited=0
  while [ ! -f "$BASE/transcribe_scratch/chunk_0${i}.json" ]; do
    sleep 30; waited=$((waited+30))
    if [ "$waited" -ge 3600 ]; then echo "TIMEOUT waiting for chunk $i"; exit 1; fi
  done
  echo "chunk $i ready"
done

# 2. Pause background full transcription (resume at the end)
# Match the python process itself, not the launch shell (whose cmdline also
# contains the string). The python's argv starts with .venv/bin/python.
TRAN_PID=$(pgrep -f '^\.venv/bin/python transcribe_chunks\.py --all$' | head -1)
if [ -n "$TRAN_PID" ]; then kill -STOP "$TRAN_PID"; echo "paused transcription pid $TRAN_PID"; fi

# 3. Build the 2h slice (stream copy, fast)
if [ ! -f "$SLICE" ]; then
  ffmpeg -y -loglevel error -ss 0 -t 7200 -i "$VOD" -c copy "$SLICE"
  echo "slice built: $(stat -c %s "$SLICE") bytes"
fi

# 4. Merge chunk JSONs 0-3 into the generator's SRT cache for the slice
mkdir -p "$OUTDIR"
~/workspace/gta6-clips/.venv/bin/python - "$SLICE_SRT" <<'PYEOF'
import json, os, sys
out = sys.argv[1]
segs = []
for i in range(4):
    with open(os.path.expanduser(f"~/workspace/gta6-clips/transcribe_scratch/chunk_0{i}.json")) as f:
        segs.extend(json.load(f))
segs.sort(key=lambda s: s["start"])
def fmt(s):
    # total ms -> HH:MM:SS,mmm. divmod returns (quotient, remainder):
    # total_s//60 = total minutes, total_s%60 = seconds, etc.
    ms = max(0, int(round(s * 1000)))
    total_s, ms = divmod(ms, 1000)
    total_m, s2 = divmod(total_s, 60)
    h, m2 = divmod(total_m, 60)
    return f"{h:02d}:{m2:02d}:{s2:02d},{ms:03d}"
lines = []
for idx, sg in enumerate(segs, 1):
    lines += [str(idx), f"{fmt(sg['start'])} --> {fmt(sg['end'])}", sg["text"], ""]
with open(out, "w") as f:
    f.write("\n".join(lines))
print(f"slice SRT: {len(segs)} segments -> {out}")
PYEOF

# 5. Run the generator on the slice (transcription skipped via cache)
cd "$BASE/shorts-gen"
export LLM_PROVIDER=gemini
export GEMINI_API_KEY=$(cat "$KEYFILE")
# gemini-2.5-flash returns 404 "no longer available to new users" for this
# key (2026-11-22); gemini-3.5-flash verified working with the genai client.
export GEMINI_MODEL=gemini-3.5-flash
export LOCAL_WHISPER_MODEL=$BASE/models/faster-whisper-base
export LOCAL_OUTPUT_DIR=$OUTDIR
"$BASE/.venv/bin/python" main.py "$SLICE" --mode local --num-clips 3 \
  --aspect-ratio 9:16 --language en \
  --output-json "$BASE/clips/slice1-result.json"
GEN_RC=$?
echo "generator exit: $GEN_RC"

# 6. Resume background transcription
if [ -n "${TRAN_PID:-}" ]; then kill -CONT "$TRAN_PID" 2>/dev/null; echo "resumed transcription pid $TRAN_PID"; fi

echo "=== slice run finished $(date -u +%FT%TZ) rc=$GEN_RC ==="
exit $GEN_RC

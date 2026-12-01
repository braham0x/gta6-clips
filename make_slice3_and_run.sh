#!/bin/bash
# Slice 3: REAL GTA 6 gameplay, VOD hours 10-12 (next batch after the repair batch).
# Gameplay verified from 28240s to end of VOD. Slice 2 covered 7h50m-9h50m
# (clips 7-9). Slice 3 covers hours 10-12, chunks 20-23.
# Slice starts at the keyframe 35999.216 (largest keyframe <= 36000; keyframes
# every 2.0s at .216 offset) so stream-copy starts exactly there and all
# timestamp shifts are exact.
#
# Slice: 35999.216 -> 43199.216 (10h -> 12h), chunks 19-23 merged
# (chunk 19 only for the 0.784s sliver before 36000; clamped into window).
# Builds slice-relative SRT cache (shift -35999.216) for the generator
# and an absolute-timestamp SRT for burn_captions.py.
# Then runs the generator (Gemini gemini-3.5-flash, 3 clips).
# If Gemini 503s/429s, the caller falls back to the heuristic script.
#
# Usage: bash make_slice3_and_run.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
VOD=$BASE/footage/dom-gta6-2026-11-18-720p60.mp4
SLICE_START=35999.216
SLICE_LEN=7200
SLICE=$BASE/footage/dom-gta6-2026-11-18-part3-gameplay.mp4
OUTDIR=$BASE/shorts-gen/output5
SLICE_SRT=$OUTDIR/dom-gta6-2026-11-18-part3-gameplay.srt
ABS_SRT=$BASE/clips/slice3-absolute.srt
KEYFILE=~/.config/gta6-clips/gemini.key
LOG=$BASE/slice3-run.log

exec >> "$LOG" 2>&1
echo "=== slice3 run started $(date -u +%FT%TZ) ==="
echo "slice start $SLICE_START (keyframe), len $SLICE_LEN"

# 1. Wait for chunks 19-23 to be transcribed (they are done, but be safe)
for i in 19 20 21 22 23; do
  f="$BASE/transcribe_scratch/chunk_$(printf %02d $i).json"
  if [ ! -f "$f" ]; then echo "MISSING chunk $i ($f)"; exit 1; fi
  echo "chunk $i ready"
done

# 2. Build the 2h slice (stream copy, fast; -ss lands exactly on keyframe)
if [ ! -f "$SLICE" ]; then
  ffmpeg -y -loglevel error -ss "$SLICE_START" -t "$SLICE_LEN" -i "$VOD" -c copy "$SLICE"
  echo "slice built: $(stat -c %s "$SLICE") bytes"
fi

# 3. Merge chunk JSONs 19-23 into slice-relative + absolute SRTs
mkdir -p "$OUTDIR"
~/workspace/gta6-clips/.venv/bin/python - "$SLICE_SRT" "$ABS_SRT" "$SLICE_START" "$SLICE_LEN" <<'PYEOF'
import json, os, sys
rel_out, abs_out, start_s, len_s = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
end_s = start_s + len_s
segs = []
for i in range(19, 24):
    with open(os.path.expanduser(f"~/workspace/gta6-clips/transcribe_scratch/chunk_{i:02d}.json")) as f:
        segs.extend(json.load(f))
segs.sort(key=lambda s: s["start"])
# Keep segments overlapping [start_s, end_s]; clamp into the window.
kept = []
for sg in segs:
    s, e = sg["start"], sg["end"]
    if e <= start_s or s >= end_s:
        continue
    kept.append({"start": max(s, start_s), "end": min(e, end_s), "text": sg["text"]})
print(f"slice3 SRT: {len(segs)} segments in chunks 19-23, {len(kept)} overlap window")
def fmt(s, shift=0.0):
    ms = max(0, int(round((s - shift) * 1000)))
    total_s, ms = divmod(ms, 1000)
    total_m, s2 = divmod(total_s, 60)
    h, m2 = divmod(total_m, 60)
    return f"{h:02d}:{m2:02d}:{s2:02d},{ms:03d}"
def write_srt(path, shift):
    lines = []
    for idx, sg in enumerate(kept, 1):
        lines += [str(idx), f"{fmt(sg['start'], shift)} --> {fmt(sg['end'], shift)}", sg["text"], ""]
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print(f"wrote {path} ({len(kept)} segments, shift {shift})")
write_srt(rel_out, start_s)   # slice-relative: generator cache
write_srt(abs_out, 0.0)       # absolute VOD timestamps: burn_captions.py
PYEOF

# 4. Run the generator on the slice (transcription skipped via cache)
cd "$BASE/shorts-gen"
export LLM_PROVIDER=gemini
export GEMINI_API_KEY=$(cat "$KEYFILE")
export GEMINI_MODEL=gemini-3.5-flash
export LOCAL_WHISPER_MODEL=$BASE/models/faster-whisper-base
export LOCAL_OUTPUT_DIR=$OUTDIR
"$BASE/.venv/bin/python" main.py "$SLICE" --mode local --num-clips 3 \
  --aspect-ratio 9:16 --language en \
  --output-json "$BASE/clips/slice3-result.json"
GEN_RC=$?
echo "generator exit: $GEN_RC"

echo "=== slice3 run finished $(date -u +%FT%TZ) rc=$GEN_RC ==="
exit $GEN_RC

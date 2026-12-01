#!/bin/bash
# Slice 4: REAL GTA 6 gameplay, VOD hours 12-14 (next batch after clip 13).
# Gameplay verified from 28240s to end of VOD. Slice 3 covered 10h-12h
# (clips 10-12). Slice 4 covers hours 12-14, chunks 24-27.
# Slice starts at keyframe 43199.216 (largest keyframe <= 43200; keyframes
# every 2.0s at .216 offset) so stream-copy starts exactly there and all
# timestamp shifts are exact.
#
# Slice: 43199.216 -> 50399.216 (12h -> 14h), chunks 23-27 merged
# (chunk 23 only for the 0.784s sliver before 43200; clamped into window).
# Builds slice-relative SRT cache (shift -43199.216) for the generator
# and an absolute-timestamp SRT for reference.
# NO Gemini run: the model 503'd "high demand" on the quota test 2026-11-24
# ~16:40 WAT, so highlights are picked by transcript-energy heuristic
# (slice4_heuristic_pick.py) and cut with cut_slice4_heuristic.sh.
# NO burned-in captions (Braham 2026-11-24): finals are the raw generator
# cuts upscaled to 720x1280 if needed.
#
# Usage: bash make_slice4.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
VOD=$BASE/footage/dom-gta6-2026-11-18-720p60.mp4
SLICE_START=43199.216
SLICE_LEN=7200
SLICE=$BASE/footage/dom-gta6-2026-11-18-part4-gameplay.mp4
OUTDIR=$BASE/shorts-gen/output7
SLICE_SRT=$OUTDIR/dom-gta6-2026-11-18-part4-gameplay.srt
ABS_SRT=$BASE/clips/slice4-absolute.srt
LOG=$BASE/slice4-run.log

exec >> "$LOG" 2>&1
echo "=== slice4 run started $(date -u +%FT%TZ) ==="
echo "slice start $SLICE_START (keyframe), len $SLICE_LEN"

# 1. Check chunks 23-27 are transcribed
for i in 23 24 25 26 27; do
  f="$BASE/transcribe_scratch/chunk_$(printf %02d $i).json"
  if [ ! -f "$f" ]; then echo "MISSING chunk $i ($f)"; exit 1; fi
  echo "chunk $i ready"
done

# 2. Build the 2h slice (stream copy, fast; -ss lands exactly on keyframe)
if [ ! -f "$SLICE" ]; then
  ffmpeg -y -loglevel error -ss "$SLICE_START" -t "$SLICE_LEN" -i "$VOD" -c copy "$SLICE"
  echo "slice built: $(stat -c %s "$SLICE") bytes"
else
  echo "slice already exists: $(stat -c %s "$SLICE") bytes"
fi

# 3. Merge chunk JSONs 23-27 into slice-relative + absolute SRTs
mkdir -p "$OUTDIR"
~/workspace/gta6-clips/.venv/bin/python - "$SLICE_SRT" "$ABS_SRT" "$SLICE_START" "$SLICE_LEN" <<'PYEOF'
import json, os, sys
rel_out, abs_out, start_s, len_s = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
end_s = start_s + len_s
segs = []
for i in range(23, 28):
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
print(f"slice4 SRT: {len(segs)} segments in chunks 23-27, {len(kept)} overlap window")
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
write_srt(abs_out, 0.0)       # absolute VOD timestamps: reference
PYEOF

echo "=== slice4 run finished $(date -u +%FT%TZ) rc=$? ==="

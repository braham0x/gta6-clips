#!/bin/bash
# Dec 7 clip: sheriff crash aftermath (21320-21380s, heuristic score 38).
# Frame-verified 2026-12-03 (3/3 on VOD): Lucia down on the roadside,
# sheriff truck crashed off-road, drive-off. Cop-adjacent (2 stars) but a
# crash aftermath, not a chase/shootout. NO burned-in captions.
set -u
BASE=~/workspace/gta6-clips
VOD=$BASE/footage/dom-gta6-2026-11-20-720p60.mp4
OUTDIR=$BASE/shorts-gen/output9
LOG=$BASE/dec7-sheriff-run.log
exec >> "$LOG" 2>&1
echo "=== Dec 7 sheriff cut started $(date -u +%FT%TZ) ==="
mkdir -p "$OUTDIR"
if [ ! -s "$OUTDIR/win_04.mp4" ]; then
  ffmpeg -y -loglevel error -ss 21320 -i "$VOD" -t 60 \
    -c:v libx264 -preset fast -crf 20 -c:a aac -b:a 128k "$OUTDIR/win_04.mp4"
  echo "extracted win_04: $(stat -c%s "$OUTDIR/win_04.mp4") bytes"
fi
"$BASE/.venv/bin/python" - "$OUTDIR" <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/gta6-clips/shorts-gen"))
from shorts_generator.local.clipper import crop_highlights_local
out_dir = sys.argv[1]
r = crop_highlights_local(os.path.join(out_dir, "win_04.mp4"),
    [{"title": "Dom runs over Lucia and the sheriff pulls up in GTA 6",
      "start_time": 0.0, "end_time": 60.0, "score": 38,
      "hook_sentence": "Oh shit!"}],
    aspect_ratio="9:16", out_dir=out_dir)
got = r[0].get("clip_url")
print(f"-> clip_url={got} error={r[0].get('error')}", flush=True)
if got and os.path.exists(got):
    dest = os.path.join(out_dir, "short_04.mp4")
    if got != dest:
        os.replace(got, dest)
    r[0]["clip_url"] = dest
with open(os.path.expanduser("~/workspace/gta6-clips/clips/dec7-sheriff-result.json"), "w") as f:
    json.dump(r, f, indent=2)
print("result written to clips/dec7-sheriff-result.json")
PYEOF
RC=$?
echo "crop exit: $RC"
if [ $RC -eq 0 ]; then
  ffmpeg -y -loglevel error -i "$OUTDIR/short_04.mp4" \
    -vf scale=720:1280:flags=lanczos -c:v libx264 -preset fast -crf 20 \
    -c:a aac -b:a 128k "$BASE/clips/thevicevault-gta6-sheriff-crash.mp4"
  echo "upscaled short_04 -> clips/thevicevault-gta6-sheriff-crash.mp4"
fi
echo "=== Dec 7 sheriff cut finished $(date -u +%FT%TZ) rc=$RC ==="
exit $RC

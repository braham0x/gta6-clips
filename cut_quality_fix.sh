#!/bin/bash
# Quality fix (2026-12-03, Braham: "quality of the vid is too low; need
# better eye catching clips"). Replaces the two weakest queued Nov 20 clips:
#  - Dec 4 wedding (just-married): first ~30s is Jason standing at a door /
#    walking round a house with balloons — no hook in the first seconds.
#  - Dec 6 bar burn (burning-bar-shootout, score 25): dark murky interior,
#    mostly walls and the back of Jason's head.
# Replacements (frame-verified from the VOD before cutting, 3 frames each):
#  - win_04 23830-23890s (#6, score 34): BRIGHT DAYLIGHT Bayside — palm
#    trees, traffic, Dom walks into the street, talks to two guys, then
#    cracks up laughing ("Ha! Ha! Ha!..." at 23887). Most eye-catching
#    first frame of any uncut candidate. -> Dec 4.
#  - win_05 18360-18420s (#3, score 50): night confrontation — dirt bike
#    with two riders, group by an ATV, armed standoff by a truck with
#    DEFUSE/WARN prompts, woman with a gun. Tension + multiple characters.
#    -> Dec 6.
# REJECTED: #5 22915s strip club (sexual content, unsafe for YT/IG);
# #8 15345s static indoor looting; #9 16090s 3-star dirt-bike escape
# (daylight, good, but too close to the Dec 5 dirt-bike escape — kept
# as spare); #10 score 1.
# Kept as-is: Dec 5 dirt bike escape (opens on Lucia riding, bright,
# strong hook), Dec 7 sheriff crash (daylight highway driving).
# Same two-step cut as cut_nov20_heuristic.sh. NO burned-in captions.
# LESSON 2026-12-03: window filenames are SHARED with cut_dec7_sheriff.sh —
# win_04.mp4 was ALREADY the Dec 7 sheriff window (21320s), so the
# "already extracted, skipping" check silently built a DUPLICATE of the
# sheriff clip as the Bayside laugh. Caught by frame-checking the final
# file; rebuilt from a fresh win_06.mp4 (23830s) + 5s head trim. NEVER
# reuse win_01..win_05 names; always use a fresh win_NN and verify the
# window file's VOD time before clipping.
# Re-cut note: the bayside file on disk is the win_06 re-cut (55s), not
# this script's original output.
#
# Usage: bash cut_quality_fix.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
VOD=$BASE/footage/dom-gta6-2026-11-20-720p60.mp4
OUTDIR=$BASE/shorts-gen/output9
LOG=$BASE/quality-fix-run.log

exec >> "$LOG" 2>&1
echo "=== Quality fix cut started $(date -u +%FT%TZ) ==="

mkdir -p "$OUTDIR"

for spec in "win_04 23830" "win_05 18360"; do
  set -- $spec
  if [ ! -s "$OUTDIR/$1.mp4" ]; then
    echo "extracting $1 from VOD $2s ..."
    ffmpeg -y -loglevel error -ss "$2" -i "$VOD" -t 60 \
      -c:v libx264 -preset fast -crf 20 -c:a aac -b:a 128k "$OUTDIR/$1.mp4"
    echo "extracted $1: $(stat -c%s "$OUTDIR/$1.mp4") bytes"
  else
    echo "window $1 already extracted, skipping"
  fi
done

"$BASE/.venv/bin/python" - "$OUTDIR" <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/gta6-clips/shorts-gen"))
from shorts_generator.local.clipper import crop_highlights_local

out_dir = sys.argv[1]
jobs = [
    ("win_04.mp4", "Dom can't stop laughing in GTA 6", 34,
     "Ha! Ha! Ha! Ha! Ha! Ha! Ha! Ha! Ha!", "short_04.mp4"),
    ("win_05.mp4", "Dom walks into an armed standoff in GTA 6", 50,
     "Damn, damn, damn, damn.", "short_05.mp4"),
]
results = []
for win, title, score, hook, out_name in jobs:
    win_path = os.path.join(out_dir, win)
    print(f"clipping: {title} from {win} 0-60s score={score}", flush=True)
    r = crop_highlights_local(win_path,
        [{"title": title, "start_time": 0.0, "end_time": 60.0,
          "score": score, "hook_sentence": hook}],
        aspect_ratio="9:16", out_dir=out_dir)
    got = r[0].get("clip_url")
    if got and os.path.exists(got):
        dest = os.path.join(out_dir, out_name)
        if got != dest:
            os.replace(got, dest)
        r[0]["clip_url"] = dest
    print(f"-> {title}: clip_url={r[0].get('clip_url')} error={r[0].get('error')}", flush=True)
    results.append(r[0])

with open(os.path.expanduser("~/workspace/gta6-clips/clips/quality-fix-result.json"), "w") as f:
    json.dump(results, f, indent=2)
print("quality-fix results written to clips/quality-fix-result.json")
PYEOF
RC=$?
echo "crop exit: $RC"

if [ $RC -eq 0 ]; then
  for pair in "short_04.mp4:thevicevault-gta6-bayside-laugh.mp4" \
              "short_05.mp4:thevicevault-gta6-armed-standoff.mp4"; do
    src="${pair%%:*}"; dst="${pair#*:}"
    ffmpeg -y -loglevel error -i "$OUTDIR/$src" \
      -vf scale=720:1280:flags=lanczos -c:v libx264 -preset fast -crf 20 \
      -c:a aac -b:a 128k "$BASE/clips/$dst"
    echo "upscaled $src -> clips/$dst"
  done
  echo "upscale done"
fi

echo "=== Quality fix cut finished $(date -u +%FT%TZ) rc=$RC ==="
exit $RC

#!/bin/bash
# Heuristic cut of 3 gameplay clips from Dom's Nov 20 VOD (NO Gemini calls).
# VOD: footage/dom-gta6-2026-11-20-720p60.mp4 (24,818s).
# SAFE gameplay regions only (frame survey 2026-12-02): 14300-18900s and
# 21000-24600s. First ~3h57m is IRL/Omegle, kitchen break ~18900-21000s.
#
# TWO-STEP CUT (why: crop_highlights_local's _cut_subclip puts -ss AFTER
# -i, so passing the full VOD with absolute times makes ffmpeg decode
# from 0 to the seek point — clip 1 sat 9+ min on a 0-byte file before
# the 2026-12-03 ~08:20 WAT VM restart killed the run. Fix: fast-seek
# (-ss BEFORE -i) each 60s window out first, then run the generator's
# clipper on the small window files with 0-60s relative times — the
# clipper itself is unchanged, exactly like cut_slice5_heuristic.sh.)
#
# Picks (frame-verified gameplay before cutting, 2026-12-03, 3 frames each):
#  - 4:47:55 (17275-17335s) "JUST MARRIED" wedding house, score 60 —
#    start: Jason at the door "Aww yeah! Right here's why I married you,
#    girl!"; mid: Jason + Lucia outside the house; end: driving off in
#    a white SUV. Story moment, strongest pick.
#  - 6:07:40 (22060-22120s) 5-star dirt bike escape, score 53 —
#    start: Lucia on dirt bike, 5 stars; mid: bike crash under flipped
#    vehicle; end: back on the bike riding off. Chaos/escape.
#  - 4:05:40 (14740-14800s) burning bar shootout, score 25 —
#    start: Jason firing in a burning bar/arcade room; mid: shootout in
#    storage room; end: doorway, "PROPANE TANK" prompt. Fight/chaos.
# REJECTED: 6:21:55 (22915-22975s, score 38) — strip club, photo mode
#    with dancer on stage + sexual dialogue ("Come dance on my dick,
#    bitch!"); not safe for YT Shorts / IG. Do not cut it.
# REJECTED: 5:06:00 (18360-18420s, score 50) — dark night scene, Jason
#    standing around in a yard; weak visuals, passed over.
# REJECTED: 4:15:45 (15345-15405s, score 24) — Jason looting a storage
#    room, static; passed over.
# REJECTED: 6:37:10 (23830-23890s, score 34) — slow street dialogue,
#    Dom laughing; passed over for stronger picks.
# REJECTED: 5:55:20 (21320-21380s, score 38) — highway crash aftermath
#    with sheriff; cop-adjacent, passed over for the dirt bike escape.
#
# NO burned-in captions (Braham 2026-11-24): finals are the raw generator
# cuts upscaled to 720x1280 H.264 + AAC.
#
# Usage: bash cut_nov20_heuristic.sh   (run from anywhere)
set -u
BASE=~/workspace/gta6-clips
VOD=$BASE/footage/dom-gta6-2026-11-20-720p60.mp4
OUTDIR=$BASE/shorts-gen/output9
LOG=$BASE/nov20-heuristic-run.log

exec >> "$LOG" 2>&1
echo "=== Nov 20 heuristic cut started $(date -u +%FT%TZ) ==="

mkdir -p "$OUTDIR"

# Step 1: fast-seek extract each 60s window (-ss BEFORE -i).
for spec in "win_01 17275" "win_02 22060" "win_03 14740"; do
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

# Step 2: generator's clipper on each window (0-60s relative), as in slice 5.
"$BASE/.venv/bin/python" - "$OUTDIR" <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/gta6-clips/shorts-gen"))
from shorts_generator.local.clipper import crop_highlights_local

out_dir = sys.argv[1]
jobs = [
    ("win_01.mp4", "Dom crashes a GTA 6 wedding", 60,
     "What the fuck is that?", "short_01.mp4"),
    ("win_02.mp4", "Dom's 5-star dirt bike escape in GTA 6", 53,
     "FUCK! Like hell, dude!", "short_02.mp4"),
    ("win_03.mp4", "Dom burns the bar down in GTA 6", 25,
     "Burn, burn!", "short_03.mp4"),
]
results = []
for win, title, score, hook, out_name in jobs:
    win_path = os.path.join(out_dir, win)
    print(f"clipping: {title} from {win} 0-60s score={score}", flush=True)
    r = crop_highlights_local(win_path,
        [{"title": title, "start_time": 0.0, "end_time": 60.0,
          "score": score, "hook_sentence": hook}],
        aspect_ratio="9:16", out_dir=out_dir)
    # crop_highlights_local names output short_01.mp4 by index; rename if needed
    got = r[0].get("clip_url")
    # Each single-highlight call writes short_01.mp4; move it aside so the
    # next call does not overwrite it.
    if got and os.path.exists(got):
        dest = os.path.join(out_dir, out_name)
        if got != dest:
            os.replace(got, dest)
        r[0]["clip_url"] = dest
    print(f"-> {title}: clip_url={r[0].get('clip_url')} error={r[0].get('error')}", flush=True)
    results.append(r[0])

with open(os.path.expanduser("~/workspace/gta6-clips/clips/nov20-heuristic-result.json"), "w") as f:
    json.dump(results, f, indent=2)
print("heuristic results written to clips/nov20-heuristic-result.json")
PYEOF
RC=$?
echo "crop exit: $RC"

# Upscale raw cuts (404x720 mpeg4) to 720x1280 H.264 + AAC, NO captions.
if [ $RC -eq 0 ]; then
  for pair in "short_01.mp4:thevicevault-gta6-just-married.mp4" \
              "short_02.mp4:thevicevault-gta6-dirt-bike-escape.mp4" \
              "short_03.mp4:thevicevault-gta6-burning-bar-shootout.mp4"; do
    src="${pair%%:*}"; dst="${pair#*:}"
    ffmpeg -y -loglevel error -i "$OUTDIR/$src" \
      -vf scale=720:1280:flags=lanczos -c:v libx264 -preset fast -crf 20 \
      -c:a aac -b:a 128k "$BASE/clips/$dst"
    echo "upscaled $src -> clips/$dst"
  done
  echo "upscale done"
fi

echo "=== Nov 20 heuristic cut finished $(date -u +%FT%TZ) rc=$RC ==="
exit $RC

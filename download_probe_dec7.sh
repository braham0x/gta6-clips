#!/bin/bash
# Probe windows across Dec 7 VOD gameplay region (18000-39469s) in 1080p60.
# 60s each, --downloader native (ffmpeg over HTTP fails on CloudFront m3u8).
cd ~/workspace/gta6-clips
VOD="https://kick.com/dasgasd3m/videos/01a24e3d-9f18-716e-8c89-c676f483856f"
mkdir -p footage/1080p tmp1080/probe_dec7
for START in 19000 21600 24000 27000 30000 32400 34800 37200 39000; do
  OUT="footage/1080p/probe_dec7_${START}.mp4"
  END=$((START + 60))
  if [ -s "$OUT" ]; then echo "SKIP $START (exists $(stat -c%s $OUT) bytes)"; continue; fi
  echo "=== downloading probe $START-$END ==="
  .venv/bin/yt-dlp --no-playlist --impersonate chrome -f 1080p60 \
    --downloader native --download-sections "*${START}-${END}" \
    --concurrent-fragments 8 --retries 10 --fragment-retries 10 \
    -o "$OUT" "$VOD" 2>&1 | tail -3
  echo "probe $START: $(stat -c%s "$OUT" 2>/dev/null || echo MISSING) bytes"
done
echo "PROBES DONE"

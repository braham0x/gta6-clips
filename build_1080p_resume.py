#!/usr/bin/env python3
"""Resume the 1080p batch for the last 2 clips only (Dec 13 + Dec 14).
The main batch died on a transient CloudFront EOF while downloading the
Dec 13 window; the retry worked. Dec 7-12 are already built.
Same pipeline as build_1080p_batch.py: download -> crop -> subs -> frames.
"""
import json
import os
import subprocess

BASE = os.path.expanduser("~/workspace/gta6-clips")
VOD20_URL = "https://kick.com/dasgasd3m/videos/01a1fa65-9620-775a-8dc0-b3e82aa77f6c"
SRT20 = f"{BASE}/shorts-gen/output/dom-gta6-2026-11-20-720p60.srt"
YTDLP = f"{BASE}/.venv/bin/yt-dlp"

CLIPS = [
    dict(day="Dec 13", slug="thevicevault-gta6-dirt-bike-front-flip-1080p",
         start=22008, dur=52, crop="centre",
         title="Lucia front-flips her dirt bike and eats the fence in GTA 6"),
    dict(day="Dec 14", slug="thevicevault-gta6-bike-to-car-shootout-1080p",
         start=22150, dur=60, crop="centre",
         title="Dom jumps from a bike into a car shootout in GTA 6"),
]


def run(cmd, check=True):
    print("+ " + " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 and check:
        print(r.stdout[-2000:], flush=True)
        print(r.stderr[-2000:], flush=True)
        raise SystemExit(f"FAILED: {' '.join(str(c) for c in cmd)}")
    return r


def main():
    results = []
    for c in CLIPS:
        win = f"{BASE}/footage/1080p/win_{c['slug']}.mp4"
        if not os.path.exists(win) or os.path.getsize(win) == 0:
            run([YTDLP, "--no-playlist", "--impersonate", "chrome",
                 "-f", "1080p60", "--downloader", "native",
                 "--download-sections", f"*{c['start']}-{c['start'] + c['dur']}",
                 "--concurrent-fragments", "8", "--retries", "10",
                 "--fragment-retries", "10",
                 "-o", win, VOD20_URL])
            print(f"downloaded {win}: {os.path.getsize(win)} bytes", flush=True)
        else:
            print(f"reuse existing {win}", flush=True)

        x = 656 if c["crop"] == "centre" else int(c["crop"])
        nosubs = f"{BASE}/tmp1080/{c['slug']}-nosubs.mp4"
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", win,
             "-vf", f"crop=608:1080:{x}:0,scale=720:1280:flags=lanczos",
             "-c:v", "libx264", "-preset", "fast", "-crf", "20",
             "-c:a", "aac", "-b:a", "128k", nosubs])
        dest = f"{BASE}/clips/{c['slug']}.mp4"
        run(["python3", f"{BASE}/burn_movie_subs.py",
             "--clip", nosubs,
             "--start", str(c["start"]), "--end", str(c["start"] + c["dur"]),
             "--srt", SRT20, "--out", dest])
        fdir = f"{BASE}/tmp1080/frames1080/{c['slug']}"
        os.makedirs(fdir, exist_ok=True)
        for t in (2, c["dur"] // 3, 2 * c["dur"] // 3, c["dur"] - 2):
            run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t),
                 "-i", dest, "-frames:v", "1", f"{fdir}/t{t:02d}.jpg"])
        probe = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration", "-show_entries", "stream=width,height,codec_name",
             "-of", "json", dest], capture_output=True, text=True).stdout)
        print(f"BUILT {dest}: {probe}", flush=True)
        results.append({"day": c["day"], "title": c["title"],
                        "vod_start": c["start"], "dur": c["dur"],
                        "crop_x": x, "file": dest, "probe": probe})
    with open(f"{BASE}/clips/1080p-rebuild-result-13-14.json", "w") as f:
        json.dump(results, f, indent=2)
    print("RESUME DONE — frame-verify tmp1080/frames1080/ before queueing", flush=True)


if __name__ == "__main__":
    main()

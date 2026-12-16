#!/usr/bin/env python3
"""Rebuild TheViceVault Dec 7-12 clips + 2 wild clips in 1080p with
movie-style bottom subtitles (Braham 2026-12-06 rules).

RUN ONLY AFTER the 1080p section-download blocker is cleared (see
1080p-rebuild-status.md): the first yt-dlp --download-sections attempt
failed with ffmpeg exit 251 (CloudFront m3u8 IO error) and the retry needs
approval. This script uses --downloader native so yt-dlp itself fetches
the HLS fragments (the path that worked for -F) instead of handing the
m3u8 URL to ffmpeg.

Pipeline per clip (all local, no Gemini):
  1. yt-dlp --download-sections "*start-end" -f 1080p60 --downloader native
     -> footage/1080p/win_<slug>.mp4  (~60s, ~60-90 MB each)
  2. ffmpeg vertical crop 608x1080 -> scale 720x1280 (centre x=656,
     Dec 11 bank balance x=300 left-shift so the phone balance stays readable)
  3. burn_movie_subs.py (ASS, PlayRes 720x1280, small white text, bottom only)
  4. extract 4 verification frames -> tmp1080/frames1080/<slug>/
  5. write clips/1080p-rebuild-result.json

After this runs, FRAME-VERIFY every clip from tmp1080/frames1080/ (see
verify_video_frames_before_posting skill) BEFORE touching queue.json:
only then point queue.json at the -1080p files and update post-packages.md.
Old 720p files stay on disk as backup. Nothing is posted by this script.

Usage:  nohup python3 build_1080p_batch.py > 1080p-batch.log 2>&1 &
        (each 60s 1080p60 encode takes ~4-6 min on this VM; full batch ~1h)
"""
import json
import os
import subprocess
import sys

BASE = os.path.expanduser("~/workspace/gta6-clips")
VOD20_URL = "https://kick.com/dasgasd3m/videos/01a1fa65-9620-775a-8dc0-b3e82aa77f6c"
VOD18_URL = "https://kick.com/dasgasd3m/videos/01a1eca9-32d0-7774-848b-7d4c253c6e0c"
SRT20 = f"{BASE}/shorts-gen/output/dom-gta6-2026-11-20-720p60.srt"
SRT12 = f"{BASE}/subs/dec12_seaplane.srt"
YTDLP = f"{BASE}/.venv/bin/yt-dlp"

# crop_x: 'centre' -> 656 at 1080p; int -> literal x offset.
CLIPS = [
    dict(day="Dec 7", slug="thevicevault-gta6-sheriff-crash-1080p",
         vod=VOD20_URL, start=21320, dur=60, crop="centre", srt=SRT20,
         title="Dom runs over Lucia and the sheriff pulls up in GTA 6"),
    dict(day="Dec 8", slug="thevicevault-gta6-van-shootout-1080p",
         vod=VOD20_URL, start=15040, dur=60, crop="centre", srt=SRT20,
         title="Dom's work van job turns into a shootout in GTA 6"),
    dict(day="Dec 9", slug="thevicevault-gta6-dirt-bike-jump-1080p",
         vod=VOD20_URL, start=16090, dur=60, crop="centre", srt=SRT20,
         title="Dom jumps a dirt bike over the cops in GTA 6"),
    dict(day="Dec 10", slug="thevicevault-gta6-propane-explosion-1080p",
         vod=VOD20_URL, start=17805, dur=54, crop="centre", srt=SRT20,
         title="Dom blows up a propane tank in GTA 6",
         note="54s like the 720p file: 6s tail (WASTED fade/respawn walk) cut"),
    dict(day="Dec 11", slug="thevicevault-gta6-bank-balance-1080p",
         vod=VOD20_URL, start=16390, dur=60, crop=300, srt=SRT20,
         title="Dom checks his bank balance mid-escape in GTA 6",
         note="LEFT-SHIFTED crop x=300: phone spans ~420-855 at 1080p; "
              "centre x=656 would cut the $7,414 off"),
    dict(day="Dec 12", slug="thevicevault-gta6-seaplane-escape-1080p",
         vod=VOD18_URL, start=30305, dur=60, crop="centre", srt=SRT12,
         title="Dom escapes by seaplane at sunset in GTA 6",
         note="SRT is local faster-whisper base transcription (20 segs); "
              "no Nov 18 SRT exists past 2h"),
    dict(day="Dec 13", slug="thevicevault-gta6-dirt-bike-front-flip-1080p",
         vod=VOD20_URL, start=22008, dur=52, crop="centre", srt=SRT20,
         title="Lucia front-flips her dirt bike and eats the fence in GTA 6",
         note="WILD: front flip off sand mound + wheelie + fence crash, 5 stars, "
              "bright daylight. Ends 22060 so it does not overlap the posted "
              "Dec 5 dirt bike escape (22060-22120)"),
    dict(day="Dec 14", slug="thevicevault-gta6-bike-to-car-shootout-1080p",
         vod=VOD20_URL, start=22150, dur=60, crop="centre", srt=SRT20,
         title="Dom jumps from a bike into a car shootout in GTA 6",
         note="WILD: highway bike ride, jump to the convertible, shootout "
              "from the car, 5 stars, bright daylight"),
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
    os.makedirs(f"{BASE}/footage/1080p", exist_ok=True)
    os.makedirs(f"{BASE}/tmp1080/frames1080", exist_ok=True)
    results = []
    for c in CLIPS:
        win = f"{BASE}/footage/1080p/win_{c['slug']}.mp4"
        if not os.path.exists(win) or os.path.getsize(win) == 0:
            run([YTDLP, "--no-playlist", "--impersonate", "chrome",
                 "-f", "1080p60", "--downloader", "native",
                 "--download-sections", f"*{c['start']}-{c['start'] + c['dur']}",
                 "--concurrent-fragments", "8", "--retries", "10",
                 "--fragment-retries", "10",
                 "-o", win, c["vod"]])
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
             "--srt", c["srt"], "--out", dest])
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
                        "crop_x": x, "file": dest, "probe": probe,
                        "note": c.get("note", "")})
    with open(f"{BASE}/clips/1080p-rebuild-result.json", "w") as f:
        json.dump(results, f, indent=2)
    print("ALL BUILT — frame-verify tmp1080/frames1080/ before queueing", flush=True)


if __name__ == "__main__":
    main()

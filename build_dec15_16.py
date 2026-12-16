#!/usr/bin/env python3
"""Build CLIP 33 (Dec 15) + CLIP 34 (Dec 16) in 1080p + movie subs.

Replacements for the two Dec-6 wild candidates, BOTH already REJECTED on
frame check (see 1080p-rebuild-status.md):
  (a) ~16301 cliff double-flip: no flip, Jason tumbles off cliff, bike
      wrecks against a tree; dark brushy, failed stunt.
  (c) ~16750-17108 robbery shootout: static exterior hook, dark murky
      interiors, looting in the dark, ends walking up to a beach NPC.
Also rejected in this run (frames in tmp1080/wild_dec15/):
  15170 boatyard aftermath (dark interior looting 2nd half, same job as
      Dec 8 van shootout), 21175 motel awning (standing around, NPC
      greet), 17625 night death/walk (blurry death screen, dark foot
      walk), 14895 safe-code loot (slow interior, same job as Dec 8),
  23435 bedroom (sexual content, unsafe for YT/IG).

Picks (frame-verified 4/4 each from the local 720p Nov 20 VOD):
  Dec 15: 21840-21900 (60s) diner shootout — street confrontation, Jason
      runs with the bag under fire ("I got him!"), Lucia shoots out the
      diner window ("Defend yourself"), bright daylight.
  Dec 16: 15875-15935 (60s) bike-gang armored-truck chase — crew on dirt
      bikes chases the truck ("What's the play, Billy?"), ends with Jason
      knocked off his bike crawling on the road, bright daylight.

Pipeline identical to build_1080p_batch.py: yt-dlp 1080p60 section
download (--downloader native) -> centre crop 608x1080 -> scale 720x1280
-> burn_movie_subs.py -> 4 fresh verification frames each (written to
tmp1080/frames_fresh_dec15/, NOT tmp1080/frames1080/ which was corrupt).
"""
import json
import os
import subprocess

BASE = os.path.expanduser("~/workspace/gta6-clips")
VOD20_URL = "https://kick.com/dasgasd3m/videos/01a1fa65-9620-775a-8dc0-b3e82aa77f6c"
SRT20 = f"{BASE}/shorts-gen/output/dom-gta6-2026-11-20-720p60.srt"
YTDLP = f"{BASE}/.venv/bin/yt-dlp"

CLIPS = [
    dict(day="Dec 15", slug="thevicevault-gta6-diner-shootout-1080p",
         start=21840, dur=60, crop="centre", srt=SRT20,
         title="Dom and Lucia defend the diner in a GTA 6 shootout"),
    dict(day="Dec 16", slug="thevicevault-gta6-armored-truck-chase-1080p",
         start=15875, dur=60, crop="centre", srt=SRT20,
         title="Dom's bike gang chases an armored truck in GTA 6"),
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
    os.makedirs(f"{BASE}/tmp1080/frames_fresh_dec15", exist_ok=True)
    results = []
    for c in CLIPS:
        win = f"{BASE}/footage/1080p/win_{c['slug']}.mp4"
        if not os.path.exists(win) or os.path.getsize(win) == 0:
            run([YTDLP, "--no-playlist", "--impersonate", "chrome",
                 "-f", "1080p60", "--downloader", "native",
                 "--download-sections", f"*{c['start']}-{c['start'] + c['dur']}",
                 "--concurrent-fragments", "8", "--retries", "10",
                 "--fragment-retries", "10",
                 "-o", win, c["vod"] if "vod" in c else VOD20_URL])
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
        fdir = f"{BASE}/tmp1080/frames_fresh_dec15/{c['slug']}"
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
    with open(f"{BASE}/clips/dec15-16-build-result.json", "w") as f:
        json.dump(results, f, indent=2)
    print("ALL BUILT — frame-verify tmp1080/frames_fresh_dec15/ before queueing", flush=True)


if __name__ == "__main__":
    main()

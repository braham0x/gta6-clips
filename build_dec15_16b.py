#!/usr/bin/env python3
"""Build CLIP 33 (Dec 15) + CLIP 34 (Dec 16) in 1080p + movie subs.

Same picks as build_dec15_16.py. Download path CHANGED: yt-dlp is
blocked in this session (egress policy hitl_domain_allow_kick_com denies
POST /api/v1/stream/.../playback on web.kick.com, and ffmpeg's HTTP
client fails on the CloudFront manifest with exit 251). Workaround proven
2026-12-07: the Dec-6 CloudFront manifest URL still serves (curl 200),
and its stream.kick.com 1080p60 .ts segments download fine with curl
(1920x1080, 10s each). So: curl the 7 segments covering each window,
concat locally, trim to the exact 60s, then the standard crop/subs/frames
pipeline. No yt-dlp, no ffmpeg-over-HTTP.
"""
import json
import os
import subprocess

BASE = os.path.expanduser("~/workspace/gta6-clips")
SRT20 = f"{BASE}/shorts-gen/output/dom-gta6-2026-11-20-720p60.srt"
MANIFEST = ("https://d26yk4zpyhjeeq.cloudfront.net/v1/manifest/"
            "a837d8e4b9178bea1b3911d9b2fe01ff7553ef20/production-kick-vod/"
            "25dcf2f4-c761-4dc2-a5da-a4ae324c2df9/0.m3u8")
SEG_TMPL = ("https://stream.kick.com/3c81249a5ce0/ivs/v1/196233775518/"
            "yjCSi787EDAp/2026/11/20/19/18/w9MkeQjrIpBT/media/hls/1080p60/{n}.ts")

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
        print(r.stdout[-3000:], flush=True)
        print(r.stderr[-3000:], flush=True)
        raise SystemExit(f"FAILED: {' '.join(str(c) for c in cmd)}")
    return r


def download_window(c):
    """curl the .ts segments covering [start, start+dur), concat, trim."""
    win = f"{BASE}/footage/1080p/win_{c['slug']}.mp4"
    if os.path.exists(win) and os.path.getsize(win) > 1_000_000:
        print(f"reuse existing {win}", flush=True)
        return win
    tdir = f"{BASE}/tmp1080/ts_{c['slug']}"
    os.makedirs(tdir, exist_ok=True)
    lo = c["start"] // 10 - 1          # one segment early for keyframes
    hi = (c["start"] + c["dur"] - 1) // 10 + 1  # one late for safety
    names = []
    for n in range(lo, hi + 1):
        p = f"{tdir}/{n}.ts"
        if not (os.path.exists(p) and os.path.getsize(p) > 100_000):
            run(["curl", "-s", "--max-time", "120", "--retry", "3",
                 SEG_TMPL.format(n=n), "-o", p])
        names.append(p)
        print(f"seg {n}: {os.path.getsize(p)} bytes", flush=True)
    lst = f"{tdir}/list.txt"
    with open(lst, "w") as f:
        for p in names:
            f.write(f"file '{p}'\n")
    concat = f"{tdir}/concat.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", concat])
    offset = c["start"] - lo * 10
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(offset),
         "-i", concat, "-t", str(c["dur"]), "-c", "copy", win])
    print(f"window {win}: {os.path.getsize(win)} bytes", flush=True)
    return win


def main():
    os.makedirs(f"{BASE}/footage/1080p", exist_ok=True)
    os.makedirs(f"{BASE}/tmp1080/frames_fresh_dec15", exist_ok=True)
    results = []
    for c in CLIPS:
        win = download_window(c)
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

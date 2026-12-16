#!/usr/bin/env python3
"""Build CLIP 35-37 (Dec 17-19) from Dom's Dec 7 VOD, 1080p + movie subs.

Picks frame-verified from 1080p probes (tmp1080/probe_dec7/):
  Dec 17: 32400-32460 bank heist lobby takeover (hostages at gunpoint,
         "Crowd's secured", crew at elevators, timer 07:12 -> 06:55)
  Dec 18: 32520-32580 heist security room (intimidate guard at gunpoint,
         "KNOCK OUT" prompt, guard slammed vs whiteboard, timer 05:32)
  Dec 19: 27000-27060 zoo body carry (body in pickup bed "REMOVE BODY",
         Jason hauls her over his shoulder, 2 stars, guard confronts)
Rejected on frames: 19000 dark night walk, 21600 slow stair walk,
24000/24100 beach cutscene + warehouse walk, 30000 bedroom cutscene,
33000 SWAT shootout (flashbang white-out ~33038-33042, fails clean-frame
check), 34800 dark bedroom, 37200 car paint menu, 39000 yacht cutscene.

Windows already downloaded as footage/1080p/probe_dec7_<start>.mp4.
Subtitles: local faster-whisper base per window (transcribe_window.py),
no Gemini needed for ranking or subs (quota untouched).
"""
import json
import os
import subprocess

BASE = os.path.expanduser("~/workspace/gta6-clips")
VOD7 = "https://kick.com/dasgasd3m/videos/01a24e3d-9f18-716e-8c89-c676f483856f"

CLIPS = [
    dict(day="Dec 17", slug="thevicevault-gta6-bank-heist-hostages-1080p",
         start=32400, dur=60, crop="centre",
         title="Jason storms the bank and takes the hostages in GTA 6"),
    dict(day="Dec 18", slug="thevicevault-gta6-bank-heist-guard-knockout-1080p",
         start=32520, dur=60, crop="centre",
         title="Jason knocks out the bank security guard in GTA 6"),
    dict(day="Dec 19", slug="thevicevault-gta6-zoo-body-carry-1080p",
         start=27000, dur=60, crop="centre",
         title="Jason hauls a body through the zoo in GTA 6"),
]


def run(cmd, check=True):
    print("+ " + " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 and check:
        print(r.stdout[-3000:], flush=True)
        print(r.stderr[-3000:], flush=True)
        raise SystemExit(f"FAILED: {' '.join(str(c) for c in cmd)}")
    return r


def main():
    os.makedirs(f"{BASE}/subs", exist_ok=True)
    os.makedirs(f"{BASE}/tmp1080/frames_fresh_dec17", exist_ok=True)
    results = []
    for c in CLIPS:
        win = f"{BASE}/footage/1080p/probe_dec7_{c['start']}.mp4"
        assert os.path.exists(win) and os.path.getsize(win) > 1_000_000, win
        srt = f"{BASE}/subs/dec7_{c['slug']}.srt"
        if not os.path.exists(srt):
            run([f"{BASE}/.venv/bin/python", f"{BASE}/transcribe_window.py",
                 "--window", win, "--start", str(c["start"]), "--out", srt])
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
             "--srt", srt, "--out", dest])
        fdir = f"{BASE}/tmp1080/frames_fresh_dec17/{c['slug']}"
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
                        "vod": VOD7, "vod_start": c["start"], "dur": c["dur"],
                        "crop_x": x, "file": dest, "probe": probe})
    with open(f"{BASE}/clips/dec17-19-build-result.json", "w") as f:
        json.dump(results, f, indent=2)
    print("ALL BUILT — frame-verify tmp1080/frames_fresh_dec17/ before queueing",
          flush=True)


if __name__ == "__main__":
    main()

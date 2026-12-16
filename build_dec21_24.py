#!/usr/bin/env python3
"""Dec 21-24 batch. Kick egress blocked (403 proxy, read-only prep) so
1080p windows could not be downloaded; built from local 720p60 VODs,
centre crop 405x720 -> 720x1280, movie bottom subs. Candidates
frame-probed from transcripts, wild only."""
import json, os, subprocess
BASE=os.path.expanduser("~/workspace/gta6-clips")
CLIPS=[
 dict(day="Dec 21",slug="thevicevault-gta6-trailer-park-shootout",src="footage/dom-gta6-2026-11-18-720p60.mp4",vod="Nov 18",start=29828,dur=52),
 dict(day="Dec 22",slug="thevicevault-gta6-bridge-truck-chase",src="footage/dom-gta6-2026-11-18-720p60.mp4",vod="Nov 18",start=40476,dur=60),
 dict(day="Dec 23",slug="thevicevault-gta6-highway-cop-chase-truck",src="footage/dom-gta6-2026-11-20-720p60.mp4",vod="Nov 20",start=21340,dur=55),
 dict(day="Dec 24",slug="thevicevault-gta6-alligator-swamp",src="footage/dom-gta6-2026-11-18-720p60.mp4",vod="Nov 18",start=54624,dur=60),
]
def run(cmd):
    print("+ "+" ".join(cmd),flush=True)
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode: print(r.stdout[-2000:],r.stderr[-2000:]); raise SystemExit("FAILED "+cmd[0])
    return r
os.makedirs(f"{BASE}/subs",exist_ok=True)
results=[]
for c in CLIPS:
    nosubs=f"{BASE}/tmp1080/{c['slug']}-nosubs.mp4"
    run(["ffmpeg","-y","-loglevel","error","-ss",str(c['start']),"-i",f"{BASE}/{c['src']}","-t",str(c['dur']),"-vf","crop=405:720:437:0,scale=720:1280:flags=lanczos,fps=30","-c:v","libx264","-preset","veryfast","-crf","20","-c:a","aac","-b:a","128k",nosubs])
    srt=f"{BASE}/subs/{c['slug']}.srt"
    if not os.path.exists(srt) or os.path.getsize(srt)<100:
        run([f"{BASE}/.venv/bin/python",f"{BASE}/transcribe_window.py","--window",nosubs,"--start",str(c['start']),"--out",srt])
    dest=f"{BASE}/clips/{c['slug']}.mp4"
    run(["python3",f"{BASE}/burn_movie_subs.py","--clip",nosubs,"--start",str(c['start']),"--end",str(c['start']+c['dur']),"--srt",srt,"--out",dest])
    fdir=f"{BASE}/tmp1080/frames_dec21_24/{c['slug']}"; os.makedirs(fdir,exist_ok=True)
    for t in (2,c['dur']//3,2*c['dur']//3,c['dur']-2):
        run(["ffmpeg","-y","-loglevel","error","-ss",str(t),"-i",dest,"-frames:v","1",f"{fdir}/t{t:02d}.jpg"])
    probe=json.loads(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-show_entries","stream=width,height,codec_name","-of","json",dest],capture_output=True,text=True).stdout)
    print("BUILT",dest,probe,flush=True)
    results.append({**c,"file":dest,"probe":probe,"srt":srt})
json.dump(results,open(f"{BASE}/clips/dec21-24-build-result.json","w"),indent=2)
print("ALL BUILT")

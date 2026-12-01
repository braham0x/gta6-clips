# GTA 6 Clips — setup status (2026-11-22, ~14:00 WAT)

## Footage download — DONE
- Source: Dom (dasgasd3m) Kick VOD "PLAYING GTA 6 IN NEW ZEALAND", 18 Nov 2026, 16h26
  https://kick.com/dasgasd3m/videos/01a1eca9-32d0-7774-848b-7d4c253c6e0c
- File: `footage/dom-gta6-2026-11-18-720p60.mp4`
- **Verified 2026-11-22 ~16:55 WAT: 24,181,392,657 bytes (~23.6 GiB), duration
  59,184 s (16h26m), h264 1280x720 @ 60fps + AAC, ~3.27 Mbps. Decodes cleanly
  at 10 s, 30,000 s and 59,100 s.** Download took 2h50m at ~2.36 MB/s.
- Resume command (if ever needed again) is below in the Kick quirk section.

## Pipeline — ready except the LLM key
- Venv: `.venv/` (Python 3.12) with yt-dlp 2026.10.26, curl_cffi 0.17.0,
  faster-whisper 1.2.1, opencv 5.1.0, openai + google-genai (all import OK).
- Tool: `shorts-gen/` = Anil-matcha/AI-Youtube-Shorts-Generator (cloned 2026-11-22).
  `main.py` accepts a local file path: `main.py <file> --mode local`.
- ffmpeg 8.1.2 + ffprobe present system-wide.
- Transcription smoke test: PASSED 2026-11-22 ~15:00 WAT. 60 s slice at 30:00 of
  the partial VOD, faster-whisper `tiny` CPU int8, transcribed in ~20 s.
  (Transcript itself was thin — "No, no, no..." — that slice is mostly game
  audio with little clear speech, and tiny misdetected the language; the
  pipeline works, the audio at that timestamp just isn't speech-rich. Use
  `base`/`small` for real runs.)
- Model download quirk: the HF hub client fails (proxy disconnects on the xet
  endpoint after 5 retries). Workaround that works: direct curl of the model
  files into `models/faster-whisper-tiny/` (model.bin 75,538,270 bytes +
  config.json, tokenizer.json, vocabulary.txt; note: preprocessor_config.json
  does NOT exist in that repo — "Entry not found" — and isn't needed).
  Direct HF downloads run ~280 KB/s from this VM.
- Dependency quirk: faster-whisper 1.2.1 is incompatible with PyAV 19 (av.open
  `metadata_errors` kwarg removed). Pinned `av==14.2.0` in the venv — do not
  upgrade av without re-testing.
- BLOCKER: local-mode highlight ranking needs an LLM key — `OPENAI_API_KEY` or
  `GEMINI_API_KEY`. Neither is set in the environment and Braham has none on
  file. The cloned code supports ONLY OpenAI/Gemini (no Ollama option in this
  version, despite the tools.md note). No Ollama installed, no Docker.
  Without a key, the generator cannot rank highlights; transcription + OpenCV
  vertical crop work locally, and highlights would have to be picked manually
  (or by a simple heuristic on the transcript) until a key exists.
- API mode (MuAPI key) not pursued — also needs a paid key Braham doesn't have.

## Not done / not touched
- Nothing posted, no campaign joined, nothing paid. First 3 clips DONE 2026-11-22 (see section above).
- Later eligible streams (19 Nov 14h02, 20 Nov) not downloaded — only if the
  first VOD works cleanly.
- Disk: 147 GB free at start; 720p VOD ~24 GB leaves ample room.

## Kick quirk + resume command
- Plain yt-dlp fails against Kick (API connection closed / 0 bytes read). It only
  works with `--impersonate chrome`, which needs `curl_cffi` (installed in .venv).
- 1080p60 was tried first (~58.5 GB) and abandoned for time: same ~2-4 MB/s
  would have taken ~4 h. 720p is fine for Shorts per the project notes.
- Re-download / resume command:
  ```
  cd ~/workspace/gta6-clips
  .venv/bin/yt-dlp --no-playlist --impersonate chrome -f 720p60 \
    -o "footage/dom-gta6-2026-11-18-720p60.%(ext)s" \
    --concurrent-fragments 8 --retries 10 --fragment-retries 10 \
    "https://kick.com/dasgasd3m/videos/01a1eca9-32d0-7774-848b-7d4c253c6e0c"
  ```

## First clips DONE 2026-11-22 ~20:09 WAT — 3 finished clips in clips/
- thevicevault-gta6-spongebob-reaction.mp4 (54.9s), thevicevault-gta6-front-page-reaction.mp4 (63.0s), thevicevault-gta6-no-more-parties-bars.mp4 (58.9s). All 720x1280 H.264 + AAC, captions burned in. Post packages in clips/post-packages.md. RUCKUS submission PENDING (join not complete). Nothing posted yet.
- Full highlight list (6 ranked) in clips/slice1-result.json; 3 more already-ranked highlights (Grenade Clutch 261.7-320s, Freestyle Confessions 567.8-625s, He Fucked Up Big Time 31.6-60s) can be cut with the re-clip script without any Gemini calls.
- Full-VOD transcription still running in background (chunks 0-4 done, 1771 segments, ~10-14 min/chunk at ~3x realtime); checkpointed in transcribe_progress.json, resumes from the next unfinished chunk after a VM restart.

## Fixes made 2026-11-22 while cutting the first clips (all in shorts-gen/ + scripts)
- Gemini key is a NEWER format, not "AIza" — config.py require_gemini_key() prefix check dropped (key verified working as ?key=, HTTP 200).
- gemini-2.5-flash returns 404 "no longer available to new users" for this key. Use GEMINI_MODEL=gemini-3.5-flash (verified working via genai client).
- Gemini FREE TIER QUOTA EXHAUSTED 2026-11-22 ~19:29 WAT: 20 generate_content requests/day, 429 RESOURCE_EXHAUSTED, retry after ~12h30m (resets ~08:00 WAT 2026-11-23). Do NOT burn more Gemini calls until then; ranking new footage must wait for the reset (or a different key). Already-ranked highlights need no Gemini to cut.
- SRT timestamp bug: the slice-merge fmt() swapped minutes/seconds (divmod quotient/remainder order) producing invalid stamps like 00:14:100,840. Fixed in make_slice_and_run.sh; correct form is total_m, s2 = divmod(total_s, 60) then h, m2 = divmod(total_m, 60).
- Long streams have music-only stretches (in-game radio lyrics) where Gemini legitimately finds no highlights. highlights.py now SKIPS empty chunks instead of aborting the whole run, and LLM call errors (503/429) are retried with backoff instead of being fatal.
- opencv 5.1.0 in .venv has NO CascadeClassifier (face detection gone in OpenCV 5). local/clipper.py now falls back to a static centre crop when face detection is unavailable instead of failing the clip. (Gameplay + corner facecam makes centre crop the right default anyway.)
- burn_captions.py burns Whisper captions + upscales to 720x1280 H.264. Captions are raw Whisper text — rough on rap/lyric stretches (clip 3), fine on Dom's speech.
- Transcription pause/resume: make_slice_and_run.sh and reclip_saved.sh SIGSTOP/SIGCONT the transcription python (matched by `pgrep -f '^\.venv/bin/python transcribe_chunks\.py --all$'` — plain pgrep matches the launch shell too). Re-clip script: bash reclip_saved.sh (reads clips/slice1-result.json, no Gemini).
- VM restarts kill background jobs: restart transcription with `nohup .venv/bin/python transcribe_chunks.py --all` (resumes from checkpoint) and the slice/reclip job with `setsid nohup bash <script>`. Ignore the exec tool's "No such file or directory" noise after a launch — check ps / the log file instead; the jobs do start.

## NO burned-in captions — Braham 2026-11-24
- On-screen caption text blocks the video. Future cuts SKIP burn_captions.py entirely; final files are the raw generator cuts upscaled to 720x1280 if needed (`ffmpeg -i <raw> -vf scale=720:1280:flags=lanczos -c:v libx264 -preset fast -crf 20 -c:a aac -b:a 128k <out>` — same encode settings burn_captions.py used, minus the subtitles filter).
- 2026-11-24 all 6 clips 7–12 were rebuilt this way from their raw pre-caption cuts (clip 7 trimmed to its first 65.0s to match the posted range) and frame-verified clean; captioned originals backed up in clips/captioned-backup/.
- NOTE: the game's own small dialogue subtitles / HUD text (e.g. weapon-wheel labels, "Rescue Dobbs" objective, interaction prompts) are rendered by the game itself and remain visible in some frames — they are part of the gameplay picture, not added captions, and cannot be removed without cropping the video.

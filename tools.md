# GTA 6 Clips Studio — 22 repos (resolved 2026-11-22)

Source: X thread by @e1genqq, status 2123903235467387381. Poster claims $18K+ with Opus 5.5 and GTA VI Reels/TikToks/Shorts — that figure is the poster's claim, unverified.
Pipeline: VOD → find the reaction → cut → punch in → caption → ship.

## The 22 repos — all verified live on GitHub 2026-11-22

| # | Repo | Role |
|---|------|------|
| 01 | github.com/yt-dlp/yt-dlp | Download source videos |
| 02 | github.com/OpenCut-app/OpenCut | Edit clips on a timeline |
| 03 | github.com/opencv/opencv | Tracking and crop logic |
| 04 | github.com/obsproject/obs-studio | Record gameplay and reactions |
| 05 | github.com/Anil-matcha/AI-Youtube-Shorts-Generator | Find highlights, crop vertical clips (thread truncated this as "AI-Shorts-Generator" — that name 404s; the real repo is AI-Youtube-Shorts-Generator) |
| 06 | github.com/Vanilagy/mediabunny | Convert and export media in-browser |
| 07 | github.com/openai/whisper | Dialogue → transcripts |
| 08 | github.com/ggml-org/whisper.cpp | Transcription on your laptop |
| 09 | github.com/jianfch/stable-ts | Refine word-level timestamps |
| 10 | github.com/pyannote/pyannote-audio | Identify who speaks when |
| 11 | github.com/roboflow/supervision | Tracking and detection overlays |
| 12 | github.com/tryolabs/norfair | Track subjects between frames |
| 13 | github.com/Rikorose/DeepFilterNet | Clean noisy mic audio |
| 14 | github.com/facebookresearch/demucs | Separate vocals and music stems |
| 15 | github.com/tkarabela/pysubs2 | Batch-edit subtitle timing and styles |
| 16 | github.com/libass/libass | Render styled ASS subtitles |
| 17 | github.com/mifi/editly | Assemble clips with code |
| 18 | github.com/KDE/kdenlive | Cut and keyframe the final edit |
| 19 | github.com/mltframework/shotcut | Mix tracks, apply video filters |
| 20 | github.com/xinntao/Real-ESRGAN | Restore and upscale video frames |
| 21 | github.com/hzwer/ECCV2022-RIFE | Interpolate intermediate frames |
| 22 | github.com/PyAV-Org/PyAV | Decode and process video in Python |

## Notes
- GTA 6 is console-only (PS5 / Xbox Series X|S, out 19 Nov 2026). No PC version. Footage comes from console capture (Create/Share button) or stream VODs.
- Rights: Rockstar's video policy covers non-commercial fan use. Clipping someone else's stream needs their permission, and platforms penalise reused content. Do not monetise clips of other streamers' footage without permission.
- The AI Shorts Generator (05) runs in two modes: API mode (MuAPI key) or local mode (yt-dlp + faster-whisper + ffmpeg/opencv, plus an OpenAI/Gemini key for highlight ranking — can be pointed at a local Ollama).
- Free tiers to watch: OpusClip-style tools watermark free exports; this stack is open source so no watermarks, but needs setup.

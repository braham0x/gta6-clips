# GTA 6 Clips — TheViceVault

YouTube / TikTok / Instagram clips studio for GTA 6. One clip a day, cut from
Kick streamer Dom's (dasgasd3m) GTA 6 VODs, posted to TheViceVault
([@TheViceVault-v3o](https://www.youtube.com/@TheViceVault-v3o)).

## What is here

- `SETUP.md` — pipeline status, quirks, and how the VOD was downloaded
- `tools.md` — the 22 repos the pipeline is built from
- `monetization.md` — how the channel earns (YPP + Whop Content Rewards / RUCKUS)
- `queue.json` — the posting queue (clip, title, date, status, links)
- `clips/post-packages.md` — the exact title/description/hashtags per clip
- `burn_captions.py`, `cut_slice*.sh`, `make_slice*.sh`, `slice*_heuristic_pick.py`,
  `transcribe_chunks.py` — the cutting/transcription scripts
- `shorts-gen/` — upstream tool (Anil-matcha/AI-Youtube-Shorts-Generator),
  its own git repo, **not** part of this repo

## What is NOT in this repo

The footage and rendered clips are ~50 GB and live only on the local machine:
`footage/` (Dom's Nov 18 + Nov 20 VODs), `clips/*.mp4`, `models/` (whisper
models), `transcribe_scratch/`. To run the pipeline you need the footage
files back in place — see `SETUP.md`.

## Rules that matter

- **Frame-verify every clip** before posting: the first batch was gym footage,
  not GTA 6, because ranking used audio only. Never describe a clip from its
  transcript alone.
- **No burned-in captions** — GTA 6's own in-game subtitles stay, nothing added.
- Real gameplay starts ~7h50m into the Nov 18 VOD; the first ~6–7h are IRL.
- The Gemini API key lives at `~/.config/gta6-clips/gemini.key` (never in this
  repo); the pipeline reads it from the environment only.

## Status (2026-12-01)

Clips 7–19 posted to YouTube, one a day. Queue runs to Dec 3 (clip 16); the
next batch is cut from the Nov 20 VOD. Instagram is verification-blocked,
X is 403-blocked from this machine, TikTok not yet created. RUCKUS campaign
join still pending a fresh code from the owner.

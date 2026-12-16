"""Chunked, resumable transcription of the Dom GTA 6 Nov 20 VOD with faster-whisper (base, int8, CPU).

Nov 20 VOD ("thanksgiving. GTA 6 STREAM!", 6h53m). Frame survey 2026-12-02: first ~3h57m is IRL/Omegle/Monkey app, NOT gameplay — gameplay starts ~14200s; IRL kitchen break ~18900-21000s; Xbox idle screen at the very end (~24600s). Highlight ranking must stay inside the gameplay regions, starting at >=14300s.

Splits the VOD into 30-minute audio chunks, transcribes each with the local
base model, and records progress in transcribe_progress.json so a VM restart
loses at most one chunk. When all chunks are done, merges the segments into
the SRT cache file the AI-Youtube-Shorts-Generator reuses:

    shorts-gen/output/dom-gta6-2026-11-20-720p60.srt

Usage:
    .venv/bin/python transcribe_chunks.py --chunk 0        # benchmark one chunk
    .venv/bin/python transcribe_chunks.py --all            # all remaining chunks
    .venv/bin/python transcribe_chunks.py --merge          # merge finished chunks only
"""
import argparse
import json
import os
import subprocess
import sys
import time

BASE = os.path.expanduser("~/workspace/gta6-clips")
VOD = os.path.join(BASE, "footage/dom-gta6-2026-11-20-720p60.mp4")
MODEL_DIR = os.path.join(BASE, "models/faster-whisper-base")
SCRATCH = os.path.join(BASE, "transcribe_scratch_nov20")
PROGRESS = os.path.join(BASE, "transcribe_progress_nov20.json")
MERGED_SRT = os.path.join(
    BASE, "shorts-gen/output/dom-gta6-2026-11-20-720p60.srt"
)
CHUNK_SECONDS = 1800
DURATION = 24818  # seconds, verified by ffprobe 2026-12-02 (24817.87)


def n_chunks() -> int:
    return (DURATION + CHUNK_SECONDS - 1) // CHUNK_SECONDS


def load_progress() -> dict:
    if os.path.exists(PROGRESS):
        with open(PROGRESS) as f:
            return json.load(f)
    return {"vod": VOD, "duration": DURATION, "chunk_seconds": CHUNK_SECONDS, "chunks": {}}


def save_progress(prog: dict) -> None:
    tmp = PROGRESS + ".tmp"
    with open(tmp, "w") as f:
        json.dump(prog, f, indent=2)
    os.replace(tmp, PROGRESS)


def fmt_ts(seconds: float) -> str:
    total_ms = max(0, int(round(seconds * 1000)))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def extract_audio(chunk_idx: int) -> str:
    start = chunk_idx * CHUNK_SECONDS
    length = min(CHUNK_SECONDS, DURATION - start)
    out = os.path.join(SCRATCH, f"chunk_{chunk_idx:02d}.m4a")
    if os.path.exists(out):
        return out
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", VOD,
        "-ss", str(start), "-t", str(length),
        "-vn", "-c:a", "copy",
        "-avoid_negative_ts", "make_zero",
        out,
    ]
    subprocess.run(cmd, check=True)
    return out


def transcribe_chunk(chunk_idx: int, model) -> list:
    audio = extract_audio(chunk_idx)
    start_offset = chunk_idx * CHUNK_SECONDS
    segments_iter, _info = model.transcribe(
        audio,
        language="en",
        beam_size=5,
        condition_on_previous_text=False,
        vad_filter=False,
    )
    segments = []
    for s in segments_iter:
        text = (s.text or "").strip()
        if not text:
            continue
        segments.append({
            "start": round(float(s.start) + start_offset, 3),
            "end": round(float(s.end) + start_offset, 3),
            "text": text,
        })
    return segments


def write_chunk_json(chunk_idx: int, segments: list) -> str:
    path = os.path.join(SCRATCH, f"chunk_{chunk_idx:02d}.json")
    with open(path, "w") as f:
        json.dump(segments, f)
    return path


def load_chunk_json(chunk_idx: int):
    path = os.path.join(SCRATCH, f"chunk_{chunk_idx:02d}.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def merge_all() -> str:
    prog = load_progress()
    all_segments = []
    for i in range(n_chunks()):
        segs = load_chunk_json(i)
        if segs is None:
            print(f"merge: chunk {i} missing, aborting merge", flush=True)
            return ""
        all_segments.extend(segs)
    all_segments.sort(key=lambda s: s["start"])
    os.makedirs(os.path.dirname(MERGED_SRT), exist_ok=True)
    lines = []
    for idx, seg in enumerate(all_segments, start=1):
        lines.append(str(idx))
        lines.append(f"{fmt_ts(seg['start'])} --> {fmt_ts(seg['end'])}")
        lines.append(seg["text"])
        lines.append("")
    with open(MERGED_SRT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    # Ensure the cache is newer than the VOD so the generator reuses it.
    os.utime(MERGED_SRT, None)
    print(f"MERGE_DONE: {len(all_segments)} segments -> {MERGED_SRT}", flush=True)
    return MERGED_SRT


def get_model():
    from faster_whisper import WhisperModel
    if not os.path.isdir(MODEL_DIR) or not os.path.exists(os.path.join(MODEL_DIR, "model.bin")):
        raise RuntimeError(f"base model not ready in {MODEL_DIR}")
    print(f"loading whisper model from {MODEL_DIR} (int8, cpu)", flush=True)
    return WhisperModel(MODEL_DIR, device="cpu", compute_type="int8")


def run_chunk(chunk_idx: int, model, prog: dict) -> None:
    t0 = time.time()
    print(f"chunk {chunk_idx}/{n_chunks() - 1}: start", flush=True)
    segments = transcribe_chunk(chunk_idx, model)
    write_chunk_json(chunk_idx, segments)
    prog["chunks"][str(chunk_idx)] = {
        "done": True,
        "segments": len(segments),
        "seconds": round(time.time() - t0, 1),
    }
    save_progress(prog)
    print(
        f"chunk {chunk_idx}: done, {len(segments)} segments in {time.time() - t0:.0f}s",
        flush=True,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk", type=int, default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()

    os.makedirs(SCRATCH, exist_ok=True)
    prog = load_progress()

    if args.merge:
        return 0 if merge_all() else 1

    model = get_model()

    if args.chunk is not None:
        if str(args.chunk) in prog["chunks"]:
            print(f"chunk {args.chunk} already done, skipping", flush=True)
            return 0
        run_chunk(args.chunk, model, prog)
        return 0

    if args.all:
        for i in range(n_chunks()):
            if str(i) in prog["chunks"]:
                continue
            run_chunk(i, model, prog)
        merge_all()
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())

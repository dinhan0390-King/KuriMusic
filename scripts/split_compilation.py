#!/usr/bin/env python3
"""Download Thomas & Friends 30-min compilation (MxzkrntALY8), split into 13 unique
new HD (1280x720) songs, transcribe word-level lyrics with faster-whisper (small.en),
update public/songs/catalog.json (19 songs total), and clean up temporary files.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_SONGS = ROOT / "public" / "songs"
SCRIPTS_DIR = ROOT / "scripts"
YT_URL = "https://www.youtube.com/watch?v=MxzkrntALY8"
RAW_VIDEO = SCRIPTS_DIR / "raw_MxzkrntALY8.mp4"

PALETTE = ["#38bdf8", "#facc15", "#fb923c", "#4ade80", "#f472b6", "#a78bfa"]

# 13 unique new chapters (skipping What Brave Engines Do, A Partner on the Rails, I'm Gonna Chug)
SEGMENTS: list[dict[str, Any]] = [
    {"id": "the-mail-delivery-song", "title": "The Mail Delivery Song", "start": 0.0, "end": 112.0, "color": PALETTE[0]},
    {"id": "on-my-own", "title": "On My Own", "start": 112.0, "end": 227.0, "color": PALETTE[1]},
    {"id": "secret-agents", "title": "Secret Agents", "start": 337.0, "end": 453.0, "color": PALETTE[5]},
    {"id": "feet-tailbone-ribs-and-claws", "title": "Feet, Tailbone, Ribs, and Claws", "start": 573.0, "end": 664.0, "color": PALETTE[3]},
    {"id": "music-is-everywhere", "title": "Music is Everywhere", "start": 807.0, "end": 907.0, "color": PALETTE[4]},
    {"id": "whats-awesome-about-this-place", "title": "What's Awesome About This Place", "start": 907.0, "end": 1020.0, "color": PALETTE[2]},
    {"id": "between-you-and-me", "title": "Between You and Me", "start": 1020.0, "end": 1131.0, "color": PALETTE[0]},
    {"id": "the-number-one-engine", "title": "The #1 Engine", "start": 1131.0, "end": 1242.0, "color": PALETTE[1]},
    {"id": "everyone-is-afraid-a-little", "title": "Everyone is Afraid a Little", "start": 1242.0, "end": 1357.0, "color": PALETTE[3]},
    {"id": "if-i-was-a-super-train", "title": "If I Was A Super Train", "start": 1357.0, "end": 1479.0, "color": PALETTE[5]},
    # Description had timestamp quirk around 24:39 — auto-detect from Whisper transcript!
    {"id": "knights-or-steam", "title": "Knights of the Turntable", "start": 1479.0, "end": 1597.0, "color": PALETTE[2], "auto_detect": True},
    {"id": "i-am-sure-feeling-lucky", "title": "I Am Sure Feeling Lucky", "start": 1597.0, "end": 1742.0, "color": PALETTE[3]},
    {"id": "chasing-rainbows", "title": "Chasing Rainbows", "start": 1742.0, "end": 1860.0, "color": PALETTE[4]},
]

EXISTING_ORDER = [
    "what-brave-engines-do",
    "good-as-new",
    "welcome-to-sodor",
    "you-cant-stop-me",
    "partner-on-the-rails",
    "im-gonna-chug",
]

HALLUCINATION_PHRASES = (
    "thank you for watching",
    "thanks for watching",
    "please subscribe",
    "subscribe to",
    "like and subscribe",
    "subtitles by",
    "transcribed by",
    "www.",
    "http",
)


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}")


def probe_video(path: Path) -> tuple[int, int, float]:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    info = json.loads(out)
    st = info["streams"][0]
    dur = float(info["format"]["duration"])
    return int(st["width"]), int(st["height"]), dur


def clean_words(raw_words: list[tuple[str, float, float]], duration: float) -> list[tuple[str, float, float]]:
    # Filter obvious bracketed tags & Whisper junk
    cleaned: list[tuple[str, float, float]] = []
    for txt, s, e in raw_words:
        t = txt.strip()
        if not t:
            continue
        low = t.lower()
        if (t.startswith("[") and t.endswith("]")) or (t.startswith("(") and t.endswith(")")) or "♪" in t:
            continue
        if not re.search(r"[a-zA-Z0-9]", t):
            continue
        if s >= duration - 0.1:
            continue
        s = max(0.05, float(s))
        e = min(duration - 0.05, max(s + 0.12, float(e)))
        if cleaned and s < cleaned[-1][1] + 0.06:
            s = cleaned[-1][1] + 0.06
            if e <= s + 0.06:
                e = min(duration, s + 0.12)
        if e <= s:
            continue
        cleaned.append((t, s, e))

    # Drop any trailing/isolated hallucination sentences
    if cleaned:
        joined = " ".join(w[0].lower() for w in cleaned)
        for phrase in HALLUCINATION_PHRASES:
            idx = joined.find(phrase)
            if idx != -1:
                # Re-filter segments containing the phrase
                phrase_tokens = phrase.split()
                n_pt = len(phrase_tokens)
                i = 0
                out: list[tuple[str, float, float]] = []
                while i < len(cleaned):
                    window = [re.sub(r"[^a-z0-9]", "", cleaned[j][0].lower()) for j in range(i, min(len(cleaned), i + n_pt))]
                    if window == [re.sub(r"[^a-z0-9]", "", p) for p in phrase_tokens]:
                        i += n_pt
                        continue
                    out.append(cleaned[i])
                    i += 1
                cleaned = out
                joined = " ".join(w[0].lower() for w in cleaned)

    # Collapse weird repeated single-word hallucination loops (>5 identical consecutive tokens)
    deduped: list[tuple[str, float, float]] = []
    run_count = 0
    prev_key = ""
    for item in cleaned:
        k = re.sub(r"[^a-z0-9']", "", item[0].lower())
        if k == prev_key and k:
            run_count += 1
            if run_count >= 5:
                continue
        else:
            prev_key = k
            run_count = 0
        deduped.append(item)

    return deduped


def group_words_into_lines(
    words: list[tuple[str, float, float]],
    duration: float,
    color: str,
) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    buf: list[tuple[str, float, float]] = []

    def flush() -> None:
        if not buf:
            return
        w_objs = []
        for idx, (txt, s, e) in enumerate(buf):
            if idx + 1 < len(buf) and e > buf[idx + 1][1]:
                e = max(s + 0.10, buf[idx + 1][1])
            w_objs.append({
                "text": txt,
                "start": round(s, 3),
                "end": round(min(duration, max(s + 0.12, e)), 3),
            })
        lines.append({
            "id": f"line-{len(lines) + 1}",
            "speaker": "Thomas & Friends",
            "speakerColor": color,
            "start": w_objs[0]["start"],
            "end": w_objs[-1]["end"],
            "words": w_objs,
        })
        buf.clear()

    for i, item in enumerate(words):
        txt, s, e = item
        if buf:
            prev_end = buf[-1][2]
            gap = s - prev_end
            prev_txt = buf[-1][0]
            ended_sentence = prev_txt.endswith((".", "!", "?"))
            ended_comma = prev_txt.endswith((",", ";", ":")) and len(buf) >= 3
            if gap >= 0.45 or ended_sentence or ended_comma or len(buf) >= 7:
                flush()
        buf.append((txt, s, e))
        # Avoid leaving a tiny trailing 1-word orphan when sentence ends shortly
        if i == len(words) - 1:
            flush()

    flush()
    return lines


def main() -> None:
    from faster_whisper import WhisperModel

    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_SONGS.mkdir(parents=True, exist_ok=True)

    # 1. Download source 1080p compilation once
    if not RAW_VIDEO.exists() or RAW_VIDEO.stat().st_size < 50_000_000:
        print(f"Downloading compilation {YT_URL} ...")
        run([
            sys.executable, "-m", "yt_dlp",
            "-S", "res:1080,vcodec:h264,acodec:m4a",
            "--no-playlist",
            "--merge-output-format", "mp4",
            "-o", str(SCRIPTS_DIR / "raw_MxzkrntALY8.%(ext)s"),
            YT_URL,
        ])
    else:
        print(f"Using cached {RAW_VIDEO} ({RAW_VIDEO.stat().st_size / (1024 * 1024):.1f} MB)")

    sw, sh, sdur = probe_video(RAW_VIDEO)
    print(f"Source compilation: {sw}x{sh}, {sdur:.1f}s ({sdur / 60:.1f} min)")

    print("Loading faster-whisper model (small.en, cpu, int8)...")
    model = WhisperModel("small.en", device="cpu", compute_type="int8")

    new_ids: list[str] = []
    summary_rows: list[str] = []

    for seg in SEGMENTS:
        sid = seg["id"]
        title = seg["title"]
        start_s = float(seg["start"])
        end_s = min(sdur, float(seg["end"]))
        color = seg["color"]
        auto_detect = bool(seg.get("auto_detect", False))

        tmp_dir = PUBLIC_SONGS / sid
        tmp_dir.mkdir(parents=True, exist_ok=True)
        video_out = tmp_dir / "video.mp4"
        poster_out = tmp_dir / "poster.jpg"
        raw_wav = SCRIPTS_DIR / f"raw_{sid}.wav"

        print(f"\n[{sid}] Cutting {start_s:.1f}s -> {end_s:.1f}s ({end_s - start_s:.1f}s) ...")
        if not video_out.exists() or video_out.stat().st_size < 1_000_000:
            run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-ss", f"{start_s:.2f}",
                "-to", f"{end_s:.2f}",
                "-i", str(RAW_VIDEO),
                "-vf", "scale=-2:720",
                "-c:v", "libx264", "-preset", "medium", "-crf", "25",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart",
                str(video_out),
            ])

        w, h, dur = probe_video(video_out)
        if h < 720:
            raise RuntimeError(f"[{sid}] Height {h} < 720p!")
        size_mb = video_out.stat().st_size / (1024 * 1024)

        if not poster_out.exists():
            ss = min(15.0, max(3.0, dur * 0.15))
            run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-ss", f"{ss:.1f}",
                "-i", str(video_out),
                "-frames:v", "1", "-q:v", "3",
                str(poster_out),
            ])

        print(f"[{sid}] Transcribing with faster-whisper (small.en)...")
        run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(video_out),
            "-vn", "-ac", "1", "-ar", "16000", "-f", "wav",
            str(raw_wav),
        ])
        with wave.open(str(raw_wav), "rb") as wf:
            pcm = wf.readframes(wf.getnframes())
        audio_np = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0

        segs_iter, _ = model.transcribe(
            audio_np,
            word_timestamps=True,
            vad_filter=True,
            condition_on_previous_text=False,
            no_speech_threshold=0.65,
            hallucination_silence_threshold=1.5,
        )
        raw_words: list[tuple[str, float, float]] = []
        for s_obj in segs_iter:
            if not s_obj.words:
                continue
            for wd in s_obj.words:
                txt = (wd.word or "").strip()
                if txt:
                    raw_words.append((txt, float(wd.start), float(wd.end)))

        words = clean_words(raw_words, dur)
        full_text_low = " ".join(x[0].lower() for x in words)

        # Auto-resolve the 24:39 timestamp quirk song
        if auto_detect:
            if any(k in full_text_low for k in ("knight", "turntable", "round table")):
                final_id, final_title = "knights-of-the-turntable", "Knights of the Turntable"
            elif any(k in full_text_low for k in ("steam", "blowing")):
                final_id, final_title = "blowing-off-steam", "Blowing Off Steam"
            else:
                final_id, final_title = "knights-of-the-turntable", "Knights of the Turntable"
            print(f"[{sid}] Auto-detected title from audio: {final_title} ({final_id})")
            final_dir = PUBLIC_SONGS / final_id
            if final_dir != tmp_dir:
                if final_dir.exists():
                    for f in final_dir.iterdir():
                        f.unlink()
                    final_dir.rmdir()
                tmp_dir.rename(final_dir)
            sid = final_id
            title = final_title
            video_out = final_dir / "video.mp4"
            poster_out = final_dir / "poster.jpg"
        else:
            final_dir = tmp_dir

        lines = group_words_into_lines(words, dur, color)

        # Validate strict monotonicity
        prev = 0.0
        for line in lines:
            for item in line["words"]:
                assert item["start"] < item["end"], (sid, item)
                assert item["start"] >= prev - 0.02, (sid, prev, item)
                prev = item["start"]

        payload = {
            "id": sid,
            "title": title,
            "subtitle": "Thomas & Friends: All Engines Go",
            "videoUrl": f"songs/{sid}/video.mp4",
            "posterUrl": f"songs/{sid}/poster.jpg",
            "duration": round(dur, 2),
            "defaultCursor": "steam",
            "lines": lines,
        }
        (final_dir / "lyrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        new_ids.append(sid)
        preview = " / ".join(" ".join(w["text"] for w in l["words"]) for l in lines[:2])
        summary_rows.append(
            f"  {sid:32s} | {w}x{h} | {size_mb:5.1f} MB | {dur:5.1f}s | {len(lines):2d}L/{len(words):3d}W | {preview[:60]}"
        )
        print(f"[{sid}] Done -> {len(lines)} lines, {len(words)} words, {size_mb:.1f} MB | {preview[:70]}")

        raw_wav.unlink(missing_ok=True)

    # Clean up huge compilation video & any stray wavs
    for tmp in SCRIPTS_DIR.glob("raw_MxzkrntALY8.*"):
        tmp.unlink(missing_ok=True)
    for tmp in SCRIPTS_DIR.glob("raw_*.wav"):
        tmp.unlink(missing_ok=True)

    # Build final 19-song catalog.json
    full_order = EXISTING_ORDER + new_ids
    seen = set()
    catalog: list[str] = []
    for cid in full_order:
        if cid in seen:
            continue
        if (PUBLIC_SONGS / cid / "lyrics.json").exists():
            seen.add(cid)
            catalog.append(f"songs/{cid}/lyrics.json")

    (PUBLIC_SONGS / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")

    total_mb = sum(
        (PUBLIC_SONGS / Path(p).parent.name / "video.mp4").stat().st_size / (1024 * 1024)
        for p in catalog
        if (PUBLIC_SONGS / Path(p).parent.name / "video.mp4").exists()
    )
    print("\n=== SPLIT COMPILATION SUMMARY (13 NEW SONGS) ===")
    for row in summary_rows:
        print(row)
    print(f"\nTotal catalog: {len(catalog)} HD songs | Total video payload: {total_mb:.1f} MB")
    print(f"Wrote {PUBLIC_SONGS / 'catalog.json'}")


if __name__ == "__main__":
    main()

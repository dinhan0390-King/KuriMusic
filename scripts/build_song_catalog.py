#!/usr/bin/env python3
"""Download 5 additional HD Thomas & Friends: All Engines Go songs (>= 720p),
encode compact mobile-friendly H.264/AAC MP4s (+faststart), align official lyrics
with faster-whisper word timestamps, and emit public/songs/catalog.json.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_SONGS = ROOT / "public" / "songs"
SCRIPTS_DIR = ROOT / "scripts"

SPEAKER_COLORS = {
    "Thomas": "#38bdf8",
    "Yong Bao": "#f87171",
    "Ashima": "#f472b6",
    "Sandy": "#facc15",
    "Bruno": "#fb7185",
    "Diesel": "#94a3b8",
    "Carly & Sandy": "#fb923c",
    "Thomas & Percy": "#4ade80",
    "Thomas & Yong Bao": "#60a5fa",
    "Thomas & Diesel": "#a78bfa",
    "Bruno & Diesel": "#f59e0b",
    "Tất cả": "#f472b6",
}

SONGS: list[dict[str, Any]] = [
    {
        "id": "what-brave-engines-do",
        "yt_id": "e7vj8rfMyfs",
        "title": "What Brave Engines Do",
        "subtitle": "Thomas & Yong Bao • All Engines Go",
        "poster_sec": 12,
        "lines": [
            ("Thomas", "Racing backwards down the track"),
            ("Thomas", "Loop-de-loops, no looking back"),
            ("Thomas", "Show no fear, and push on through"),
            ("Thomas", "That is what brave engines do!"),
            ("Yong Bao", "Being brave isn't being fast"),
            ("Yong Bao", "Or the big jumps that you made"),
            ("Yong Bao", "It's all about the good you do"),
            ("Yong Bao", "And how much heart you gave"),
            ("Yong Bao", "And fearless doesn't mean a thing"),
            ("Yong Bao", "You gotta be scared, to be brave!"),
            ("Thomas & Yong Bao", "Helping others and acting true"),
            ("Thomas & Yong Bao", "That is what brave engines do!"),
            ("Thomas & Yong Bao", "Being scared, but pushing through"),
            ("Thomas & Yong Bao", "Helping others and acting true"),
            ("Thomas & Yong Bao", "That is what brave engines do!"),
            ("Thomas & Yong Bao", "Being scared, but pushing through"),
            ("Thomas & Yong Bao", "That is what brave engines do!"),
        ],
    },
    {
        "id": "welcome-to-sodor",
        "yt_id": "TWMcQSHeeuM",
        "title": "Welcome to Sodor",
        "subtitle": "Thomas, Ashima & Friends • All Engines Go",
        "poster_sec": 14,
        "lines": [
            ("Tất cả", "We're so glad to see ya!"),
            ("Thomas", "Come on, come on"),
            ("Thomas", "You're the one we're waiting on"),
            ("Thomas", "Now you're here, our woes are gone"),
            ("Thomas", "We're so glad to see ya!"),
            ("Tất cả", "Hello sweet friend"),
            ("Tất cả", "We hope that it is clear"),
            ("Tất cả", "To make you extra welcome"),
            ("Tất cả", "is the reason that we're here!"),
            ("Tất cả", "Sodor is extra better"),
            ("Tất cả", "every time that you draw near"),
            ("Tất cả", "So no matter where you roam"),
            ("Tất cả", "you are always welcome here!"),
            ("Thomas", "Ashima, you see, see"),
            ("Thomas", "You mean the whole world to me"),
            ("Thomas", "And by me, I mean we"),
            ("Thomas", "We're so glad to see ya!"),
            ("Ashima", "Come on, let's dance"),
            ("Ashima", "Join our happy circumstance"),
            ("Ashima", "We won't need a second chance"),
            ("Ashima", "To say we're glad to see ya!"),
            ("Tất cả", "Ashima, you see, see"),
            ("Tất cả", "You mean the whole world to me"),
            ("Tất cả", "And by me, I mean we"),
            ("Tất cả", "We're so glad to see ya!"),
            ("Ashima", "Come on, let's dance"),
            ("Ashima", "Join our happy circumstance"),
            ("Ashima", "We won't need a second chance"),
            ("Ashima", "To say we're glad to see ya!"),
            ("Tất cả", "Hello sweet friend"),
            ("Tất cả", "We hope that it is clear"),
            ("Tất cả", "To make you extra welcome"),
            ("Tất cả", "is the reason that we're here!"),
            ("Tất cả", "Sodor is extra better"),
            ("Tất cả", "every time that you draw near"),
            ("Tất cả", "So no matter where you roam"),
            ("Tất cả", "you are always welcome here!"),
        ],
    },
    {
        "id": "you-cant-stop-me",
        "yt_id": "I7n0_THb6Uc",
        "title": "You Can't Stop Me",
        "subtitle": "Bruno & Diesel • All Engines Go",
        "poster_sec": 10,
        "lines": [
            ("Bruno", "You can pull me fast"),
            ("Bruno", "I don't mind the speed"),
            ("Bruno", "But if you want to slow your roll"),
            ("Bruno", "I got what you need!"),
            ("Bruno", "Here we go, fast and slow"),
            ("Bruno & Diesel", "It's all a give and take!"),
            ("Bruno", "If the speed you pick is too quick"),
            ("Bruno", "I just say, Give me a brake!"),
            ("Bruno & Diesel", "Give me a brake!"),
            ("Bruno", "Rolling down the rails"),
            ("Bruno", "You're always taking up speed"),
            ("Diesel", "I got your back to keep on track"),
            ("Bruno", "That's why I take the lead!"),
            ("Bruno & Diesel", "Give me a brake!"),
            ("Diesel", "Getting there on time"),
            ("Diesel", "Isn't just about luck"),
            ("Bruno", "Don't let your speed become a stampede"),
            ("Bruno", "You just might save a duck!"),
            ("Bruno & Diesel", "Give me a brake!"),
            ("Bruno", "Here we go, fast and slow"),
            ("Bruno & Diesel", "It's all a give and take!"),
            ("Bruno", "If the speed you pick is too quick"),
            ("Bruno", "I just say, Give me a brake!"),
            ("Bruno & Diesel", "Give me a brake!"),
            ("Bruno", "Rolling down the rails"),
            ("Bruno", "You're always taking up speed"),
            ("Diesel", "I got your back to keep on track"),
            ("Bruno", "That's why I take the lead!"),
            ("Bruno & Diesel", "Give me a brake!"),
            ("Diesel", "Fast isn't faster"),
            ("Diesel", "If you roll into a lake!"),
            ("Bruno & Diesel", "Save the day in a different way"),
            ("Bruno & Diesel", "You can just say, Give me a brake!"),
            ("Bruno & Diesel", "Give me a brake!"),
            ("Bruno & Diesel", "Give me a brake!"),
        ],
    },
    {
        "id": "partner-on-the-rails",
        "yt_id": "AIgjgL88qHE",
        "title": "A Partner on the Rails",
        "subtitle": "Thomas & Diesel • All Engines Go",
        "poster_sec": 12,
        "lines": [
            ("Thomas & Diesel", "Good friends come from anywhere"),
            ("Thomas & Diesel", "And anyone can be"),
            ("Thomas & Diesel", "A partner on the rails with me!"),
            ("Thomas", "Who would have thought"),
            ("Thomas", "You and I could make"),
            ("Thomas", "such a special team?"),
            ("Thomas", "It wasn't what I had in mind"),
            ("Thomas", "But now, I think I see"),
            ("Thomas & Diesel", "Good friends come from anywhere"),
            ("Thomas & Diesel", "And anyone can be"),
            ("Thomas & Diesel", "A partner on the rails with me!"),
            ("Thomas", "When times are tough"),
            ("Thomas", "and your best friend"),
            ("Thomas", "Isn't there to have your back"),
            ("Diesel", "Just let a new friend in"),
            ("Diesel", "and give it a spin"),
            ("Diesel", "Help you get back on track!"),
            ("Thomas & Diesel", "Good friends come from anywhere"),
            ("Thomas & Diesel", "And anyone can be"),
            ("Thomas & Diesel", "A partner on the rails with me!"),
            ("Diesel", "Just let a new friend in"),
            ("Diesel", "and give it a spin"),
            ("Thomas", "Who would have thought"),
            ("Thomas", "You and I could make"),
            ("Thomas", "such a special team?"),
            ("Thomas", "It wasn't what I had in mind"),
            ("Thomas", "But now, I think I see"),
            ("Thomas & Diesel", "Good friends come from anywhere"),
            ("Thomas & Diesel", "And anyone can be"),
            ("Thomas", "A partner on the rails"),
            ("Thomas & Diesel", "Through smooth or bumpy trails"),
            ("Thomas & Diesel", "A partner on the rails with me!"),
        ],
    },
    {
        "id": "im-gonna-chug",
        "yt_id": "hSNOU4pPYRI",
        "title": "I'm Gonna Chug",
        "subtitle": "Thomas & Diesel • All Engines Go",
        "poster_sec": 10,
        "lines": [
            ("Thomas", "I'm gonna chug, I'm gonna choo"),
            ("Thomas", "I've got a delivery to do"),
            ("Thomas", "Up hills, down hills, around each bend"),
            ("Thomas", "Taking this cargo to the end!"),
            ("Diesel", "I'm gonna chug, I'm gonna choo"),
            ("Diesel", "There's got to be a way for me"),
            ("Diesel", "to get in front of you!"),
            ("Thomas", "I'm gonna chug, I'm gonna choo"),
            ("Thomas", "I'm almost up to you"),
            ("Thomas", "Up hills, down hills, around each bend"),
            ("Thomas", "Taking this cargo to the end!"),
            ("Thomas", "I'm gonna chug, I'm gonna choo"),
            ("Thomas", "I've got a delivery to do"),
            ("Thomas", "Up hills, down hills, around each bend"),
            ("Thomas", "Taking this cargo to the end!"),
            ("Diesel", "I'm gonna chug, I'm gonna choo"),
            ("Diesel", "There's got to be a way for me"),
            ("Diesel", "to get in front of you!"),
            ("Thomas", "I'm gonna chug, I'm gonna choo"),
            ("Thomas", "I'm gonna catch up to you!"),
            ("Thomas", "I'm gonna chug, I'm gonna choo"),
            ("Thomas", "I've got a promise coming through!"),
            ("Tất cả", "We're gonna chug, we're gonna choo"),
            ("Tất cả", "We're gonna help push you!"),
        ],
    },
]

CATALOG_ORDER = [
    "what-brave-engines-do",
    "good-as-new",
    "welcome-to-sodor",
    "you-cant-stop-me",
    "partner-on-the-rails",
    "im-gonna-chug",
]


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
    stream = info["streams"][0]
    dur = float(info["format"]["duration"])
    return int(stream["width"]), int(stream["height"]), dur


def norm_token(word: str) -> str:
    return re.sub(r"[^a-z0-9']", "", word.lower().replace("—", " ").replace("-", ""))


def align_lines_to_whisper(
    lyric_lines: list[tuple[str, str]],
    whisper_words: list[tuple[str, float, float]],
    duration: float,
) -> tuple[list[dict[str, Any]], float]:
    flat: list[dict[str, Any]] = []
    for li, (speaker, text) in enumerate(lyric_lines):
        for w in text.split():
            flat.append({
                "line_idx": li,
                "speaker": speaker,
                "text": w,
                "norm": norm_token(w),
            })

    l_keys = [w["norm"].replace("brake", "break") for w in flat]
    w_keys = [norm_token(t[0]).replace("brake", "break").replace("ashma", "ashima").replace("ya", "you") for t in whisper_words]

    anchors: dict[int, tuple[float, float]] = {}
    matched = 0
    if w_keys:
        sm = difflib.SequenceMatcher(None, l_keys, w_keys, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                for off in range(i2 - i1):
                    anchors[i1 + off] = (whisper_words[j1 + off][1], whisper_words[j1 + off][2])
                    matched += 1
            elif tag == "replace":
                llen = i2 - i1
                clen = j2 - j1
                if llen == clen and llen <= 4:
                    for off in range(llen):
                        li = i1 + off
                        cj = j1 + off
                        sim = difflib.SequenceMatcher(None, l_keys[li], w_keys[cj]).ratio()
                        if sim >= 0.45:
                            anchors[li] = (whisper_words[cj][1], whisper_words[cj][2])
                            matched += 1

    n_total = len(flat)
    starts = [0.0] * n_total
    anchor_idx = sorted(anchors.keys())
    if not anchor_idx:
        # Even fallback spread across song if whisper returned nothing
        step = max(0.35, (duration - 10.0) / max(1, n_total))
        starts = [min(duration - 0.5, 4.0 + i * step) for i in range(n_total)]
    else:
        for i in range(n_total):
            if i in anchors:
                starts[i] = anchors[i][0]
                continue
            left = [a for a in anchor_idx if a < i]
            right = [a for a in anchor_idx if a > i]
            if left and right:
                li, ri = left[-1], right[0]
                gap = anchors[ri][0] - anchors[li][0]
                if gap > 5.0 and (ri - li) <= 3:
                    # Keep unmatched word near its own line instead of dragging across an instrumental break
                    if flat[i]["line_idx"] == flat[li]["line_idx"]:
                        starts[i] = anchors[li][0] + 0.36 * (i - li)
                    else:
                        starts[i] = anchors[ri][0] - 0.36 * (ri - i)
                else:
                    frac = (i - li) / (ri - li)
                    starts[i] = anchors[li][0] + frac * gap
            elif left:
                li = left[-1]
                starts[i] = min(duration - 0.4, anchors[li][0] + 0.38 * (i - li))
            else:
                ri = right[0]
                starts[i] = max(0.3, anchors[ri][0] - 0.38 * (ri - i))

    # Enforce strict monotonicity
    min_step = 0.14
    for i in range(1, n_total):
        if starts[i] < starts[i - 1] + min_step:
            starts[i] = starts[i - 1] + min_step

    max_start = max(1.0, duration - 0.3)
    if starts[-1] > max_start:
        shift = starts[-1] - max_start
        starts = [max(0.2, s - shift) for s in starts]

    ends = [0.0] * n_total
    for i in range(n_total):
        last_in_line = (i == n_total - 1) or (flat[i + 1]["line_idx"] != flat[i]["line_idx"])
        next_s = starts[i + 1] if i + 1 < n_total else min(duration, starts[i] + 1.0)
        raw_gap = next_s - starts[i]
        cap = 1.25 if last_in_line else 0.85
        ends[i] = min(duration, starts[i] + min(max(0.14, raw_gap * 0.94), cap))
        if i + 1 < n_total and ends[i] > starts[i + 1]:
            ends[i] = max(starts[i] + 0.10, starts[i + 1])

    out_lines: list[dict[str, Any]] = []
    for li, (speaker, _) in enumerate(lyric_lines):
        words = [
            {
                "text": item["text"],
                "start": round(starts[i], 3),
                "end": round(ends[i], 3),
            }
            for i, item in enumerate(flat)
            if item["line_idx"] == li
        ]
        out_lines.append({
            "id": f"line-{li + 1}",
            "speaker": speaker,
            "speakerColor": SPEAKER_COLORS.get(speaker, "#facc15"),
            "start": words[0]["start"],
            "end": words[-1]["end"],
            "words": words,
        })

    ratio = matched / max(1, n_total)
    return out_lines, ratio


def compress_good_as_new() -> None:
    src = PUBLIC_SONGS / "good-as-new" / "video.mp4"
    tmp = PUBLIC_SONGS / "good-as-new" / "video_tmp.mp4"
    if not src.exists():
        return
    if tmp.exists() and tmp.stat().st_size > 1_000_000:
        try:
            tmp.replace(src)
        except PermissionError:
            print(f"[good-as-new] video.mp4 locked by viewer; using existing size ({src.stat().st_size / (1024 * 1024):.1f} MB) and removing tmp later.")
            tmp_mb = tmp.stat().st_size / (1024 * 1024)
            print(f"[good-as-new] compressed ready at {tmp.name} ({tmp_mb:.1f} MB)")
            return
    size_mb = src.stat().st_size / (1024 * 1024)
    if size_mb <= 16.0:
        print(f"[good-as-new] already compact ({size_mb:.1f} MB)")
        return
    print(f"[good-as-new] re-encoding {size_mb:.1f} MB -> CRF 24 mobile H.264...")
    run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(src),
        "-vf", "scale=-2:720",
        "-c:v", "libx264", "-preset", "medium", "-crf", "24",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        str(tmp),
    ])
    try:
        tmp.replace(src)
    except PermissionError:
        print(f"[good-as-new] video.mp4 locked; keeping {tmp.name}")
        return
    w, h, dur = probe_video(src)
    print(f"[good-as-new] -> {w}x{h}, {dur:.1f}s, {src.stat().st_size / (1024 * 1024):.1f} MB")


def main() -> None:
    from faster_whisper import WhisperModel

    print("Loading faster-whisper model (base.en, cpu, int8)...")
    model = WhisperModel("base.en", device="cpu", compute_type="int8")

    compress_good_as_new()

    summary_rows: list[str] = []

    for song in SONGS:
        sid = song["id"]
        yt_id = song["yt_id"]
        song_dir = PUBLIC_SONGS / sid
        song_dir.mkdir(parents=True, exist_ok=True)
        video_out = song_dir / "video.mp4"
        poster_out = song_dir / "poster.jpg"
        lyrics_out = song_dir / "lyrics.json"

        raw_pattern = str(SCRIPTS_DIR / f"raw_{sid}.%(ext)s")
        raw_mp4 = SCRIPTS_DIR / f"raw_{sid}.mp4"
        raw_wav = SCRIPTS_DIR / f"raw_{sid}.wav"

        if not video_out.exists() or video_out.stat().st_size < 1_000_000:
            print(f"\n[{sid}] Downloading https://www.youtube.com/watch?v={yt_id} ...")
            run([
                sys.executable, "-m", "yt_dlp",
                "-S", "res:1080,vcodec:h264,acodec:m4a",
                "--no-playlist",
                "--merge-output-format", "mp4",
                "-o", raw_pattern,
                f"https://www.youtube.com/watch?v={yt_id}",
            ])
            if not raw_mp4.exists():
                candidates = list(SCRIPTS_DIR.glob(f"raw_{sid}.*"))
                if not candidates:
                    raise RuntimeError(f"Download missing for {sid}")
                raw_mp4 = candidates[0]

            print(f"[{sid}] Encoding crisp 720p H.264/AAC (+faststart)...")
            run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(raw_mp4),
                "-vf", "scale=-2:720",
                "-c:v", "libx264", "-preset", "medium", "-crf", "24",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart",
                str(video_out),
            ])
        else:
            print(f"\n[{sid}] video.mp4 already present, skipping download.")

        w, h, dur = probe_video(video_out)
        if h < 720:
            raise RuntimeError(f"[{sid}] Height {h} < 720p!")
        size_mb = video_out.stat().st_size / (1024 * 1024)

        if not poster_out.exists():
            ss = min(song.get("poster_sec", 10), max(2, dur * 0.15))
            run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-ss", f"{ss:.1f}",
                "-i", str(video_out),
                "-frames:v", "1", "-q:v", "3",
                str(poster_out),
            ])

        print(f"[{sid}] Extracting audio & transcribing with faster-whisper...")
        import wave
        import numpy as np
        run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(video_out),
            "-vn", "-ac", "1", "-ar", "16000", "-f", "wav",
            str(raw_wav),
        ])
        with wave.open(str(raw_wav), "rb") as wf:
            pcm = wf.readframes(wf.getnframes())
        audio_np = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        segments, _ = model.transcribe(
            audio_np,
            word_timestamps=True,
            vad_filter=False,
            condition_on_previous_text=False,
        )
        whisper_words: list[tuple[str, float, float]] = []
        for seg in segments:
            if not seg.words:
                continue
            for wd in seg.words:
                txt = (wd.word or "").strip()
                if txt:
                    whisper_words.append((txt, float(wd.start), float(wd.end)))

        print(f"[{sid}] Whisper heard {len(whisper_words)} words.")
        lines, ratio = align_lines_to_whisper(song["lines"], whisper_words, dur)

        payload = {
            "id": sid,
            "title": song["title"],
            "subtitle": song["subtitle"],
            "videoUrl": f"songs/{sid}/video.mp4",
            "posterUrl": f"songs/{sid}/poster.jpg",
            "duration": round(dur, 2),
            "defaultCursor": "steam",
            "lines": lines,
        }
        lyrics_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        # Validate monotonicity
        prev = 0.0
        for line in lines:
            for item in line["words"]:
                assert item["start"] < item["end"], (sid, item)
                assert item["start"] >= prev - 0.02, (sid, prev, item)
                prev = item["start"]

        summary_rows.append(
            f"  {sid:22s} | {w}x{h} | {size_mb:5.1f} MB | {dur:5.1f}s | {len(lines):2d} lines | match={ratio:5.1%}"
        )

        # Clean up temp files for this song
        for tmp in SCRIPTS_DIR.glob(f"raw_{sid}.*"):
            try:
                tmp.unlink()
            except OSError:
                pass

    # Add good-as-new to summary table
    gan_path = PUBLIC_SONGS / "good-as-new" / "video.mp4"
    gw, gh, gdur = probe_video(gan_path)
    gmb = gan_path.stat().st_size / (1024 * 1024)
    gjson = json.loads((PUBLIC_SONGS / "good-as-new" / "lyrics.json").read_text(encoding="utf-8"))
    summary_rows.insert(
        1,
        f"  {'good-as-new':22s} | {gw}x{gh} | {gmb:5.1f} MB | {gdur:5.1f}s | {len(gjson['lines']):2d} lines | verified",
    )

    # Emit catalog.json
    catalog = [f"songs/{sid}/lyrics.json" for sid in CATALOG_ORDER if (PUBLIC_SONGS / sid / "lyrics.json").exists()]
    (PUBLIC_SONGS / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")

    # Remove old raw caption file if unused
    old_cap = SCRIPTS_DIR / "raw_captions.en.json3"
    if old_cap.exists():
        old_cap.unlink()

    total_mb = sum(
        (PUBLIC_SONGS / sid / "video.mp4").stat().st_size / (1024 * 1024)
        for sid in CATALOG_ORDER
        if (PUBLIC_SONGS / sid / "video.mp4").exists()
    )
    print("\n=== SONG CATALOG SUMMARY ===")
    for row in summary_rows:
        print(row)
    print(f"Total video payload: {total_mb:.1f} MB across {len(catalog)} songs")
    print(f"Wrote {PUBLIC_SONGS / 'catalog.json'}")


if __name__ == "__main__":
    main()

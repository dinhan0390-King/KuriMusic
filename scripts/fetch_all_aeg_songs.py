#!/usr/bin/env python3
"""Download, encode (1280x720 animation-tuned H.264/AAC +faststart), extract posters,
and Whisper-sync up to 41 brand-new official Thomas & Friends: All Engines Go songs
into public/songs/, then rebuild public/songs/catalog.json (~60 HD songs total).
"""

from __future__ import annotations

import json
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_SONGS = ROOT / "public" / "songs"
SCRIPTS_DIR = ROOT / "scripts"

sys.path.insert(0, str(SCRIPTS_DIR))
import split_compilation as sc

PALETTE = ["#38bdf8", "#facc15", "#fb923c", "#4ade80", "#f472b6", "#a78bfa"]

NEW_SONGS: list[tuple[str, str, str]] = [
    ("all-engines-go-theme", "7V3VuIQ1Ia8", "All Engines Go Theme Song"),
    ("chugga-chugga-snooze-snooze", "3-WrGwXTAc8", "Chugga-Chugga Snooze Snooze"),
    ("blowing-off-steam", "iDTzhOIhXD0", "Blowing Off Steam"),
    ("this-was-unexpected", "JN9Tt7iGm8k", "This Was Unexpected"),
    ("sense-of-sodor", "kkau0Xor5e0", "Sense of Sodor"),
    ("song-of-sodor", "SAkcDRYM3OE", "Song of Sodor"),
    ("a-gift-to-remember", "e8sBiqqrjcw", "A Gift to Remember"),
    ("get-on-the-laugh-track", "YKRX39RheeE", "Get on the Laugh Track"),
    ("when-i-go-fast", "gsxOLimEMmw", "When I Go Fast"),
    ("fast-to-go-slow", "3H2xyVPNtec", "Fast to Go Slow"),
    ("do-your-best", "ngiugTyMfT8", "Do Your Best"),
    ("slow-it-on-down", "zyU_oRhN8xM", "Slow It On Down"),
    ("training-song", "VVRDj6_WF9M", "Training Song"),
    ("a-mistake-is-what-it-takes", "KukAOB6mDzk", "A Mistake is What it Takes"),
    ("make-things-right", "nB3dgLzmRVU", "Make Things Right"),
    ("stuff", "1opllpNLS8Y", "Stuff"),
    ("nothings-stopping-me-now", "oyfxirwxdkk", "Nothing's Stopping Me Now!"),
    ("the-true-you", "9f18SJKi_PI", "The True You"),
    ("worth-doing-right", "A1b0-fj7_yk", "Worth Doing Right"),
    ("the-do-over-dance", "mGFnhDf9SRw", "The Do-Over Dance"),
    ("choo-choo-choose", "UXZUTrZNU6M", "Choo-Choo-Choose"),
    ("instead", "RMxBs_HZ22I", "Instead"),
    ("what-i-see", "rz8s2myWBcw", "What I See"),
    ("building-better-for-everybody", "HE0TV_U5Aig", "Building Better for Everybody"),
    ("stay-on-track-with-yourself", "QajwDVkCAQM", "Stay on Track with Yourself"),
    ("surprise", "YurUg1MgSUU", "Surprise"),
    ("quackity-quack", "AFLFZOOX4HY", "Quackity Quack"),
    ("find-a-new-way", "MQOt0w4GfOw", "Find a New Way"),
    ("railroad-races", "yA3L5BcpicU", "Railroad Races"),
    ("christmastime-on-the-rails", "jr6SUrRGLL4", "Christmastime On The Rails"),
    ("a-christmas-wish", "6TUpp9yxDwE", "A Christmas Wish"),
    ("ho-ho-hold-on-santa-claus", "o6xCsQ_itHY", "Ho-Ho-Hold On Santa Claus"),
    ("a-wish-of-merry-christmas", "t4T62aAn6i0", "A Wish of Merry Christmas"),
    ("spring-start", "o2ZT8vLepNk", "Spring Start"),
    ("i-am-a-okay", "GTqxhaPkU_g", "I Am A-Okay"),
    ("good-friends-will-help", "EWEHhBmVOt4", "Good Friends Will Help"),
    ("are-you-asleep-yet", "7_MBEP1F20g", "Are You Asleep Yet?"),
    ("good-sports", "bCzOFdfy4Wg", "Good Sports"),
    ("i-wish", "HRMPbBxintg", "I Wish"),
    ("the-waiting-game", "N22AbbJSycc", "The Waiting Game"),
    ("the-world-has-a-mind-of-its-own", "u1QoNmtPZhE", "The World Has a Mind of Its Own"),
]

TOP_ORDER = [
    "all-engines-go-theme",
    "what-brave-engines-do",
    "good-as-new",
    "welcome-to-sodor",
    "you-cant-stop-me",
    "partner-on-the-rails",
    "im-gonna-chug",
    "the-mail-delivery-song",
    "on-my-own",
    "secret-agents",
    "feet-tailbone-ribs-and-claws",
    "music-is-everywhere",
    "whats-awesome-about-this-place",
    "between-you-and-me",
    "the-number-one-engine",
    "everyone-is-afraid-a-little",
    "if-i-was-a-super-train",
    "knights-of-the-turntable",
    "i-am-sure-feeling-lucky",
    "chasing-rainbows",
]


def download_and_encode(item: tuple[int, str, str, str]) -> dict[str, Any]:
    idx, sid, yt_id, title = item
    song_dir = PUBLIC_SONGS / sid
    song_dir.mkdir(parents=True, exist_ok=True)
    video_out = song_dir / "video.mp4"
    poster_out = song_dir / "poster.jpg"
    url = f"https://www.youtube.com/watch?v={yt_id}"

    try:
        if not video_out.exists() or video_out.stat().st_size < 500_000:
            raw_pat = str(SCRIPTS_DIR / f"raw_aeg_{sid}.%(ext)s")
            proc = subprocess.run(
                [
                    sys.executable, "-m", "yt_dlp",
                    "-S", "res:1080,vcodec:h264,acodec:m4a",
                    "--no-playlist",
                    "--retries", "2",
                    "--merge-output-format", "mp4",
                    "-o", raw_pat,
                    url,
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                msg = (proc.stderr or proc.stdout or "yt-dlp failed").strip().splitlines()[-1]
                return {"id": sid, "title": title, "status": "skipped", "reason": f"download: {msg[:120]}"}

            candidates = list(SCRIPTS_DIR.glob(f"raw_aeg_{sid}.*"))
            if not candidates:
                return {"id": sid, "title": title, "status": "skipped", "reason": "no downloaded file"}
            raw_file = candidates[0]

            sw, sh, sdur = sc.probe_video(raw_file)
            if sh < 720:
                for f in candidates:
                    f.unlink(missing_ok=True)
                return {"id": sid, "title": title, "status": "skipped", "reason": f"low res {sw}x{sh} < 720p"}

            # Crisp 1280x720 cartoon-tuned H.264/AAC (+faststart)
            enc = subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-i", str(raw_file),
                    "-vf", "scale=-2:720",
                    "-c:v", "libx264", "-preset", "fast", "-tune", "animation", "-crf", "26",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "96k",
                    "-movflags", "+faststart",
                    str(video_out),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            for f in candidates:
                f.unlink(missing_ok=True)

            if enc.returncode != 0 or not video_out.exists():
                return {"id": sid, "title": title, "status": "skipped", "reason": "ffmpeg encode failed"}

        w, h, dur = sc.probe_video(video_out)
        if h < 720:
            video_out.unlink(missing_ok=True)
            return {"id": sid, "title": title, "status": "skipped", "reason": f"encoded height {h} < 720p"}

        if not poster_out.exists():
            ss = min(14.0, max(2.5, dur * 0.15))
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-ss", f"{ss:.1f}",
                    "-i", str(video_out),
                    "-frames:v", "1", "-q:v", "3",
                    str(poster_out),
                ],
                check=False,
            )

        size_mb = video_out.stat().st_size / (1024 * 1024)
        return {
            "id": sid,
            "title": title,
            "status": "ok",
            "w": w,
            "h": h,
            "dur": dur,
            "mb": size_mb,
            "color": PALETTE[idx % len(PALETTE)],
        }
    except Exception as exc:
        for f in SCRIPTS_DIR.glob(f"raw_aeg_{sid}.*"):
            f.unlink(missing_ok=True)
        return {"id": sid, "title": title, "status": "skipped", "reason": str(exc)[:140]}


def main() -> None:
    from faster_whisper import WhisperModel

    PUBLIC_SONGS.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

    print(f"=== STAGE A: Downloading & encoding {len(NEW_SONGS)} All Engines Go HD songs (workers=3) ===")
    ok_items: list[dict[str, Any]] = []
    skipped_items: list[dict[str, Any]] = []

    jobs = [(i, sid, yt_id, title) for i, (sid, yt_id, title) in enumerate(NEW_SONGS)]
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(download_and_encode, job): job for job in jobs}
        done_count = 0
        for fut in as_completed(futs):
            done_count += 1
            res = fut.result()
            if res["status"] == "ok":
                ok_items.append(res)
                print(f"  [{done_count:2d}/{len(jobs)}] OK   {res['id']:32s} | {res['w']}x{res['h']} | {res['mb']:5.1f} MB | {res['dur']:5.1f}s")
            else:
                skipped_items.append(res)
                print(f"  [{done_count:2d}/{len(jobs)}] SKIP {res['id']:32s} | {res['reason']}")

    # Stage B: Whisper word-level transcription (fast base.en, cpu_threads=8, vad_filter=False)
    print(f"\n=== STAGE B: Whisper word-level syncing {len(ok_items)} songs ===")
    need_sync = [r for r in ok_items if not (PUBLIC_SONGS / r["id"] / "lyrics.json").exists()]
    if need_sync:
        model = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=8)
        for i, res in enumerate(sorted(need_sync, key=lambda x: x["id"]), 1):
            sid = res["id"]
            vid = PUBLIC_SONGS / sid / "video.mp4"
            wav = SCRIPTS_DIR / f"raw_w_{sid}.wav"
            try:
                sc.run([
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-i", str(vid),
                    "-vn", "-ac", "1", "-ar", "16000", "-f", "wav",
                    str(wav),
                ])
                with wave.open(str(wav), "rb") as wf:
                    pcm = wf.readframes(wf.getnframes())
                audio_np = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
                segs, _ = model.transcribe(
                    audio_np,
                    word_timestamps=True,
                    vad_filter=False,
                    condition_on_previous_text=False,
                    no_speech_threshold=0.9,
                    log_prob_threshold=-1.5,
                )
                raw_words = [
                    (w.word.strip(), float(w.start), float(w.end))
                    for s in segs if s.words
                    for w in s.words if w.word.strip()
                ]
                words = sc.clean_words(raw_words, res["dur"])
                lines = sc.group_words_into_lines(words, res["dur"], res["color"])
                prev = 0.0
                for line in lines:
                    for item_w in line["words"]:
                        if item_w["end"] <= item_w["start"]:
                            item_w["end"] = round(min(res["dur"], item_w["start"] + 0.12), 3)
                        assert item_w["start"] >= prev - 0.02, (sid, prev, item_w)
                        prev = item_w["start"]
                payload = {
                    "id": sid,
                    "title": res["title"],
                    "subtitle": "Thomas & Friends: All Engines Go",
                    "videoUrl": f"songs/{sid}/video.mp4",
                    "posterUrl": f"songs/{sid}/poster.jpg",
                    "duration": round(res["dur"], 2),
                    "defaultCursor": "steam",
                    "lines": lines,
                }
                (PUBLIC_SONGS / sid / "lyrics.json").write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                print(f"  [{i:2d}/{len(need_sync)}] SYNC {sid:32s} | {len(lines):2d} lines / {len(words):3d} words")
            finally:
                wav.unlink(missing_ok=True)

    # Clean up any leftover temp files
    for f in SCRIPTS_DIR.glob("raw_aeg_*"):
        f.unlink(missing_ok=True)
    for f in SCRIPTS_DIR.glob("raw_w_*"):
        f.unlink(missing_ok=True)

    # Stage C: Rebuild catalog.json with all valid songs
    all_valid = sorted([
        d.name for d in PUBLIC_SONGS.iterdir()
        if d.is_dir()
        and (d / "video.mp4").exists()
        and (d / "poster.jpg").exists()
        and (d / "lyrics.json").exists()
    ])
    ordered: list[str] = []
    for cid in TOP_ORDER:
        if cid in all_valid and cid not in ordered:
            ordered.append(cid)
    for cid in all_valid:
        if cid not in ordered:
            ordered.append(cid)

    catalog = [f"songs/{cid}/lyrics.json" for cid in ordered]
    (PUBLIC_SONGS / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")

    sizes = [(PUBLIC_SONGS / cid / "video.mp4").stat().st_size / (1024 * 1024) for cid in ordered]
    print("\n=== FINAL CATALOG SUMMARY ===")
    print(f"  New OK:     {len(ok_items)} / {len(NEW_SONGS)}")
    print(f"  Skipped:    {len(skipped_items)}")
    print(f"  Total HD:   {len(ordered)} songs")
    print(f"  Size range: {min(sizes):.1f} MB - {max(sizes):.1f} MB")
    print(f"  Total MP4:  {sum(sizes):.1f} MB")
    if skipped_items:
        print("\n  Skipped details:")
        for s in skipped_items:
            print(f"    - {s['id']} ({s['title']}): {s['reason']}")


if __name__ == "__main__":
    main()

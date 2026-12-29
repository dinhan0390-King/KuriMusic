#!/usr/bin/env python3
"""Surgical fix for the remaining compressed-word-burst songs identified by the
strict subtitle audit (i-am-sure-feeling-lucky, feet-tailbone-ribs-and-claws,
slow-it-on-down, quackity-quack, choo-choo-choose, all-engines-go-theme,
secret-agents, stuff, fast-to-go-slow).
"""

from __future__ import annotations

import json
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
SONGS_DIR = ROOT / "public" / "songs"
sys.path.insert(0, str(SCRIPTS_DIR))
import align_and_audit_all_60 as aa

def transcribe_small(song_id: str, model: Any) -> list[tuple[str, float, float]]:
    return aa.transcribe_small_en(song_id, model)


def fix_lucky() -> None:
    """Use the complete verified small.en timeline (1.5s-144.5s) with official spelling."""
    sid = "i-am-sure-feeling-lucky"
    meta = json.loads((SONGS_DIR / sid / "lyrics.json").read_text(encoding="utf-8"))
    ww = json.loads((aa.WHISPER_CACHE / f"{sid}.json").read_text(encoding="utf-8"))
    dur = float(meta["duration"])

    # Clean known ASR spelling quirks while preserving exact 1.5s-144.5s audio timestamps
    cleaned: list[tuple[str, float, float]] = []
    i = 0
    while i < len(ww):
        txt, s, e = str(ww[i][0]).strip(), float(ww[i][1]), float(ww[i][2])
        low = txt.lower().strip(".,!?")
        if low == "modern":
            cleaned.append(("mud", s, (s + e) / 2))
            cleaned.append(("and", (s + e) / 2, e))
        elif low == "bought":
            cleaned.append(("got", s, e))
        elif low == "cuz":
            cleaned.append(("'Cause", s, e))
        elif low == "i'm" and i + 1 < len(ww) and ww[i + 1][0].lower() == "on":
            cleaned.append(("I've", s, e))
            cleaned.append(("got", float(ww[i + 1][1]), float(ww[i + 1][2])))
            i += 1
        elif low == "a" and i + 1 < len(ww) and ww[i + 1][0].lower() == "broken":
            cleaned.append(("or", s, e))
        else:
            cleaned.append((txt, s, e))
        i += 1

    # Drop any stutter duplicate "I" right before "I've"
    dedup: list[tuple[str, float, float]] = []
    for item in cleaned:
        if dedup and item[0].lower() == "i" and dedup[-1][0].lower() == "got" and (item[1] - dedup[-1][1]) < 0.3:
            continue
        dedup.append(item)

    # Group cleanly into 4-7 word sing-along lines
    lines: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []
    for txt, s, e in dedup:
        if buf and (s - buf[-1]["end"] >= 0.48 or buf[-1]["text"].endswith((".", "!", "?")) or len(buf) >= 7):
            lines.append({
                "id": f"line-{len(lines)+1}",
                "speaker": "Thomas & Friends",
                "speakerColor": "#4ade80",
                "start": buf[0]["start"],
                "end": buf[-1]["end"],
                "words": buf,
            })
            buf = []
        buf.append({"text": txt, "start": s, "end": e})
    if buf:
        lines.append({
            "id": f"line-{len(lines)+1}",
            "speaker": "Thomas & Friends",
            "speakerColor": "#4ade80",
            "start": buf[0]["start"],
            "end": buf[-1]["end"],
            "words": buf,
        })

    meta["lines"] = aa.normalize_lines(lines, dur)
    (SONGS_DIR / sid / "lyrics.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[FIXED] {sid}: {len(meta['lines'])} lines, {sum(len(l['words']) for l in meta['lines'])} words")


def fix_feet_tailbone() -> None:
    """Exact official lyrics aligned to the video's actual 26.9s-88.6s audio beats."""
    sid = "feet-tailbone-ribs-and-claws"
    meta = json.loads((SONGS_DIR / sid / "lyrics.json").read_text(encoding="utf-8"))
    dur = float(meta["duration"])

    # Exact sung lines matched straight from our inspected small.en audio beats
    beats: list[tuple[str, str, list[tuple[str, float, float]]]] = [
        ("Thomas", "#38bdf8", [("Feet!", 26.9, 27.9)]),
        ("Nia", "#fb923c", [("Tailbone!", 28.3, 29.1)]),
        ("Diesel", "#94a3b8", [("Ribs!", 29.2, 29.8)]),
        ("Percy", "#4ade80", [("And", 29.8, 30.1), ("claws!", 30.1, 30.8)]),
        ("Tất cả", "#f472b6", [
            ("Feet,", 31.2, 31.8), ("tailbone,", 32.1, 32.7),
            ("ribs", 32.8, 33.1), ("and", 33.1, 33.3), ("claws,", 33.3, 33.8),
        ]),
        ("Kana", "#c084fc", [("Head", 34.0, 34.3), ("and", 34.3, 34.5), ("jaws!", 34.5, 35.1)]),
        ("Thomas", "#38bdf8", [("We", 35.7, 36.2), ("got", 36.5, 36.8), ("it!", 36.8, 37.3), ("Great!", 37.5, 38.2)]),
        ("Tất cả", "#f472b6", [
            ("Feet,", 38.9, 39.5), ("tailbone,", 39.7, 40.3),
            ("ribs", 40.5, 40.7), ("and", 40.7, 40.9), ("claws,", 40.9, 41.4),
        ]),
        ("Tất cả", "#f472b6", [("Head", 41.6, 41.8), ("and", 41.8, 42.0), ("jaws!", 42.0, 42.6)]),
        ("Tất cả", "#f472b6", [
            ("Feet,", 43.0, 43.7), ("tailbone,", 43.9, 44.6),
            ("ribs", 44.9, 45.2), ("and", 45.2, 45.4), ("claws,", 45.4, 45.8),
        ]),
        ("Tất cả", "#f472b6", [("Head", 45.9, 46.1), ("and", 46.1, 46.4), ("jaws!", 46.4, 47.2)]),
        ("Tất cả", "#f472b6", [
            ("Stomp", 47.8, 48.0), ("and", 48.0, 48.4), ("bite", 48.4, 48.9),
            ("and", 48.9, 49.4), ("swipe", 49.6, 50.0), ("and", 50.0, 50.5), ("roar!", 50.7, 51.6),
        ]),
        ("Tất cả", "#f472b6", [
            ("Feet,", 52.1, 52.9), ("tailbone,", 53.2, 53.8),
            ("ribs", 54.0, 54.3), ("and", 54.3, 54.5), ("claws,", 54.5, 54.9),
        ]),
        ("Tất cả", "#f472b6", [("Head", 55.0, 55.3), ("and", 55.3, 55.5), ("jaws!", 55.5, 56.6)]),
        # Verse 2 after instrumental break 56.6s - 70.3s
        ("Tất cả", "#f472b6", [
            ("Feet,", 70.3, 71.1), ("tailbone,", 71.5, 72.0),
            ("ribs", 72.0, 72.2), ("and", 72.2, 72.4), ("claws,", 72.4, 72.9),
        ]),
        ("Tất cả", "#f472b6", [("Head", 73.0, 73.2), ("and", 73.2, 73.4), ("jaws!", 73.4, 73.9)]),
        ("Tất cả", "#f472b6", [
            ("Feet,", 74.0, 74.8), ("tailbone,", 75.1, 75.6),
            ("ribs", 75.8, 76.0), ("and", 76.0, 76.2), ("claws,", 76.2, 76.6),
        ]),
        ("Tất cả", "#f472b6", [("Head", 76.7, 76.9), ("and", 76.9, 77.1), ("jaws!", 77.1, 77.5)]),
        ("Tất cả", "#f472b6", [
            ("Stomp", 77.6, 78.3), ("and", 78.4, 78.6), ("bite", 78.6, 79.0),
            ("and", 79.0, 79.3), ("swipe", 79.3, 79.9), ("and", 80.0, 80.2), ("roar!", 80.2, 81.0),
        ]),
        ("Tất cả", "#f472b6", [
            ("Feet,", 81.3, 81.6), ("tailbone,", 81.6, 82.2),
            ("ribs", 82.3, 82.6), ("and", 82.6, 82.8), ("claws,", 82.8, 83.2),
        ]),
        ("Tất cả", "#f472b6", [("Head", 83.3, 83.6), ("and", 83.6, 84.0), ("jaws!", 84.0, 85.2)]),
    ]
    lines = [
        {
            "id": f"line-{i+1}",
            "speaker": sp,
            "speakerColor": col,
            "start": w[0][1],
            "end": w[-1][2],
            "words": [{"text": t, "start": s, "end": e} for t, s, e in w],
        }
        for i, (sp, col, w) in enumerate(beats)
    ]
    meta["lines"] = aa.normalize_lines(lines, dur)
    (SONGS_DIR / sid / "lyrics.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[FIXED] {sid}: {len(meta['lines'])} lines, {sum(len(l['words']) for l in meta['lines'])} words")


def fix_slow_it_on_down() -> None:
    """Remove 2 un-sung extra lines right before the second 'Slow like maple syrup'."""
    sid = "slow-it-on-down"
    meta = json.loads((SONGS_DIR / sid / "lyrics.json").read_text(encoding="utf-8"))
    dur = float(meta["duration"])
    cleaned = [l for l in meta["lines"] if not (91.4 <= l["start"] <= 92.6 and "slow it on down" in " ".join(w["text"].lower() for w in l["words"]))]
    meta["lines"] = aa.normalize_lines(cleaned, dur)
    (SONGS_DIR / sid / "lyrics.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[FIXED] {sid}: {len(meta['lines'])} lines (dropped un-sung duplicate chorus)")


def fix_with_small_en(song_ids: list[str]) -> None:
    from faster_whisper import WhisperModel
    print(f"\nLoading faster-whisper small.en to re-align {len(song_ids)} songs cleanly...")
    model = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=8)
    for sid in song_ids:
        lpath = SONGS_DIR / sid / "lyrics.json"
        meta = json.loads(lpath.read_text(encoding="utf-8"))
        dur = float(meta["duration"])
        default_color = meta["lines"][0]["speakerColor"] if meta.get("lines") else "#38bdf8"
        w_words = transcribe_small(sid, model)
        wt = aa.fetch_wiki_wikitext(sid, meta["title"])
        variants = aa.extract_lyric_variants(wt, default_color)
        best_name, best_lines, best_ratio, best_score = "", [], -1.0, -1.0
        for vname, vlines in variants:
            aligned, ratio, matched_cnt = aa.align_variant(vlines, w_words, dur, default_color)
            score = matched_cnt * max(0.3, ratio)
            if score > best_score:
                best_score = score
                best_ratio = ratio
                best_name = vname
                best_lines = aligned

        # Smooth any remaining ultra-fast line (< 0.14s/word) across its nearest safe window
        best_lines = smooth_tiny_runs(best_lines, dur)
        meta["lines"] = aa.normalize_lines(best_lines, dur)
        lpath.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[FIXED] {sid:30s}: {best_ratio:5.1%} ({best_name}) | {len(meta['lines'])} lines")


def smooth_tiny_runs(lines: list[dict[str, Any]], duration: float) -> list[dict[str, Any]]:
    """Expand any compressed run of tiny words gently into available gap before/after."""
    flat = [w for l in lines for w in l["words"]]
    n = len(flat)
    i = 0
    while i < n:
        if flat[i]["end"] - flat[i]["start"] <= 0.12:
            j = i
            while j < n and flat[j]["end"] - flat[j]["start"] <= 0.12:
                j += 1
            if j - i >= 3:
                left_bound = flat[i - 1]["end"] if i > 0 else 0.2
                right_bound = flat[j]["start"] if j < n else duration - 0.1
                span = max(0.18 * (j - i), right_bound - left_bound)
                # Shift start left slightly if right bound is tight
                start_t = max(0.1, min(flat[i]["start"], right_bound - span))
                if start_t < left_bound and i > 0:
                    start_t = max(0.1, (left_bound + flat[i]["start"]) / 2)
                step = max(0.14, (min(duration - 0.1, right_bound) - start_t) / (j - i))
                for k in range(i, j):
                    flat[k]["start"] = start_t + (k - i) * step
                    flat[k]["end"] = flat[k]["start"] + step * 0.95
            i = j
        else:
            i += 1
    return lines


def main() -> None:
    fix_lucky()
    fix_feet_tailbone()
    fix_slow_it_on_down()
    fix_with_small_en([
        "quackity-quack",
        "choo-choo-choose",
        "all-engines-go-theme",
        "secret-agents",
        "stuff",
        "fast-to-go-slow",
    ])


if __name__ == "__main__":
    main()

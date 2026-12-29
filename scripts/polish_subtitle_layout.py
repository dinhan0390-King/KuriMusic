#!/usr/bin/env python3
"""Polish subtitle layout across all 60 KuriMusic songs to guarantee zero
overlapping text, zero leaked speaker strings, short crisp badges, and
short single-row-friendly lines on both desktop and mobile landscape screens.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SONGS_DIR = ROOT / "public" / "songs"
SCRIPTS_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import align_and_audit_all_60 as aa


def clean_speaker(speaker: str, fallback_color: str) -> tuple[str, str]:
    s = speaker.strip()
    if "/" in s:
        parts = [p.strip() for p in s.split("/") if p.strip()]
        if len(parts) >= 3:
            return "Tất cả", "#f472b6"
        if len(parts) == 2:
            joined = f"{parts[0]} & {parts[1]}"
            if len(joined) > 20:
                return "Tất cả", "#f472b6"
            return joined, aa.speaker_color(parts[0], fallback_color)
    if len(s) > 20:
        return "Tất cả", "#f472b6"
    return s, fallback_color


def split_long_line(line: dict[str, Any], max_chars: int = 36) -> list[dict[str, Any]]:
    words = line["words"]
    if len(words) < 5:
        return [line]
    text = " ".join(w["text"] for w in words)
    if len(text) <= max_chars:
        return [line]

    # Prefer splitting near midpoint on punctuation or natural pause
    n = len(words)
    mid = n / 2.0
    best_idx = -1
    best_score = -1e9
    for i in range(2, n - 1):
        left_len = len(" ".join(w["text"] for w in words[:i]))
        right_len = len(" ".join(w["text"] for w in words[i:]))
        if left_len > max_chars + 4 or right_len > max_chars + 4:
            continue
        score = -abs(i - mid) * 2.0 - abs(left_len - right_len) * 0.2
        if words[i - 1]["text"].endswith((",", ";", ":", "—", "!", "?")):
            score += 6.0
        gap = float(words[i]["start"]) - float(words[i - 1]["end"])
        score += min(4.0, gap * 8.0)
        if score > best_score:
            best_score = score
            best_idx = i

    if best_idx == -1:
        best_idx = n // 2

    left_words = words[:best_idx]
    right_words = words[best_idx:]
    out: list[dict[str, Any]] = []
    for chunk in (left_words, right_words):
        if not chunk:
            continue
        sub = {
            "id": line["id"],
            "speaker": line["speaker"],
            "speakerColor": line["speakerColor"],
            "start": chunk[0]["start"],
            "end": chunk[-1]["end"],
            "words": chunk,
        }
        out.extend(split_long_line(sub, max_chars=max_chars))
    return out


def main() -> None:
    cat = json.loads((SONGS_DIR / "catalog.json").read_text(encoding="utf-8"))
    leaks_removed = 0
    speakers_shortened = 0
    lines_split = 0

    for rel in cat:
        p = ROOT / "public" / rel
        meta = json.loads(p.read_text(encoding="utf-8"))
        dur = float(meta["duration"])
        new_lines: list[dict[str, Any]] = []

        for line in meta.get("lines", []):
            # 1. Remove leaked speaker tokens (e.g. "Thomas/Percy/Nia/...")
            cleaned_words = []
            for w in line.get("words", []):
                txt = str(w["text"])
                if "/" in txt and len(txt) > 12:
                    leaks_removed += 1
                    # Keep a trailing genuine word only if e.g. ".../The"
                    tail = txt.split("/")[-1].strip()
                    if tail.lower() in ("the", "a", "an", "and", "we", "i"):
                        w = {**w, "text": tail}
                        cleaned_words.append(w)
                    continue
                cleaned_words.append(w)
            if not cleaned_words:
                continue

            # 2. Shorten giant speaker badges
            sp, col = clean_speaker(line.get("speaker", "Thomas & Friends"), line.get("speakerColor", "#38bdf8"))
            if sp != line.get("speaker"):
                speakers_shortened += 1

            rebuilt = {
                "id": line["id"],
                "speaker": sp,
                "speakerColor": col,
                "start": cleaned_words[0]["start"],
                "end": cleaned_words[-1]["end"],
                "words": cleaned_words,
            }

            # 3. Split lines > 36 chars cleanly for single-row mobile landscape display
            split_parts = split_long_line(rebuilt, max_chars=36)
            if len(split_parts) > 1:
                lines_split += len(split_parts) - 1
            new_lines.extend(split_parts)

        meta["lines"] = aa.normalize_lines(new_lines, dur)
        p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Polished {len(cat)} songs:")
    print(f"  Leaked speaker tokens removed: {leaks_removed}")
    print(f"  Oversized speaker badges shortened: {speakers_shortened}")
    print(f"  Long lines split (<= 36 chars): {lines_split}")


if __name__ == "__main__":
    main()

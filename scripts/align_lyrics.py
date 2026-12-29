#!/usr/bin/env python3
"""Align official 'Good as New' lyrics against YouTube json3 word-level captions."""

from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAPTIONS_PATH = ROOT / "scripts" / "raw_captions.en.json3"
OUTPUT_PATH = ROOT / "public" / "songs" / "good-as-new" / "lyrics.json"
VIDEO_DURATION = 114.61

SPEAKER_COLORS = {
    "Thomas": "#38bdf8",
    "Sandy": "#facc15",
    "Carly & Sandy": "#fb923c",
    "Thomas & Percy": "#4ade80",
    "Tất cả": "#f472b6",
}

# Short, kid-friendly sing-along lines matching what is actually sung in ZvhI3F43GPU
LYRIC_LINES = [
    ("Thomas", "Aw yeah!"),
    ("Thomas", "Let's put this thingy here,"),
    ("Thomas", "and try that jobber there."),
    ("Sandy", "Don't worry if it breaks—"),
    ("Carly & Sandy", "I think we've got a spare!"),
    ("Tất cả", "If you care:"),
    ("Tất cả", "Rethink and repair!"),
    ("Tất cả", "We'll soon get it there!"),
    ("Tất cả", "We're almost there!"),
    ("Tất cả", "Just show you care:"),
    ("Tất cả", "Rethink and repair!"),
    ("Carly & Sandy", "Patch that up, spin and shine!"),
    ("Carly & Sandy", "Glue that hub, it looks fine!"),
    ("Thomas & Percy", "He's almost good as new,"),
    ("Thomas & Percy", "and ready for the line!"),
    ("Tất cả", "If you care:"),
    ("Tất cả", "Rethink and repair!"),
    # Second verse (after short instrumental break ~46s-57s)
    ("Thomas", "Let's put this thingy here,"),
    ("Thomas", "and try that jobber there."),
    ("Sandy", "Don't worry if it breaks—"),
    ("Carly & Sandy", "I think we've got a spare!"),
    ("Tất cả", "If you care:"),
    ("Tất cả", "Rethink and repair!"),
    ("Tất cả", "We'll soon get it there!"),
    ("Tất cả", "We're almost there!"),
    ("Tất cả", "Just show you care:"),
    ("Tất cả", "Rethink and repair!"),
    ("Carly & Sandy", "Patch that up, spin and shine!"),
    ("Carly & Sandy", "Glue that hub, it looks fine!"),
    ("Thomas & Percy", "He's almost good as new,"),
    ("Thomas & Percy", "and ready for the line!"),
    ("Tất cả", "If you care:"),
    ("Tất cả", "Rethink and repair!"),
    # Outro
    ("Thomas & Percy", "I think he's good as new!"),
    ("Carly & Sandy", "Don't you?"),
    ("Carly & Sandy", "I think he's almost there!"),
    ("Thomas & Percy", "He's there!"),
    ("Tất cả", "I think he's good as new!"),
    ("Tất cả", "Don't you?"),
    ("Tất cả", "I think he's good as new!"),
    ("Tất cả", "He's good as new!"),
    ("Tất cả", "Rethink and repair!"),
    ("Tất cả", "Wooo!"),
]

# Simple phonetic normalization so auto-caption quirks match official lyrics
SYNONYMS = {
    "oh": "aw",
    "sp": "spin",
    "h": "hub",
    "catch": "patch",
    "rep": "repair",
    "reinking": "rethink",
    "reink": "rethink",
    "w": "wooo",
    "you": "new",
    "to": "just",
}


def norm_token(word: str) -> str:
    cleaned = re.sub(r"[^a-z0-9']", "", word.lower().replace("—", " "))
    return cleaned


def load_caption_words(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    tokens: list[dict] = []
    for ev in data.get("events", []):
        segs = ev.get("segs")
        if not segs:
            continue
        t0 = ev.get("tStartMs", 0)
        for seg in segs:
            raw = seg.get("utf8", "").replace("\n", " ").strip()
            if not raw or raw.startswith("["):
                continue
            off = seg.get("tOffsetMs", 0)
            ts = (t0 + off) / 1000.0
            for piece in raw.split():
                n = norm_token(piece)
                if not n:
                    continue
                tokens.append({
                    "raw": piece,
                    "norm": n,
                    "alt": SYNONYMS.get(n, n),
                    "start": ts,
                })
    # Deduplicate any overlapping identical timestamp artifacts just in case
    tokens.sort(key=lambda x: x["start"])
    print(f"Loaded {len(tokens)} caption tokens:")
    for i in range(0, len(tokens), 10):
        chunk = " ".join(f"{t['raw']}@{t['start']:.2f}" for t in tokens[i:i+10])
        print("  ", chunk)
    return tokens


def align_words(cap_tokens: list[dict]) -> tuple[list[dict], float]:
    flat_lyrics: list[dict] = []
    for line_idx, (speaker, text) in enumerate(LYRIC_LINES):
        for w in text.split():
            n = norm_token(w)
            flat_lyrics.append({
                "line_idx": line_idx,
                "speaker": speaker,
                "text": w,
                "norm": n,
            })

    lyric_keys = [w["norm"] for w in flat_lyrics]
    cap_keys_raw = [t["norm"] for t in cap_tokens]
    cap_keys_alt = [t["alt"] for t in cap_tokens]

    # Map ambiguous "you"->"new" only when raw doesn't match nicely? Using raw+alt carefully:
    # Better: normalize specific known ASR mistakes contextually via exact phrase check first
    cap_keys = []
    cap_starts = []
    for idx, t in enumerate(cap_tokens):
        r = t["norm"]
        ts = t["start"]
        prev_r = cap_tokens[idx - 1]["norm"] if idx > 0 else ""
        if r == "oh" and idx < 3:
            cap_keys.append("aw")
        elif r == "sp":
            cap_keys.append("spin")
        elif r == "h" and prev_r == "that":
            cap_keys.append("hub")
        elif r == "catch" and idx < 60:
            cap_keys.append("patch")
        elif r == "sh" and 78.0 < ts < 83.0:
            # ASR heard "patch that" as "can sh"
            cap_keys.append("that")
        elif r == "can" and 80.5 < ts < 82.0:
            cap_keys.append("patch")
        elif r in ("rep", "reink", "reinking", "everything"):
            if r == "everything":
                cap_keys.append("rethink")
            elif r == "rep" and 55.0 < ts < 58.0:
                # ASR misplaced verse 1's final "repair" after the instrumental break
                cap_keys.append("repair")
                ts = 44.76
            elif r == "rep":
                cap_keys.append("repair")
            else:
                cap_keys.append("rethink")
        elif r == "w" and idx >= len(cap_tokens) - 2:
            cap_keys.append("wooo")
        elif r == "you" and prev_r == "as":
            cap_keys.append("new")
        elif r == "to" and idx < 50 and prev_r == "there":
            cap_keys.append("just")
        else:
            cap_keys.append(r)
        cap_starts.append(ts)

    sm = difflib.SequenceMatcher(None, lyric_keys, cap_keys, autojunk=False)
    anchors: dict[int, float] = {}
    matched = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                li = i1 + offset
                cj = j1 + offset
                anchors[li] = cap_starts[cj]
                matched += 1
        elif tag == "replace":
            # Pair up inside small replace blocks if lengths match cleanly (e.g. ASR typos)
            llen = i2 - i1
            clen = j2 - j1
            if llen == clen:
                for offset in range(llen):
                    li = i1 + offset
                    cj = j1 + offset
                    anchors[li] = cap_starts[cj]
                    matched += 1

    # Hand-tuned fixes for known auto-caption artifacts in ZvhI3F43GPU
    for i, item in enumerate(flat_lyrics):
        lno = item["line_idx"] + 1
        txt = item["norm"]
        # Line 1: keep "Aw" closer to "yeah!" so steam puff doesn't sit idle for 1.6s
        if lno == 1 and txt == "aw":
            anchors[i] = 7.30
        # Line 17: verse 1 ending "Rethink and repair!" before the instrumental break (~46s-57s)
        if lno == 17 and txt == "rethink":
            anchors[i] = 42.85
        if lno == 17 and txt == "repair":
            anchors[i] = 44.75
        # Line 28: verse 2 "Patch that up" (mirroring verse 1's 32.60/33.00/33.20 +49.4s)
        if lno == 28 and txt == "patch":
            anchors[i] = 82.00
        if lno == 28 and txt == "that":
            anchors[i] = 82.38
        # Line 33: verse 2 ending "Rethink and repair!" leading smoothly into outro at 95.32
        if lno == 33 and txt == "rethink":
            anchors[i] = 92.45
        if lno == 33 and txt == "and":
            anchors[i] = 93.05
        if lno == 33 and txt == "repair":
            anchors[i] = 94.15
        # Line 36 & 37: keep "there@"98.92 on line 36 and place line 37 right after
        if lno == 36 and txt == "there":
            anchors[i] = 98.92
        if lno == 37 and txt == "he's":
            anchors[i] = 99.32
        if lno == 37 and txt == "there":
            anchors[i] = 99.55
        # Line 41 & 42: tighten outro phrasing
        if lno == 42 and txt == "rethink":
            anchors[i] = 106.36
        if lno == 42 and txt == "and":
            anchors[i] = 107.10
        if lno == 42 and txt == "repair":
            anchors[i] = 109.85

    # Interpolate any unmatched words smoothly between nearest anchors
    n_total = len(flat_lyrics)
    starts: list[float] = [0.0] * n_total
    anchor_indices = sorted(anchors.keys())
    if not anchor_indices:
        raise RuntimeError("No lyric anchors matched caption tokens!")

    for i in range(n_total):
        if i in anchors:
            starts[i] = anchors[i]
            continue
        left = [a for a in anchor_indices if a < i]
        right = [a for a in anchor_indices if a > i]
        if left and right:
            li = left[-1]
            ri = right[0]
            frac = (i - li) / (ri - li)
            gap = anchors[ri] - anchors[li]
            # If spanning the big instrumental break (gap > 3s), bias tightly to the nearer side
            starts[i] = anchors[li] + frac * gap
        elif left:
            li = left[-1]
            starts[i] = min(VIDEO_DURATION - 0.4, anchors[li] + 0.38 * (i - li))
        else:
            ri = right[0]
            starts[i] = max(0.2, anchors[ri] - 0.38 * (ri - i))

    # Enforce strictly monotonic starts with >= 0.14s spacing
    min_step = 0.14
    for i in range(1, n_total):
        if starts[i] < starts[i - 1] + min_step:
            starts[i] = starts[i - 1] + min_step

    # Clamp to video duration
    max_start = VIDEO_DURATION - 0.25
    if starts[-1] > max_start:
        shift = starts[-1] - max_start
        starts = [max(0.2, s - shift) for s in starts]

    # Compute end times: up to next word start (capped so long gaps don't stretch a single word)
    ends: list[float] = [0.0] * n_total
    for i in range(n_total):
        is_last_in_line = (i == n_total - 1) or (flat_lyrics[i + 1]["line_idx"] != flat_lyrics[i]["line_idx"])
        next_s = starts[i + 1] if i + 1 < n_total else min(VIDEO_DURATION, starts[i] + 1.2)
        raw_gap = next_s - starts[i]
        if is_last_in_line:
            ends[i] = starts[i] + min(max(0.28, raw_gap * 0.9), 1.35)
        else:
            ends[i] = starts[i] + min(max(0.14, raw_gap * 0.96), 0.95)
        if i + 1 < n_total and ends[i] > starts[i + 1]:
            ends[i] = max(starts[i] + 0.10, starts[i + 1])
        ends[i] = min(VIDEO_DURATION, ends[i])

    # Group back into lines
    lines = []
    for line_idx, (speaker, _) in enumerate(LYRIC_LINES):
        words = []
        for i, item in enumerate(flat_lyrics):
            if item["line_idx"] == line_idx:
                words.append({
                    "text": item["text"],
                    "start": round(starts[i], 3),
                    "end": round(ends[i], 3),
                })
        lines.append({
            "id": f"line-{line_idx + 1}",
            "speaker": speaker,
            "speakerColor": SPEAKER_COLORS.get(speaker, "#facc15"),
            "start": words[0]["start"],
            "end": words[-1]["end"],
            "words": words,
        })

    ratio = matched / n_total
    return lines, ratio


def main() -> None:
    cap_tokens = load_caption_words(CAPTIONS_PATH)
    lines, ratio = align_words(cap_tokens)

    # Validate strict monotonicity and bounds
    prev_end = 0.0
    for line in lines:
        assert line["start"] <= line["words"][0]["start"], line
        assert line["end"] >= line["words"][-1]["end"], line
        assert line["end"] <= VIDEO_DURATION + 0.01, line
        for w in line["words"]:
            assert w["start"] < w["end"], w
            assert w["start"] >= prev_end - 0.02, (prev_end, w)
            prev_end = w["start"]

    payload = {
        "id": "good-as-new",
        "title": "Good as New",
        "subtitle": "Thomas & Friends: All Engines Go",
        "videoUrl": "songs/good-as-new/video.mp4",
        "posterUrl": "songs/good-as-new/poster.jpg",
        "duration": VIDEO_DURATION,
        "defaultCursor": "steam",
        "lines": lines,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nAligned {len(lines)} lines ({sum(len(l['words']) for l in lines)} words), match ratio: {ratio:.1%}")
    print(f"Wrote {OUTPUT_PATH}")
    for line in lines:
        txt = " ".join(f"{w['text']}({w['start']:.2f})" for w in line["words"])
        print(f"  [{line['start']:6.2f}-{line['end']:6.2f}] {line['speaker']:14s} | {txt}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Transcribe all downloaded Ghibli MP4s using faster-whisper small (decoding audio
via ffmpeg to 16 kHz mono PCM to bypass av 19.1.0 bug).
Writes scripts/whisper_cache/<slug>.json and scripts/ghibli_whisper_summary.txt.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parent.parent
SONGS_DIR = ROOT / "public" / "songs"
WHISPER_CACHE = ROOT / "scripts" / "whisper_cache"
WHISPER_CACHE.mkdir(parents=True, exist_ok=True)
MANIFEST_PATH = ROOT / "scripts" / "ghibli_manifest.json"
SUMMARY_PATH = ROOT / "scripts" / "ghibli_whisper_summary.txt"


def decode_audio_pcm(mp4_path: Path) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error",
        "-i", str(mp4_path),
        "-f", "s16le", "-ac", "1", "-acodec", "pcm_s16le", "-ar", "16000",
        "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    args = sys.argv[1:]
    retranscribe_low = "--retranscribe-low" in args
    only_slugs = {a for a in args if not a.startswith("--")} or None
    low_slugs: set[str] = set()
    existing_sections: dict[str, str] = {}
    if retranscribe_low and SUMMARY_PATH.exists():
        import re
        raw = SUMMARY_PATH.read_text(encoding="utf-8")
        for block in raw.strip().split("\n\n"):
            m = re.match(r"===\s*([^\s|]+)\s*\|.*segs=(\d+)", block)
            if m:
                slug_b, segs_b = m.group(1), int(m.group(2))
                existing_sections[slug_b] = block
                if segs_b < 12:
                    low_slugs.add(slug_b)
        print(f"Re-transcribing {len(low_slugs)} low-segment tracks without VAD: {sorted(low_slugs)}", flush=True)
        only_slugs = low_slugs

    print("Loading faster-whisper small (cpu/int8) ...", flush=True)
    model = WhisperModel("small", device="cpu", compute_type="int8")

    summary_map: dict[str, str] = dict(existing_sections)
    for idx, item in enumerate(manifest, 1):
        slug = item["slug"]
        if only_slugs and slug not in only_slugs:
            continue
        vp = SONGS_DIR / slug / "video.mp4"
        if not vp.exists():
            print(f"[{idx:2d}] [MISSING] {slug}", flush=True)
            continue
        dur = float(item["duration"])
        print(f"[{idx:2d}/{len(manifest)}] [WHISPER] {slug} ({dur:.1f}s) {'(no-VAD)' if retranscribe_low else ''}...", flush=True)
        audio = decode_audio_pcm(vp)
        # Auto-detect language for arriettys-song (might be EN or JA), JA for the rest
        lang_arg = None if slug == "arriettys-song" else "ja"
        if retranscribe_low:
            segments, info = model.transcribe(
                audio,
                language=lang_arg,
                word_timestamps=True,
                vad_filter=False,
                condition_on_previous_text=False,
                no_speech_threshold=0.85,
                beam_size=3,
            )
        else:
            segments, info = model.transcribe(
                audio,
                language=lang_arg,
                word_timestamps=True,
                vad_filter=True,
                beam_size=3,
            )
        words_out: list[list] = []
        seg_lines: list[str] = []
        for seg in segments:
            seg_text = (seg.text or "").strip()
            if seg_text:
                seg_lines.append(f"  [{seg.start:6.2f} - {seg.end:6.2f}] {seg_text}")
            if seg.words:
                for w in seg.words:
                    wt = (w.word or "").strip()
                    if wt:
                        words_out.append([wt, round(float(w.start), 3), round(float(w.end), 3)])

        cache_path = WHISPER_CACHE / f"{slug}.json"
        cache_path.write_text(json.dumps(words_out, ensure_ascii=False), encoding="utf-8")

        header = (
            f"=== {slug} | dur={dur:.2f}s | lang={info.language} "
            f"(p={info.language_probability:.2f}) | tokens={len(words_out)} | segs={len(seg_lines)} ==="
        )
        print(header, flush=True)
        block_lines = [header] + (seg_lines if seg_lines else ["  (NO SPEECH/VOCALS DETECTED)"])
        summary_map[slug] = "\n".join(block_lines)

        # Flush summary progressively in manifest order
        ordered = [summary_map[m["slug"]] for m in manifest if m["slug"] in summary_map]
        SUMMARY_PATH.write_text("\n\n".join(ordered) + "\n", encoding="utf-8")

    print(f"\nDONE! Wrote {SUMMARY_PATH}", flush=True)


if __name__ == "__main__":
    main()

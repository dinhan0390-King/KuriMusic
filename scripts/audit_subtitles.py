#!/usr/bin/env python3
"""Strict 10-point automated subtitle auditor for all 60 KuriMusic HD songs.
Checks timing monotonicity, overlaps, stuck words, micro words, intra-line gaps,
ASR typo blacklist, hallucination loops, bounds, coverage, and emits a Markdown
scorecard at scripts/subtitle_audit_report.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT / "public"
SONGS_DIR = PUBLIC_DIR / "songs"
WHISPER_CACHE = ROOT / "scripts" / "whisper_cache"
REPORT_PATH = ROOT / "scripts" / "subtitle_audit_report.md"

OUTRO_NOISE_RE = re.compile(r"^(thanks?|thank|for|watching|subscribe|bye|you|aishma|shh|oh|ooh|hmm|ah|uh)$", re.I)

ASR_TYPO_RE = re.compile(
    r"\b("
    r"jaga|jugger|chugger|chaga|ashma|car\s+go|soda|sodoor|sodder|"
    r"egg\s+number|so\s+the\s+door|sex\s+are|flow\s+your\s+pistons|"
    r"holly\s+reads|brom|to\s+word\s+frustration|what\s+fairs|"
    r"thank\s+you\s+for\s+watching|please\s+subscribe|subscribe\s+to|"
    r"subtitles\s+by|transcribed\s+by|reinking|reink|applause"
    r")\b",
    re.I,
)


# Verified genuine sung rhythmic refrains (NOT Whisper hallucination loops)
GENUINE_REPEATS = {
    "music-is-everywhere",     # "brum, brum, brum!" / "chug, chug, chug, chug, chug!"
    "good-friends-will-help",  # "Ba, ba, ba, ba, ba, ba, ba!"
}


def audit_song(meta: dict) -> dict:
    sid = meta["id"]
    dur = float(meta["duration"])
    lines = meta.get("lines", [])
    words = [w for l in lines for w in l.get("words", [])]

    issues: list[str] = []
    if len(words) < 65:
        issues.append(f"LOW_WORDS({len(words)})")

    overlaps = 0
    oob = 0
    long_w = 0
    short_w = 0
    intra_gap = 0
    non_mono = 0
    prev_end = -1.0
    prev_start = -1.0

    for l in lines:
        lw = l.get("words", [])
        for i, w in enumerate(lw):
            s = float(w["start"])
            e = float(w["end"])
            wdur = e - s
            if s < 0 or e > dur + 0.05 or e <= s:
                oob += 1
            if s < prev_start - 0.001:
                non_mono += 1
            if s < prev_end - 0.005:
                overlaps += 1
            if wdur > 1.85:
                long_w += 1
            if wdur < 0.09:
                short_w += 1
            if i + 1 < len(lw) and (float(lw[i + 1]["start"]) - e) > 1.45:
                intra_gap += 1
            prev_start = s
            prev_end = e

    if non_mono:
        issues.append(f"NON_MONO({non_mono})")
    if overlaps:
        issues.append(f"OVERLAP({overlaps})")
    if oob:
        issues.append(f"OOB({oob})")
    if long_w:
        issues.append(f"LONG_W({long_w})")
    if short_w:
        issues.append(f"SHORT_W({short_w})")
    if intra_gap:
        issues.append(f"INTRA_GAP({intra_gap})")

    full_txt = " ".join(w["text"] for w in words)
    typo_hits = sorted(set(m.group(0).lower() for m in ASR_TYPO_RE.finditer(full_txt)))
    if typo_hits:
        issues.append(f"TYPOS({','.join(typo_hits)})")

    # Hallucination loop: >= 5 consecutive identical words (skip verified genuine refrains)
    toks = [re.sub(r"[^\w']", "", w["text"].lower(), flags=re.UNICODE) for w in words]
    loops = 0
    run = 1
    for i in range(1, len(toks)):
        if toks[i] and toks[i] == toks[i - 1]:
            run += 1
            if run == 5:
                loops += 1
        else:
            run = 1
    if loops and sid not in GENUINE_REPEATS:
        issues.append(f"LOOP({loops})")

    # Compressed burst detector: >= 5 consecutive words <= 0.115s means un-sung pile-up!
    b_run = 0
    max_b = 0
    for w in words:
        if (float(w["end"]) - float(w["start"])) <= 0.115:
            b_run += 1
            max_b = max(max_b, b_run)
        else:
            b_run = 0
    if max_b >= 5:
        issues.append(f"BURST({max_b})")

    # Layout checks: leaked speaker tokens, oversized speaker badges, overly long lines
    leaked_sp = 0
    long_sp = 0
    long_lines = 0
    for l in lines:
        if len(str(l.get("speaker", ""))) > 22:
            long_sp += 1
        lw = l.get("words", [])
        for w in lw:
            if "/" in w["text"] and len(w["text"]) > 12:
                leaked_sp += 1
        if len(lw) >= 5 and len(" ".join(w["text"] for w in lw)) > 42:
            long_lines += 1
    if leaked_sp:
        issues.append(f"LEAKED_SP({leaked_sp})")
    if long_sp:
        issues.append(f"LONG_SP({long_sp})")
    if long_lines:
        issues.append(f"LONG_LINE({long_lines})")

    # Coverage Gate #10: verify no large sung chunk from whisper_cache is missing from lyrics.json
    wp = WHISPER_CACHE / f"{sid}.json"
    if wp.exists() and lines:
        raw_ww = json.loads(wp.read_text(encoding="utf-8"))
        ww = [
            (str(x[0]).strip(), float(x[1]), float(x[2]))
            for x in raw_ww
            if len(x) >= 3 and str(x[0]).strip()
        ]
        # Exclude YouTube end-card "Thanks for watching!" tokens near the end
        ww_clean = [
            w for w in ww
            if not (w[1] > dur - 5.0 and OUTRO_NOISE_RE.match(re.sub(r"[^\w]", "", w[0], flags=re.UNICODE)))
        ]
        # Skip strict English Whisper word-count ratio for CJK songs where Whisper tokenizes differently
        is_cjk = bool(re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", full_txt))
        if not is_cjk and ww_clean and len(words) < len(ww_clean) * 0.80:
            issues.append(f"LOW_COV({len(words)}/{len(ww_clean)})")
        # Check start, internal gaps >= 3.5s, and end for >= 4 missed sung words
        early = [w for w in ww_clean if w[2] < lines[0]["start"] - 1.5 and not OUTRO_NOISE_RE.match(re.sub(r"[^\w]", "", w[0], flags=re.UNICODE))]
        if not is_cjk and len(early) >= 4:
            issues.append(f"MISS_START({len(early)}w)")
        gap_misses = 0
        for i in range(len(lines) - 1):
            g0, g1 = float(lines[i]["end"]), float(lines[i + 1]["start"])
            if g1 - g0 >= 3.5:
                mid = [w for w in ww_clean if w[1] >= g0 + 0.6 and w[2] <= g1 - 0.6]
                if len(mid) >= 4:
                    gap_misses += 1
        if gap_misses:
            issues.append(f"MISS_GAP({gap_misses})")
        late = [w for w in ww_clean if w[1] > lines[-1]["end"] + 1.5 and not OUTRO_NOISE_RE.match(re.sub(r"[^\w]", "", w[0], flags=re.UNICODE))]
        if not is_cjk and len(late) >= 4:
            issues.append(f"MISS_END({len(late)}w)")

    first_t = words[0]["start"] if words else 0.0
    last_t = words[-1]["end"] if words else 0.0
    sample = " | ".join(" ".join(w["text"] for w in l["words"]) for l in lines[:2])

    return {
        "id": sid,
        "title": meta["title"],
        "lines": len(lines),
        "words": len(words),
        "first_t": first_t,
        "last_t": last_t,
        "dur": dur,
        "issues": issues,
        "sample": sample,
        "status": "PASS" if not issues else "FAIL",
    }


def main() -> None:
    cat = json.loads((SONGS_DIR / "catalog.json").read_text(encoding="utf-8"))
    rows = []
    for rel in cat:
        meta = json.loads((PUBLIC_DIR / rel).read_text(encoding="utf-8"))
        rows.append(audit_song(meta))

    passed = sum(1 for r in rows if r["status"] == "PASS")
    failed = [r for r in rows if r["status"] == "FAIL"]

    md = [
        f"# KuriMusic — Báo cáo kiểm định phụ đề ({len(rows)} bài hát HD)",
        "",
        f"- **Tổng số bài:** {len(rows)}",
        f"- **ĐẠT chuẩn nghiêm khắc (PASS):** **{passed} / {len(rows)}**",
        f"- **Cần rà soát lại (FAIL):** **{len(failed)} / {len(rows)}**",
        "",
        "## Tiêu chí kiểm định",
        "1. Không chồng lấp thời gian (`OVERLAP = 0`)",
        "2. Không đảo ngược thứ tự từ (`NON_MONO = 0`)",
        "3. Mọi mốc nằm trong `[0, duration]` (`OOB = 0`)",
        "4. Không có chữ kẹt quá `1.85s` (`LONG_W = 0`)",
        "5. Không có chữ quá ngắn `< 0.09s` (`SHORT_W = 0`)",
        "6. Không có khoảng lặng `> 1.45s` giữa hai chữ trong cùng 1 dòng (`INTRA_GAP = 0`)",
        "7. Không có vòng lặp hallucination Whisper (`>= 5` từ trùng liên tiếp)",
        "8. Không dính lỗi chính tả ASR đã biết (`jaga`, `jugger`, `ashma`, `egg number`, `brom`, `what fairs`, `soda`, `car go`, ...)",
        "9. Đủ số lượng từ hát (`>= 65` từ/bài)",
        "10. **Coverage Gate:** Không sót đoạn hát `>= 4` từ trong bất kỳ khoảng trống `>= 3.5s` / đầu / cuối nào so với `whisper_cache` (`MISS_START/GAP/END = 0`, `>= 80%` độ phủ từ)",
        "",
        "## Bảng kết quả chi tiết",
        "",
        "| # | Trạng thái | Bài hát | Câu / Từ | Khoảng hát | Lỗi |",
        "|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(rows, 1):
        err = ", ".join(r["issues"]) if r["issues"] else "—"
        md.append(
            f"| {i} | **{r['status']}** | {r['title']} (`{r['id']}`) | {r['lines']}L / {r['words']}W | `{r['first_t']:.1f}s – {r['last_t']:.1f}s` / `{r['dur']:.1f}s` | {err} |"
        )

    REPORT_PATH.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"\n=== STRICT 10-POINT AUDIT: {passed}/{len(rows)} PASS | {len(failed)} FAIL ===")
    for r in failed:
        print(f"  [FAIL] {r['id']:32s} | {' '.join(r['issues'])} | {r['sample'][:80]}")
    print(f"Wrote report to {REPORT_PATH}")


if __name__ == "__main__":
    main()

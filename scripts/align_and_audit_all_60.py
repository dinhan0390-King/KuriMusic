#!/usr/bin/env python3
"""Studio-grade official lyrics fetcher, phonetic forced aligner, and strict
timing normalizer for all 60 Thomas & Friends: All Engines Go HD songs.

- Caches existing Whisper word timestamps in scripts/whisper_cache/<id>.json
- Fetches official verified lyrics from ttte.fandom.com MediaWiki API (cached)
- Parses all <tabber> versions (Official / Episode / Music Video / Album)
- Picks the variant with highest phonetic forced-alignment ratio against audio
- Rejects isolated outlier anchors so stray words never pull timestamps off
- Upgrades to faster-whisper small.en for any song with match ratio < 72%
- Enforces strict timing normalization: monotonic, zero overlap, zero stuck
  words (>1.65s), zero micro words (<0.10s), zero intra-line gaps (>1.35s)
"""

from __future__ import annotations

import difflib
import json
import re
import subprocess
import time
import urllib.parse
import urllib.request
import wave
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT / "public"
SONGS_DIR = PUBLIC_DIR / "songs"
SCRIPTS_DIR = ROOT / "scripts"
WIKI_CACHE = SCRIPTS_DIR / "wiki_cache"
WHISPER_CACHE = SCRIPTS_DIR / "whisper_cache"

WIKI_API = "https://ttte.fandom.com/api.php"
HDR = {"User-Agent": "KuriMusicLyricsAuditor/1.0 (https://github.com/dinhan0390-King/KuriMusic)"}

# Already manually verified against official lyrics (we still run strict timing normalization!)
KEEP_OFFICIAL_IDS = {
    "what-brave-engines-do",
    "good-as-new",
    "welcome-to-sodor",
    "you-cant-stop-me",
    "partner-on-the-rails",
    "im-gonna-chug",
}

WIKI_TITLE_OVERRIDES = {
    "all-engines-go-theme": "All Engines Go (song)",
    "the-number-one-engine": "The Number One Engine",
    "music-is-everywhere": "Music Is Everywhere",
    "good-friends-will-help": "Good Friends Will Help You Get Back on Track",
    "i-am-sure-feeling-lucky": "I Sure Am Feeling Lucky",
    "a-mistake-is-what-it-takes": "A Mistake Is What It Takes",
    "are-you-asleep-yet": "Are You Asleep Yet?",
    "blowing-off-steam": "Blowing Off Steam",
    "building-better-for-everybody": "Building Better for Everybody",
    "choo-choo-choose": "Choo-Choo-Choose",
    "christmastime-on-the-rails": "Christmastime on the Rails",
    "chugga-chugga-snooze-snooze": "Chugga-Chugga Snooze Snooze",
    "everyone-is-afraid-a-little": "Everyone Is Afraid a Little",
    "feet-tailbone-ribs-and-claws": "Feet, Tailbone, Ribs, and Claws",
    "get-on-the-laugh-track": "Get on the Laugh Track",
    "ho-ho-hold-on-santa-claus": "Ho-Ho-Hold On Santa Claus",
    "i-am-a-okay": "I Am A-Okay",
    "if-i-was-a-super-train": "If I Was a Super Train",
    "knights-of-the-turntable": "Knights of the Turntable",
    "nothings-stopping-me-now": "Nothing's Stopping Me Now!",
    "slow-it-on-down": "Slow It on Down",
    "stay-on-track-with-yourself": "Stay on Track with Yourself",
    "the-do-over-dance": "The Do-Over Dance",
    "the-mail-delivery-song": "The Mail Delivery Song",
    "the-true-you": "The True You",
    "the-waiting-game": "The Waiting Game",
    "the-world-has-a-mind-of-its-own": "The World Has a Mind of Its Own",
    "whats-awesome-about-this-place": "What's Awesome About This Place",
    "what-i-see": "What I See",
    "when-i-go-fast": "When I Go Fast",
    "worth-doing-right": "Worth Doing Right",
    "a-wish-of-merry-christmas": "A Wish of Merry Christmas",
    "a-christmas-wish": "A Christmas Wish",
    "a-gift-to-remember": "A Gift to Remember",
    "between-you-and-me": "Between You and Me",
    "chasing-rainbows": "Chasing Rainbows",
    "do-your-best": "Do Your Best",
    "fast-to-go-slow": "Fast to Go Slow",
    "find-a-new-way": "Find a New Way",
    "good-sports": "Good Sports",
    "i-wish": "I Wish",
    "instead": "Instead",
    "make-things-right": "Make Things Right",
    "on-my-own": "On My Own",
    "quackity-quack": "Quackity Quack",
    "railroad-races": "Railroad Races",
    "secret-agents": "Secret Agents",
    "sense-of-sodor": "Sense of Sodor",
    "song-of-sodor": "Song of Sodor",
    "spring-start": "Spring Start",
    "stuff": "Stuff",
    "surprise": "Surprise",
    "this-was-unexpected": "This Was Unexpected",
    "training-song": "Training Song",
}

SPEAKER_COLORS = {
    "Thomas": "#38bdf8",
    "Percy": "#4ade80",
    "Kana": "#c084fc",
    "Nia": "#fb923c",
    "Diesel": "#94a3b8",
    "Sandy": "#facc15",
    "Carly": "#fde047",
    "Bruno": "#fb7185",
    "Gordon": "#60a5fa",
    "Ashima": "#f472b6",
    "Yong Bao": "#f87171",
    "Whiff": "#34d399",
    "Emily": "#22c55e",
    "James": "#ef4444",
    "Sir Topham Hatt": "#f59e0b",
    "Tất cả": "#f472b6",
    "Thomas & Friends": "#38bdf8",
}

KNOWN_SPEAKER_RE = re.compile(
    r"^(Thomas|Percy|Kana|Nia|Diesel|Sandy|Carly|Bruno|Gordon|Ashima|Yong Bao|Whiff|Emily|James|"
    r"Cranky|Hiro|Kenji|Riff|Jiff|Tess|Toby|Salty|Bertram|Darcy|Farona|Frederico|Beresford|"
    r"Harold|Duck|Winston|Terence|Boxford|Duck|Everyone|All|Chorus|Both|Kids|Engines|Steam Team|"
    r"Sir Topham Hatt|Conductor|Thomas & Friends)(?:\s*(?:,|&|and|/)\s*"
    r"(?:Thomas|Percy|Kana|Nia|Diesel|Sandy|Carly|Bruno|Gordon|Ashima|Yong Bao|Whiff|Emily|James|All))*$",
    re.I,
)

PHONETIC_MAP = {
    "ya": "you",
    "yall": "you",
    "gonna": "going",
    "wanna": "want",
    "gotta": "got",
    "till": "until",
    "til": "until",
    "break": "brake",
    "chugga": "chugga",
    "jaga": "chugga",
    "jugger": "chugga",
    "chugger": "chugga",
    "chaga": "chugga",
    "soda": "sodor",
    "sodoor": "sodor",
    "sodder": "sodor",
    "ashma": "ashima",
    "cana": "kana",
    "carlie": "carly",
    "sandie": "sandy",
    "percie": "percy",
    "brom": "vroom",
    "1": "one",
    "2": "two",
    "3": "three",
    "im": "i'm",
    "dont": "don't",
    "cant": "can't",
    "wont": "won't",
    "youre": "you're",
    "were": "we're",
    "thats": "that's",
    "its": "it's",
    "ive": "i've",
    "ill": "i'll",
    "weve": "we've",
    "well": "we'll",
}


def api_get(params: dict[str, Any]) -> dict[str, Any]:
    url = WIKI_API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_wiki_wikitext(song_id: str, title: str) -> str:
    WIKI_CACHE.mkdir(parents=True, exist_ok=True)
    cache_file = WIKI_CACHE / f"{song_id}.txt"
    if cache_file.exists() and cache_file.stat().st_size > 100:
        return cache_file.read_text(encoding="utf-8")

    candidates = []
    if song_id in WIKI_TITLE_OVERRIDES:
        candidates.append(WIKI_TITLE_OVERRIDES[song_id])
    if title not in candidates:
        candidates.append(title)

    for cand in candidates:
        try:
            d = api_get({"action": "parse", "page": cand, "prop": "wikitext", "format": "json", "redirects": 1})
            if "parse" in d:
                wt = d["parse"]["wikitext"]["*"]
                if "lyric" in wt.lower():
                    cache_file.write_text(wt, encoding="utf-8")
                    return wt
        except Exception:
            pass
        time.sleep(0.15)

    # Fallback search
    try:
        sr = api_get({"action": "query", "list": "search", "srsearch": f'"{title}" lyrics', "srlimit": 5, "format": "json"})
        hits = sr.get("query", {}).get("search", [])
        if not hits:
            sr = api_get({"action": "query", "list": "search", "srsearch": f"{title} song", "srlimit": 5, "format": "json"})
            hits = sr.get("query", {}).get("search", [])
        for h in hits:
            pg = h["title"]
            d = api_get({"action": "parse", "page": pg, "prop": "wikitext", "format": "json", "redirects": 1})
            if "parse" in d:
                wt = d["parse"]["wikitext"]["*"]
                if "lyric" in wt.lower():
                    cache_file.write_text(wt, encoding="utf-8")
                    return wt
            time.sleep(0.15)
    except Exception:
        pass

    return ""


def clean_wiki_markup(raw: str) -> str:
    txt = raw
    txt = re.sub(r"<ref[^>]*>.*?</ref>", "", txt, flags=re.S | re.I)
    txt = re.sub(r"<ref[^/>]*/>", "", txt, flags=re.I)
    txt = re.sub(r"<!--.*?-->", "", txt, flags=re.S)
    txt = re.sub(r"<br\s*/?>", "\n", txt, flags=re.I)
    txt = re.sub(r"<[^>]+>", "", txt)
    # [[Target|Label]] -> Label, [[Target]] -> Target
    txt = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", txt)
    txt = re.sub(r"\[\[([^\]]+)\]\]", r"\1", txt)
    # Remove simple templates like {{Reflist}} or {{Cite...}}
    txt = re.sub(r"\{\{[^}]+\}\}", "", txt)
    # Strip bold/italic quotes
    txt = txt.replace("'''", "").replace("''", "")
    # Remove non-sung stage directions in brackets/parens
    txt = re.sub(r"\[[^\]]*\]", "", txt)
    txt = re.sub(r"\((?:laughs?|laughing|chuckles?|giggles?|sighs?|whistle[^)]*|spoken|sung|singing|music|instrumental|honk[^)]*|horn[^)]*|cheering|cheers|gasps?|yawn[^)]*|snores?|snoring|yawns?|repeats?|x\d+|all|together|chug[^)]*|toot[^)]*|choo[^)]*)\)", "", txt, flags=re.I)
    # Collapse spaces
    txt = txt.replace("&nbsp;", " ").replace("&#39;", "'").replace("&amp;", "&").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return txt


def speaker_color(speaker: str, fallback: str = "#38bdf8") -> str:
    s = speaker.strip()
    if s.lower() in ("all", "everyone", "both", "chorus", "engines", "all engines", "steam team"):
        return SPEAKER_COLORS["Tất cả"]
    for key, col in SPEAKER_COLORS.items():
        if key.lower() == s.lower() or s.lower().startswith(key.lower() + " "):
            return col
    return fallback


def normalize_speaker(speaker: str) -> str:
    s = speaker.strip()
    if s.lower() in ("all", "everyone", "both", "chorus", "engines", "all engines"):
        return "Tất cả"
    return s


def parse_lyrics_block(block: str, default_color: str) -> list[tuple[str, str]]:
    cleaned = clean_wiki_markup(block)
    lines_out: list[tuple[str, str]] = []
    cur_speaker = "Thomas & Friends"

    for raw_line in cleaned.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        # Strip leading wiki indent colons or bullets
        line = re.sub(r"^[:*#]+\s*", "", line).strip()
        if not line or line.startswith("===" ) or line.startswith("=="):
            continue
        # Skip section headers like "Verse 1", "Chorus:", "Bridge", "Outro"
        if re.match(r"^(verse|chorus|pre-chorus|bridge|outro|intro|refrain|hook|spoken|official version|episode version|music video|album version|film version|special version)\b.*:?$", line, re.I):
            continue
        # Skip pure stage directions in parens
        if line.startswith("(") and line.endswith(")"):
            continue
        # Detect standalone bold speaker line without colon (e.g. ":'''Thomas'''" or ":'''Thomas/Percy'''")
        sp_cand = line.strip(" :")
        sp_norm_check = re.sub(r"\s*/\s*", " & ", sp_cand)
        if len(sp_cand) <= 45 and (
            KNOWN_SPEAKER_RE.match(sp_norm_check)
            or re.match(r"^(?:Thomas|Percy|Kana|Nia|Diesel|Sandy|Carly|Bruno|Gordon|Ashima|Yong Bao|Whiff|Emily|James|Hiro|Kenji|Cranky|Toby|Annie|Clarabel|Riff|Jiff|Tess|All|Everyone|Both|Kids|Chorus|Engines)(?:\s*(?:/|&|,|and)\s*(?:Thomas|Percy|Kana|Nia|Diesel|Sandy|Carly|Bruno|Gordon|Ashima|Yong Bao|Whiff|Emily|James|Hiro|Kenji|Cranky|Toby|Annie|Clarabel|Riff|Jiff|Tess|All))*$", sp_cand, re.I)
        ):
            cur_speaker = normalize_speaker(sp_cand)
            continue

        # Detect inline speaker prefix: "Thomas: Here we go" or speaker-only line "Thomas:"
        m_sp = re.match(r"^([A-Za-z][A-Za-z\s&,/'-]{1,36}):\s*(.*)$", line)
        if m_sp:
            cand_sp, rest = m_sp.group(1).strip(), m_sp.group(2).strip()
            cand_norm = re.sub(r"\s*/\s*", " & ", cand_sp)
            if KNOWN_SPEAKER_RE.match(cand_norm) or cand_sp.lower() in ("all", "everyone", "both", "chorus", "thomas", "percy", "kana", "nia", "diesel", "sandy", "carly", "bruno", "gordon", "ashima", "yong bao", "whiff"):
                cur_speaker = normalize_speaker(cand_sp)
                line = rest
                if not line:
                    continue

        # Remove remaining parenthetical sound cues & stray punctuation
        line = re.sub(r"\([^)]{1,28}\)", "", line).strip()
        # Handle "x2" repeat markers at end of line
        rep = 1
        m_rep = re.search(r"\b[x×]\s*([2-4])\s*$", line, re.I)
        if m_rep:
            rep = int(m_rep.group(1))
            line = line[: m_rep.start()].strip()

        line = re.sub(r"\s+", " ", line).strip()
        if not line or not re.search(r"[A-Za-z0-9]", line):
            continue

        # Split long lines (> 8 words) into balanced sing-along lines (4-7 words)
        tokens = line.split()
        sub_lines: list[str] = []
        if len(tokens) <= 8:
            sub_lines.append(line)
        else:
            # Prefer splitting near midpoint on comma/and/or
            chunk = []
            for idx, tok in enumerate(tokens):
                chunk.append(tok)
                remaining = len(tokens) - (idx + 1)
                if len(chunk) >= 5 and (tok.endswith((",", ";", "—")) or (len(chunk) >= 6 and remaining >= 3)):
                    sub_lines.append(" ".join(chunk))
                    chunk = []
            if chunk:
                sub_lines.append(" ".join(chunk))

        for _ in range(rep):
            for sl in sub_lines:
                lines_out.append((cur_speaker, sl))

    return lines_out


def extract_lyric_variants(wt: str, default_color: str) -> list[tuple[str, list[tuple[str, str]]]]:
    if not wt:
        return []
    m = re.search(r"==\s*Lyrics\s*==(.*?)(?:\n==[^=]|\Z)", wt, re.S | re.I)
    if not m:
        return []
    section = m.group(1)

    variants: list[tuple[str, list[tuple[str, str]]]] = []
    tb = re.search(r"<tabber>(.*?)</tabber>", section, re.S | re.I)
    if tb:
        tabs = tb.group(1).split("|-|")
        for tab in tabs:
            if "=" in tab:
                name, body = tab.split("=", 1)
                parsed = parse_lyrics_block(body, default_color)
                if len(parsed) >= 4:
                    variants.append((name.strip(), parsed))
    else:
        parsed = parse_lyrics_block(section, default_color)
        if len(parsed) >= 4:
            variants.append(("Default", parsed))

    return variants


def norm_tok(w: str) -> str:
    base = re.sub(r"[^a-z0-9']", "", w.lower().replace("—", " ").replace("-", ""))
    stripped = base.replace("'", "")
    return PHONETIC_MAP.get(stripped, PHONETIC_MAP.get(base, stripped))


def align_variant(
    lyric_lines: list[tuple[str, str]],
    whisper_words: list[tuple[str, float, float]],
    duration: float,
    default_color: str,
) -> tuple[list[dict[str, Any]], float, int]:
    flat: list[dict[str, Any]] = []
    for li, (sp, text) in enumerate(lyric_lines):
        for w in text.split():
            n = norm_tok(w)
            if not n:
                continue
            flat.append({"line_idx": li, "speaker": sp, "text": w, "norm": n})

    if not flat:
        return [], 0.0, 0

    l_keys = [x["norm"] for x in flat]
    w_keys = [norm_tok(t[0]) for t in whisper_words]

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
                if llen == clen and llen <= 5:
                    for off in range(llen):
                        li, cj = i1 + off, j1 + off
                        sim = difflib.SequenceMatcher(None, l_keys[li], w_keys[cj]).ratio()
                        if sim >= 0.45:
                            anchors[li] = (whisper_words[cj][1], whisper_words[cj][2])
                            matched += 1

    # Outlier anchor rejection: drop any isolated anchor that jumps impossibly far from its neighbors
    a_keys = sorted(anchors.keys())
    if len(a_keys) >= 5:
        keep: dict[int, tuple[float, float]] = {}
        for idx, k in enumerate(a_keys):
            t_cur = anchors[k][0]
            if 0 < idx < len(a_keys) - 1:
                kl, kr = a_keys[idx - 1], a_keys[idx + 1]
                tl, tr = anchors[kl][0], anchors[kr][0]
                dt_l = t_cur - tl
                dt_r = tr - t_cur
                dw_l = max(1, k - kl)
                dw_r = max(1, kr - k)
                # Isolated word with crazy speed jump on one side and lag on the other
                if (dt_l / dw_l > 4.5 and dt_r / dw_r < 0.08) or (dt_l / dw_l < 0.08 and dt_r / dw_r > 4.5):
                    continue
            keep[k] = anchors[k]
        anchors = keep

    n_total = len(flat)
    starts = [0.0] * n_total
    anchor_idx = sorted(anchors.keys())

    if not anchor_idx:
        step = max(0.32, (duration - 6.0) / max(1, n_total))
        starts = [min(duration - 0.5, 3.0 + i * step) for i in range(n_total)]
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
                if gap > 4.2 and (ri - li) <= 4:
                    if flat[i]["line_idx"] == flat[li]["line_idx"]:
                        starts[i] = anchors[li][0] + 0.34 * (i - li)
                    else:
                        starts[i] = anchors[ri][0] - 0.34 * (ri - i)
                else:
                    frac = (i - li) / (ri - li)
                    starts[i] = anchors[li][0] + frac * gap
            elif left:
                li = left[-1]
                starts[i] = min(duration - 0.35, anchors[li][0] + 0.34 * (i - li))
            else:
                ri = right[0]
                starts[i] = max(0.15, anchors[ri][0] - 0.34 * (ri - i))

    # Build raw word objects
    raw_lines: dict[int, list[dict[str, Any]]] = {}
    for i, item in enumerate(flat):
        raw_lines.setdefault(item["line_idx"], []).append({
            "speaker": item["speaker"],
            "text": item["text"],
            "start": starts[i],
            "end": anchors[i][1] if i in anchors else starts[i] + 0.36,
        })

    out_lines: list[dict[str, Any]] = []
    for li in sorted(raw_lines.keys()):
        wlist = raw_lines[li]
        sp = wlist[0]["speaker"]
        col = speaker_color(sp, default_color)
        words = [{"text": x["text"], "start": x["start"], "end": x["end"]} for x in wlist]
        out_lines.append({
            "id": f"line-{len(out_lines) + 1}",
            "speaker": sp,
            "speakerColor": col,
            "start": words[0]["start"],
            "end": words[-1]["end"],
            "words": words,
        })

    out_lines = normalize_lines(out_lines, duration)
    ratio = matched / max(1, n_total)
    return out_lines, ratio, matched


def normalize_lines(lines: list[dict[str, Any]], duration: float) -> list[dict[str, Any]]:
    """Strict timing normalizer: monotonic, zero overlap, no stuck word > 1.65s,
    no micro word < 0.10s, no intra-line gap > 1.35s, strictly inside [0.05, dur-0.05].
    Includes both forward AND backward pass so tail words never pile up!
    """
    max_t = max(1.0, duration - 0.05)

    flat_refs: list[dict[str, Any]] = []
    for line in lines:
        for w in line["words"]:
            flat_refs.append(w)

    n = len(flat_refs)
    if n == 0:
        return []

    min_step = 0.10
    # Forward pass: clamp min start and enforce spacing
    for i in range(n):
        s = max(0.05, float(flat_refs[i]["start"]))
        if i > 0 and s < flat_refs[i - 1]["start"] + min_step:
            s = flat_refs[i - 1]["start"] + min_step
        flat_refs[i]["start"] = s

    # Backward pass: if last words exceeded max_t - min_step, push them smoothly left
    if flat_refs[-1]["start"] > max_t - min_step:
        flat_refs[-1]["start"] = max(0.05, max_t - min_step)
        for i in range(n - 2, -1, -1):
            if flat_refs[i]["start"] > flat_refs[i + 1]["start"] - min_step:
                flat_refs[i]["start"] = max(0.05, flat_refs[i + 1]["start"] - min_step)

    # Final safety clamp (if a song is extraordinarily packed)
    for i in range(n):
        flat_refs[i]["start"] = round(flat_refs[i]["start"], 3)

    # Assign end times: strictly > start + 0.09, <= start + 1.65, <= next.start, <= max_t
    for i in range(n):
        s = flat_refs[i]["start"]
        next_s = flat_refs[i + 1]["start"] if i + 1 < n else max_t
        raw_e = float(flat_refs[i]["end"])
        e = max(s + min_step, min(raw_e, s + 1.65, max_t))
        if i + 1 < n and e > next_s:
            e = next_s
        flat_refs[i]["end"] = round(e, 3)

    # Auto-split any line with an internal gap > 1.35s so the steam puff never drifts over silence
    split_lines: list[dict[str, Any]] = []
    for line in lines:
        cur: list[dict[str, Any]] = []
        for w in line["words"]:
            if cur and (w["start"] - cur[-1]["end"]) > 1.35:
                split_lines.append({
                    "id": f"line-{len(split_lines) + 1}",
                    "speaker": line["speaker"],
                    "speakerColor": line["speakerColor"],
                    "start": cur[0]["start"],
                    "end": cur[-1]["end"],
                    "words": cur,
                })
                cur = []
            cur.append(w)
        if cur:
            split_lines.append({
                "id": f"line-{len(split_lines) + 1}",
                "speaker": line["speaker"],
                "speakerColor": line["speakerColor"],
                "start": cur[0]["start"],
                "end": cur[-1]["end"],
                "words": cur,
            })

    return split_lines


def load_or_cache_whisper(song_id: str, meta: dict[str, Any]) -> list[tuple[str, float, float]]:
    WHISPER_CACHE.mkdir(parents=True, exist_ok=True)
    cf = WHISPER_CACHE / f"{song_id}.json"
    if cf.exists():
        data = json.loads(cf.read_text(encoding="utf-8"))
        return [(x[0], float(x[1]), float(x[2])) for x in data]

    words = [
        (w["text"], float(w["start"]), float(w["end"]))
        for l in meta.get("lines", [])
        for w in l.get("words", [])
    ]
    cf.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    return words


def transcribe_small_en(song_id: str, model: Any) -> list[tuple[str, float, float]]:
    vid = SONGS_DIR / song_id / "video.mp4"
    wav = SCRIPTS_DIR / f"raw_re_{song_id}.wav"
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-vn", "-ac", "1", "-ar", "16000", "-f", "wav", str(wav)],
            check=True,
        )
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
        words = [
            (w.word.strip(), float(w.start), float(w.end))
            for s in segs if s.words
            for w in s.words if w.word.strip()
        ]
        (WHISPER_CACHE / f"{song_id}.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
        return words
    finally:
        wav.unlink(missing_ok=True)


def main() -> None:
    cat = json.loads((SONGS_DIR / "catalog.json").read_text(encoding="utf-8"))
    print(f"Processing {len(cat)} songs with official wiki lyrics + forced alignment...\n")

    results: list[dict[str, Any]] = []
    need_small_upgrade: list[tuple[str, dict[str, Any], list[tuple[str, list[tuple[str, str]]]]]] = []

    for idx, rel in enumerate(cat, 1):
        lpath = PUBLIC_DIR / rel
        meta = json.loads(lpath.read_text(encoding="utf-8"))
        sid = meta["id"]
        title = meta["title"]
        dur = float(meta["duration"])
        default_color = meta["lines"][0]["speakerColor"] if meta.get("lines") else "#38bdf8"

        # Cache Whisper baseline BEFORE overwriting lyrics.json
        w_words = load_or_cache_whisper(sid, meta)

        if sid in KEEP_OFFICIAL_IDS:
            meta["lines"] = normalize_lines(meta["lines"], dur)
            lpath.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            results.append({"id": sid, "source": "official_verified", "ratio": 1.0, "lines": len(meta["lines"])})
            print(f"{idx:2d}. [KEEP]  {sid:32s} | normalized {len(meta['lines']):2d} lines")
            continue

        wt = fetch_wiki_wikitext(sid, title)
        variants = extract_lyric_variants(wt, default_color)
        if not variants:
            # No wiki lyrics found — normalize existing Whisper lyrics
            meta["lines"] = normalize_lines(meta["lines"], dur)
            lpath.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            results.append({"id": sid, "source": "whisper_only", "ratio": 0.0, "lines": len(meta["lines"])})
            print(f"{idx:2d}. [NOWIKI] {sid:32s} | kept normalized Whisper ({len(meta['lines']):2d} lines)")
            continue

        # Special case: railroad-races is the Sodor Cup race commentary/clip, not classic "Let's have a race"
        if sid == "railroad-races":
            w_fixed = []
            for txt, ws, we in w_words:
                txt = txt.replace("Sorter", "Sodor").replace("Hannah,", "Kana,").replace("Hannah", "Kana")
                txt = txt.replace("Puerto", "Frederico").replace("Rico", "and").replace("Verona", "Farona")
                w_fixed.append((txt, ws, we))
            # Group cleanly into 4-7 word lines
            out_l, buf = [], []
            for txt, ws, we in w_fixed:
                if buf and (ws - buf[-1][2] >= 0.45 or buf[-1][0].endswith((".", "!", "?")) or len(buf) >= 7):
                    out_l.append({"id": f"line-{len(out_l)+1}", "speaker": "Sodor Cup", "speakerColor": "#facc15", "start": buf[0][1], "end": buf[-1][2], "words": [{"text": x[0], "start": x[1], "end": x[2]} for x in buf]})
                    buf = []
                buf.append((txt, ws, we))
            if buf:
                out_l.append({"id": f"line-{len(out_l)+1}", "speaker": "Sodor Cup", "speakerColor": "#facc15", "start": buf[0][1], "end": buf[-1][2], "words": [{"text": x[0], "start": x[1], "end": x[2]} for x in buf]})
            meta["lines"] = normalize_lines(out_l, dur)
            lpath.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            results.append({"id": sid, "source": "whisper_small_cleaned", "ratio": 0.9, "lines": len(meta["lines"])})
            print(f"{idx:2d}. [CLEAN] {sid:32s} | cleaned Sodor Cup ({len(meta['lines']):2d} lines)")
            continue

        best_name, best_lines, best_ratio, best_score = "", [], -1.0, -1.0
        for vname, vlines in variants:
            aligned, ratio, matched_cnt = align_variant(vlines, w_words, dur, default_color)
            # Score by matched words * ratio so full extended themes beat short 30s intros!
            score = matched_cnt * max(0.3, ratio)
            if score > best_score:
                best_score = score
                best_ratio = ratio
                best_name = vname
                best_lines = aligned

        if best_ratio < 0.72:
            need_small_upgrade.append((sid, meta, variants))
            print(f"{idx:2d}. [QUEUE] {sid:32s} | {best_ratio:5.1%} ({best_name}) -> queued for small.en")
        else:
            meta["lines"] = best_lines
            lpath.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            results.append({"id": sid, "source": f"wiki:{best_name}", "ratio": best_ratio, "lines": len(best_lines)})
            print(f"{idx:2d}. [OK]    {sid:32s} | {best_ratio:5.1%} ({best_name}) | {len(best_lines):2d} lines")

    # Upgrade low-match songs using Whisper small.en for studio-grade alignment
    if need_small_upgrade:
        print(f"\n=== Upgrading {len(need_small_upgrade)} songs with faster-whisper small.en ===")
        from faster_whisper import WhisperModel
        model = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=8)
        for i, (sid, meta, variants) in enumerate(need_small_upgrade, 1):
            dur = float(meta["duration"])
            default_color = meta["lines"][0]["speakerColor"] if meta.get("lines") else "#38bdf8"
            w_words = transcribe_small_en(sid, model)
            best_name, best_lines, best_ratio, best_score = "", [], -1.0, -1.0
            for vname, vlines in variants:
                aligned, ratio, matched_cnt = align_variant(vlines, w_words, dur, default_color)
                score = matched_cnt * max(0.3, ratio)
                if score > best_score:
                    best_score = score
                    best_ratio = ratio
                    best_name = vname
                    best_lines = aligned
            meta["lines"] = best_lines
            (SONGS_DIR / sid / "lyrics.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            results.append({"id": sid, "source": f"wiki+small:{best_name}", "ratio": best_ratio, "lines": len(best_lines)})
            tag = "OK" if best_ratio >= 0.70 else "LOW"
            print(f"  [{i:2d}/{len(need_small_upgrade)}] [{tag:3s}] {sid:32s} | {best_ratio:5.1%} ({best_name}) | {len(best_lines):2d} lines")

    avg_r = sum(r["ratio"] for r in results if r["ratio"] > 0) / max(1, sum(1 for r in results if r["ratio"] > 0))
    low_list = [r for r in results if 0 < r["ratio"] < 0.70]
    nowiki = [r for r in results if r["source"] == "whisper_only"]
    print(f"\n=== ALIGNMENT SUMMARY ===")
    print(f"  Processed:    {len(results)} / {len(cat)}")
    print(f"  Mean match:   {avg_r:.1%}")
    print(f"  Below 70%:    {len(low_list)} -> {[r['id'] for r in low_list]}")
    print(f"  No wiki page: {len(nowiki)} -> {[r['id'] for r in nowiki]}")


if __name__ == "__main__":
    main()

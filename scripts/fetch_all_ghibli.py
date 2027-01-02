#!/usr/bin/env python3
"""Download, encode to crisp 1280x720 HD MP4, and extract posters for all
27 verified Studio Ghibli vocal candidates from Megumi Watada's official cover channel.
Also enforces the APK size budget (<= 550 MB for new MP4s so total stays <= 1,850 MB).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SONGS_DIR = ROOT / "public" / "songs"
EXISTING_BUDGET_MB = 1216.0
MAX_NEW_MB = 550.0  # Keeps total <= ~1,766 MB (comfortably under 2.0 GiB GitHub Release limit)

CANDIDATES: list[tuple[str, str, str]] = [
    ("itsumo-nando-demo", "L4hIkYALl-c", "いつも何度でも (Always With Me)"),
    ("rouge-no-dengon", "geEIR1bEl5M", "ルージュの伝言 (Rouge no Dengon)"),
    ("yasashisa-ni-tsutsumareta-nara", "qJxldz1BsV4", "やさしさに包まれたなら (Kiki's Delivery Service)"),
    ("kaze-ni-naru", "WFmhRRqiPjg", "風になる (Become the Wind)"),
    ("maigo", "zXOOdjorXRs", "まいご (Lost Child — Totoro)"),
    ("nekobus", "YXnroBKw9Tc", "ねこバス (Catbus — Totoro)"),
    ("kaze-no-toorimichi", "o6jSNcQuju0", "風のとおり道 (Path of the Wind — Totoro)"),
    ("sekai-no-yakusoku", "SHnfKY0etV4", "世界の約束 (Promise of the World)"),
    ("mononoke-hime", "3BZ45BDRbnY", "もののけ姫 (Princess Mononoke)"),
    ("inochi-no-namae", "GOu3MRO7teo", "いのちの名前 (Name of Life)"),
    ("arriettys-song", "jEQmama4Lfg", "アリエッティズ・ソング (Arrietty's Song)"),
    ("kaze-no-tani-no-nausicaa", "dQecAAfdB1o", "風の谷のナウシカ (Nausicaä)"),
    ("himawari-no-ie-no-rondo", "dTxvEeNS6N8", "ひまわりの家の輪舞曲 (Ponyo)"),
    ("meguru-kisetsu", "j-OhIduoHm0", "めぐる季節 (Changing Seasons — Kiki)"),
    ("watashi-no-kokoro", "24r7QStteAo", "わたしのこころ (My Heart — Kiki)"),
    ("mahou-no-nukumori", "7z6iAcv4VYU", "魔法のぬくもり (Warmth of Magic — Kiki)"),
    ("asagohan-no-uta", "ut2WqVtTZzY", "朝ごはんの歌 (Breakfast Song — Poppy Hill)"),
    ("sayonara-no-natsu", "kiD8yu4KWqM", "さよならの夏 (Summer of Farewells)"),
    ("haru-no-kaze", "WidWut8wUOc", "春の風 (Spring Wind — Poppy Hill)"),
    ("teru-no-uta", "aU-qc7ZSdx4", "テルーの唄 (Therru's Song — Earthsea)"),
    ("toki-no-uta", "iy77r3nP65k", "時の歌 (Song of Time — Earthsea)"),
    ("hikoukigumo", "G0AZTd3rJ7E", "ひこうき雲 (Vapor Trail — The Wind Rises)"),
    ("inochi-no-kioku", "JXh-rQ4c2bA", "いのちの記憶 (Memory of Life — Kaguya)"),
    ("toki-ni-wa-mukashi-no-hanashi-wo", "Wd2QY0Rusm4", "時には昔の話を (Porco Rosso)"),
    ("ai-wa-hana-kimi-wa-sono-tane", "IV41xs-d6LU", "愛は花、君はその種子 (Only Yesterday)"),
    ("chikyuugi", "0KEFIFQsBYQ", "地球儀 (Spinning Globe)"),
    ("futatabi", "0r6z1dsBpCk", "ふたたび (Reprise — Spirited Away)"),
]


def ffprobe_info(path: Path) -> tuple[int, int, float]:
    r = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-show_entries", "format=duration",
            "-of", "json", str(path),
        ],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(r.stdout)
    st = data["streams"][0]
    dur = float(data["format"]["duration"])
    return int(st["width"]), int(st["height"]), dur


def encode_720p(src: Path, dst: Path, crf: int = 24) -> None:
    tmp_out = dst.with_suffix(".tmp.mp4")
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src),
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
        "-r", "24",
        "-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ac", "2",
        "-movflags", "+faststart",
        str(tmp_out),
    ]
    subprocess.run(cmd, check=True)
    tmp_out.replace(dst)


def extract_poster(video: Path, poster: Path, dur: float) -> None:
    ts = max(1.0, min(dur - 1.0, dur * 0.30))
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{ts:.2f}",
        "-i", str(video),
        "-frames:v", "1",
        "-q:v", "3",
        "-vf", "scale=960:-2",
        str(poster),
    ]
    subprocess.run(cmd, check=True)


def download_source(vid: str, tmp_dir: Path) -> Path:
    url = f"https://www.youtube.com/watch?v={vid}"
    out_tpl = str(tmp_dir / f"{vid}.%(ext)s")
    cmd = [
        "python", "-m", "yt_dlp",
        "--js-runtimes", "node",
        "--remote-components", "ejs:github",
        "-f", "bv*[height<=1080]+ba/b[height<=1080]/bv*+ba",
        "--merge-output-format", "mp4",
        "--no-playlist",
        "-o", out_tpl,
        url,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    matches = sorted(tmp_dir.glob(f"{vid}.*"))
    mp4s = [m for m in matches if m.suffix.lower() == ".mp4"]
    if mp4s:
        return mp4s[0]
    if matches:
        return matches[0]
    raise FileNotFoundError(f"yt-dlp produced no file for {vid}")


def main() -> None:
    only_slugs = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    results = []
    failed = []
    with tempfile.TemporaryDirectory(prefix="kuri_ghibli_") as td:
        tmp_root = Path(td)
        for idx, (slug, vid, title) in enumerate(CANDIDATES, 1):
            if only_slugs and slug not in only_slugs:
                continue
            out_dir = SONGS_DIR / slug
            out_dir.mkdir(parents=True, exist_ok=True)
            vp = out_dir / "video.mp4"
            pp = out_dir / "poster.jpg"
            if vp.exists() and vp.stat().st_size > 200_000 and pp.exists() and pp.stat().st_size > 5_000:
                w, h, dur = ffprobe_info(vp)
                sz_mb = vp.stat().st_size / 1048576
                print(f"[{idx:2d}/27] [SKIP] {slug:32s} | {w}x{h} | {dur:5.1f}s | {sz_mb:5.1f} MB")
                results.append((slug, vid, title, w, h, dur, sz_mb))
                continue
            print(f"[{idx:2d}/27] [FETCH] {slug} ({vid}) ...", flush=True)
            try:
                src = download_source(vid, tmp_root)
                encode_720p(src, vp, crf=24)
                w, h, dur = ffprobe_info(vp)
                extract_poster(vp, pp, dur)
                src.unlink(missing_ok=True)
                if h != 720:
                    raise RuntimeError(f"Expected height 720, got {h}")
                sz_mb = vp.stat().st_size / 1048576
                print(f"[{idx:2d}/27] [OK]    {slug:32s} | {w}x{h} | {dur:5.1f}s | {sz_mb:5.1f} MB", flush=True)
                results.append((slug, vid, title, w, h, dur, sz_mb))
            except Exception as exc:
                print(f"[{idx:2d}/27] [FAIL]  {slug:32s} | {exc}", flush=True)
                failed.append((slug, vid, str(exc)))

    # Enforce budget if new MP4s exceed MAX_NEW_MB
    total_new_mb = sum(r[6] for r in results)
    print(f"\n=== DOWNLOAD SUMMARY: {len(results)} OK | {len(failed)} FAIL | NEW MP4 TOTAL = {total_new_mb:.1f} MB ===", flush=True)
    if total_new_mb > MAX_NEW_MB:
        print(f"[BUDGET] New MP4s ({total_new_mb:.1f} MB) > {MAX_NEW_MB:.1f} MB; re-encoding largest files at CRF 26...", flush=True)
        # Re-encode largest first until under budget
        by_size = sorted(results, key=lambda r: r[6], reverse=True)
        for i, (slug, vid, title, w, h, dur, sz_mb) in enumerate(by_size):
            if total_new_mb <= MAX_NEW_MB:
                break
            vp = SONGS_DIR / slug / "video.mp4"
            if sz_mb < 15.0:
                break
            tmp_in = vp.with_suffix(".orig.mp4")
            shutil.copy2(vp, tmp_in)
            try:
                encode_720p(tmp_in, vp, crf=26)
                new_sz = vp.stat().st_size / 1048576
                saved = sz_mb - new_sz
                total_new_mb -= saved
                print(f"  [CRF26] {slug:32s}: {sz_mb:5.1f} -> {new_sz:5.1f} MB (saved {saved:.1f} MB)", flush=True)
            finally:
                tmp_in.unlink(missing_ok=True)
        print(f"[BUDGET] Adjusted NEW MP4 TOTAL = {total_new_mb:.1f} MB | EST. GRAND TOTAL = {EXISTING_BUDGET_MB + total_new_mb:.1f} MB", flush=True)
    else:
        print(f"[BUDGET] OK! EST. GRAND TOTAL = {EXISTING_BUDGET_MB + total_new_mb:.1f} MB (limit 1,850 MB)", flush=True)

    # Save manifest for downstream scripts
    manifest = [
        {"slug": r[0], "vid": r[1], "title": r[2], "width": r[3], "height": r[4], "duration": round(r[5], 2)}
        for r in results
    ]
    out_manifest = ROOT / "scripts" / "ghibli_manifest.json"
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {out_manifest} ({len(manifest)} entries)", flush=True)
    if failed:
        print("FAILED LIST:")
        for slug, vid, err in failed:
            print(f"  - {slug} ({vid}): {err}")


if __name__ == "__main__":
    main()

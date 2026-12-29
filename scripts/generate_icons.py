#!/usr/bin/env python3
"""Generate KuriMusic launcher icons for Android & Web PWA."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent


def draw_icon(size: int, round_mask: bool = False) -> Image.Image:
    # Draw at 4x resolution for super crisp antialiasing
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background rounded square or circle
    if round_mask:
        draw.ellipse([0, 0, s - 1, s - 1], fill=(56, 189, 248, 255))
    else:
        draw.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=(56, 189, 248, 255))

    # Subtle bottom sky gradient tint band
    draw.ellipse([-int(s * 0.15), int(s * 0.62), int(s * 1.15), int(s * 1.25)], fill=(14, 165, 233, 255))
    if round_mask:
        mask = Image.new("L", (s, s), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, s - 1, s - 1], fill=255)
        img.putalpha(mask)
    else:
        mask = Image.new("L", (s, s), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=255)
        img.putalpha(mask)
    draw = ImageDraw.Draw(img)

    # Chimney body & red rim
    draw.rounded_rectangle(
        [int(s * 0.39), int(s * 0.60), int(s * 0.61), int(s * 0.88)],
        radius=int(s * 0.04),
        fill=(44, 40, 34, 255),
    )
    draw.rounded_rectangle(
        [int(s * 0.34), int(s * 0.54), int(s * 0.66), int(s * 0.64)],
        radius=int(s * 0.04),
        fill=(255, 123, 84, 255),
    )

    # Fluffy white steam puff cloud
    circles = [
        (0.32, 0.39, 0.13),
        (0.47, 0.30, 0.16),
        (0.63, 0.35, 0.13),
        (0.71, 0.43, 0.10),
        (0.30, 0.44, 0.10),
    ]
    # Soft drop shadow
    for cx, cy, r in circles:
        draw.ellipse(
            [int((cx - r) * s), int((cy - r + 0.025) * s), int((cx + r) * s), int((cy + r + 0.025) * s)],
            fill=(2, 132, 199, 95),
        )
    # Main white cloud
    for cx, cy, r in circles:
        draw.ellipse(
            [int((cx - r) * s), int((cy - r) * s), int((cx + r) * s), int((cy + r) * s)],
            fill=(255, 255, 255, 255),
        )
    draw.rounded_rectangle(
        [int(s * 0.28), int(s * 0.39), int(s * 0.72), int(s * 0.52)],
        radius=int(s * 0.06),
        fill=(255, 255, 255, 255),
    )

    # Blue music note inside the steam puff
    note_color = (2, 132, 199, 255)
    draw.ellipse([int(s * 0.39), int(s * 0.37), int(s * 0.49), int(s * 0.46)], fill=note_color)
    draw.ellipse([int(s * 0.52), int(s * 0.34), int(s * 0.62), int(s * 0.43)], fill=note_color)
    draw.rectangle([int(s * 0.46), int(s * 0.25), int(s * 0.49), int(s * 0.41)], fill=note_color)
    draw.rectangle([int(s * 0.59), int(s * 0.22), int(s * 0.62), int(s * 0.38)], fill=note_color)
    draw.polygon(
        [
            (int(s * 0.46), int(s * 0.25)),
            (int(s * 0.62), int(s * 0.21)),
            (int(s * 0.62), int(s * 0.26)),
            (int(s * 0.46), int(s * 0.30)),
        ],
        fill=note_color,
    )

    return img.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    pub_icon = ROOT / "public" / "icon-512.png"
    draw_icon(512, round_mask=False).save(pub_icon)
    print(f"Wrote {pub_icon}")

    res_dir = ROOT / "android" / "app" / "src" / "main" / "res"
    if not res_dir.exists():
        print("Android res dir not found yet, skipped mipmaps.")
        return

    sizes = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    fg_sizes = {
        "mipmap-mdpi": 108,
        "mipmap-hdpi": 162,
        "mipmap-xhdpi": 216,
        "mipmap-xxhdpi": 324,
        "mipmap-xxxhdpi": 432,
    }

    for folder, px in sizes.items():
        d = res_dir / folder
        d.mkdir(parents=True, exist_ok=True)
        draw_icon(px, round_mask=False).save(d / "ic_launcher.png")
        draw_icon(px, round_mask=True).save(d / "ic_launcher_round.png")
        fg = fg_sizes[folder]
        # Foreground centered inside adaptive safe zone (66%)
        canvas = Image.new("RGBA", (fg, fg), (56, 189, 248, 255))
        inner = draw_icon(int(fg * 0.68), round_mask=False)
        pos = (fg - inner.width) // 2
        canvas.alpha_composite(inner, (pos, pos))
        canvas.save(d / "ic_launcher_foreground.png")

    print("Generated all Android launcher icons.")


if __name__ == "__main__":
    main()

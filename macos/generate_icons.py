#!/usr/bin/env python3
"""Draw the Dayflow Codex-inspired minimalist icon with Pillow and compile a macOS iconset."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

CANVAS_SIZE = 1024
SUPERSAMPLE = 4
UNIT = 16 * SUPERSAMPLE  # SVG viewBox is 64 × 64.
COBALT = (59, 107, 255)      # #3B6BFF
INDIGO = (79, 70, 229)       # #4F46E5
DEEP_VIOLET = (35, 43, 133)  # #232B85


def scaled_box(values: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    return tuple(round(value * UNIT) for value in values)  # type: ignore[return-value]


def rounded_line(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[float, float]],
    width: float,
    fill: int,
) -> None:
    pixels = [(round(x * UNIT), round(y * UNIT)) for x, y in points]
    line_width = round(width * UNIT)
    draw.line(pixels, fill=fill, width=line_width, joint="curve")
    radius = line_width / 2
    for x, y in pixels:
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)


def mix(start: tuple[int, int, int], end: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(round(a + (b - a) * amount) for a, b in zip(start, end))


def diagonal_gradient(
    size: int,
    start: tuple[int, int, int],
    middle: tuple[int, int, int],
    end: tuple[int, int, int],
) -> Image.Image:
    source_size = 256
    pixels = []
    for y in range(source_size):
        for x in range(source_size):
            amount = (x + y) / (2 * (source_size - 1))
            color = mix(start, middle, amount * 2) if amount < 0.5 else mix(middle, end, (amount - 0.5) * 2)
            pixels.append(color)
    gradient = Image.new("RGB", (source_size, source_size))
    gradient.putdata(pixels)
    return gradient.resize((size, size), Image.Resampling.BICUBIC)


def draw_icon() -> Image.Image:
    canvas_size = CANVAS_SIZE * SUPERSAMPLE
    image = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Pure white Apple squircle with subtle cool-gray hairline border.
    draw.rounded_rectangle(
        scaled_box((4, 4, 60, 60)),
        radius=17 * UNIT,
        fill="#FFFFFF",
        outline="#E2E7F2",
        width=round(1.5 * UNIT),
    )

    # Build a crisp monochrome mask for the minimalist calendar + flowing checkmark glyph.
    glyph_mask = Image.new("L", (canvas_size, canvas_size), 0)
    mask_draw = ImageDraw.Draw(glyph_mask)

    stroke = round(3.2 * UNIT)
    mask_draw.rounded_rectangle(
        scaled_box((15, 18.5, 49, 48.5)),
        radius=round(5 * UNIT),
        outline=255,
        width=stroke,
    )
    # Create clean negative-space gaps around the two vertical top rings.
    mask_draw.rectangle(scaled_box((21.2, 16, 26.8, 21)), fill=0)
    mask_draw.rectangle(scaled_box((37.2, 16, 42.8, 21)), fill=0)

    # Two vertical calendar ticks and the top header divider line.
    rounded_line(mask_draw, [(24, 14.5), (24, 21.5)], 3.2, 255)
    rounded_line(mask_draw, [(40, 14.5), (40, 21.5)], 3.2, 255)
    mask_draw.line([(round(15.5 * UNIT), round(26.5 * UNIT)), (round(48.5 * UNIT), round(26.5 * UNIT))], fill=255, width=stroke)

    # Smooth flowing checkmark curve inside the calendar.
    rounded_line(mask_draw, [(25.0, 39.0), (30.0, 44.2), (35.8, 37.8), (42.5, 32.3)], 3.5, 255)

    gradient = diagonal_gradient(canvas_size, COBALT, INDIGO, DEEP_VIOLET)
    image.paste(gradient, (0, 0), glyph_mask)

    return image.resize((CANVAS_SIZE, CANVAS_SIZE), Image.Resampling.LANCZOS)


def build_icns(output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    png_path = output_dir / "Dayflow-1024.png"
    icns_path = output_dir / "Dayflow.icns"
    iconset = output_dir / "Dayflow.iconset"
    if iconset.exists():
        shutil.rmtree(iconset)
    iconset.mkdir()

    source = draw_icon()
    source.save(png_path, format="PNG", optimize=True)

    sizes = {
        "icon_16x16.png": 16,
        "icon_16x16@2x.png": 32,
        "icon_32x32.png": 32,
        "icon_32x32@2x.png": 64,
        "icon_128x128.png": 128,
        "icon_128x128@2x.png": 256,
        "icon_256x256.png": 256,
        "icon_256x256@2x.png": 512,
        "icon_512x512.png": 512,
        "icon_512x512@2x.png": 1024,
    }
    for name, size in sizes.items():
        resized = source if size == CANVAS_SIZE else source.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(iconset / name, format="PNG", optimize=True)

    subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(icns_path)], check=True)
    return png_path, icns_path


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=script_dir / ".build" / "icons",
        help="Directory for the 1024 px PNG, iconset and Dayflow.icns",
    )
    args = parser.parse_args()
    png_path, icns_path = build_icns(args.output_dir.resolve())
    print(f"Created {png_path}")
    print(f"Created {icns_path}")


if __name__ == "__main__":
    main()

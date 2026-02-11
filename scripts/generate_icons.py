#!/usr/bin/env -S uv run --script
# /// script
# dependencies = [
#   "pillow"
# ]
# ///
"""Generate PWA icon files from a source icon image.

Usage:
    python scripts/generate_icons.py <source_icon_path> [output_dir]

Example:
    python scripts/generate_icons.py resources/logo/logo.png src/celestscope_frontend/public/assets/images/
"""

import logging
import sys
from pathlib import Path

from PIL import Image

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Icon sizes required for PWA manifest
ICON_SIZES = [72, 96, 128, 144, 152, 180, 192, 384, 512]


def generate_icons(source_path: Path, output_dir: Path) -> None:
    """Generate icon files in multiple sizes from a source image.

    Args:
        source_path: Path to the source icon image (should be square, ideally 512x512 or larger)
        output_dir: Directory where generated icons will be saved
    """
    if not source_path.exists():
        raise FileNotFoundError(f"Source file '{source_path}' does not exist.")

    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Loading source image: {source_path}")
    try:
        img = Image.open(source_path)
    except Exception as e:
        raise ValueError(f"Error: Could not open image '{source_path}'") from e

    # Convert to RGBA if needed (supports transparency)
    if img.mode != "RGBA":
        img = img.convert("RGBA")

    logger.info(f"Source image size: {img.size[0]}x{img.size[1]}")

    # Generate each icon size
    for size in ICON_SIZES:
        output_path = output_dir / f"icon-{size}.png"
        logger.info(f"Generating {size}x{size} -> {output_path}")

        # Resize using high-quality LANCZOS resampling
        resized = img.resize((size, size), Image.Resampling.LANCZOS)

        # Flatten with white background for iOS compatibility
        background = Image.new("RGB", (size, size), (7, 60, 86))
        background.paste(resized, mask=resized.split()[3])  # Use alpha channel as mask

        background.save(output_path, format="PNG", optimize=True)

    logger.info(
        f"\n✓ Successfully generated {len(ICON_SIZES)} icon files in {output_dir}"
    )

    # Generate additional specific logo files
    additional_logos = [
        ("logo-64.webp", 64, "WEBP"),
        ("logo.png", 192, "PNG"),
        ("logo.webp", 192, "WEBP"),
    ]

    for filename, size, fmt in additional_logos:
        output_path = output_dir / filename
        logger.info(f"Generating {filename} ({size}x{size}) -> {output_path}")

        resized = img.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(output_path, format=fmt, optimize=True)

    logger.info(
        f"✓ Successfully generated {len(additional_logos)} additional logo files in {output_dir}"
    )


def main() -> None:
    """Main entry point."""
    if len(sys.argv) < 2:  # noqa: PLR2004
        logger.error(__doc__)
        sys.exit(1)

    source_path = Path(sys.argv[1])
    output_dir = Path(
        sys.argv[2]
        if len(sys.argv) > 2  # noqa: PLR2004
        else "src/celestscope_frontend/public/assets/images"
    )

    generate_icons(source_path, output_dir)


if __name__ == "__main__":
    main()

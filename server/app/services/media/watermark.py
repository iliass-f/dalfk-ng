"""The seal watermark itself — applied to images and re-detected after storage.

The mark is the Dar Al Afak oval seal (the same artwork as the logo), placed in
the start corner and sized relative to the image so every UX breakpoint variant
carries it at the same visual weight. Detection uses the mark's own colors: the
seal fill is brand maroon and its calligraphy is white, so a stored variant that
lost the mark fails the check and the job is rejected rather than stored
(NFR-8: 100% at ingest, not a sample).

The geometry is proportional, never absolute, so it holds for the 360, 640 and
1024px variants without a per-variant table.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

# Sampled from the Dar Al Afak seal (#BE1348).
BRAND_MAROON = (190, 19, 72)
SEAL_ASSET = Path(__file__).parent / "assets" / "seal.png"

# Fraction of the image's short side the seal occupies.
SEAL_RATIO = 0.24
# Minimum seal width keeps the calligraphy legible on a 360px cover.
MIN_SEAL_WIDTH = 48
MARGIN_RATIO = 0.035
SEAL_ALPHA = 0.90

# Detection thresholds: the seal is mostly maroon with white calligraphy/ring.
MAROON_MIN_RATIO = 0.20
WHITE_MIN_RATIO = 0.02
MAROON_DISTANCE = 72


@dataclass(frozen=True)
class SealPlacement:
    x: int
    y: int
    width: int
    height: int

    @property
    def box(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.x + self.width, self.y + self.height)


def _distance(left: tuple[int, int, int], right: tuple[int, int, int]) -> int:
    return sum((a - b) ** 2 for a, b in zip(left, right, strict=True)) ** 0.5


@lru_cache(maxsize=1)
def _seal_source() -> Image.Image:
    """The bundled seal artwork, trimmed to its painted bounds."""
    with Image.open(SEAL_ASSET) as opened:
        seal = opened.convert("RGBA")
    bounds = seal.getbbox()
    if bounds:
        seal = seal.crop(bounds)
    return seal


@lru_cache(maxsize=64)
def _render_seal(width: int) -> Image.Image:
    source = _seal_source()
    height = max(1, round(width * source.height / source.width))
    seal = source.resize((width, height), Image.Resampling.LANCZOS)
    alpha = seal.getchannel("A").point(
        [round(value * SEAL_ALPHA) for value in range(256)]
    )
    seal.putalpha(alpha)
    return seal


def seal_placement(image_width: int, image_height: int) -> SealPlacement:
    """The proportional start-corner placement used for mark and detection."""
    short_side = min(image_width, image_height)
    width = max(MIN_SEAL_WIDTH, round(short_side * SEAL_RATIO))
    source = _seal_source()
    height = max(1, round(width * source.height / source.width))
    # Never let the seal swallow a very wide/short image.
    max_height = max(1, round(image_height * 0.42))
    if height > max_height:
        height = max_height
        width = max(1, round(height * source.width / source.height))

    margin = max(4, round(short_side * MARGIN_RATIO))
    x = image_width - margin - width
    y = image_height - margin - height
    return SealPlacement(max(0, x), max(0, y), width, height)


def apply_image_watermark(image: Image.Image) -> Image.Image:
    """Composite the seal onto an RGB image (the caller owns the original)."""
    canvas = image.convert("RGB")
    placement = seal_placement(canvas.width, canvas.height)

    # A white ring guarantees the mark reads on a dark or maroon jacket and
    # gives detection a second color signal independent of the original art.
    ring_width = max(2, round(placement.width * 0.035))
    ring = Image.new("RGBA", (placement.width, placement.height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ring)
    draw.ellipse(
        (ring_width // 2, ring_width // 2, placement.width - ring_width // 2,
         placement.height - ring_width // 2),
        outline=(255, 255, 255, 235),
        width=ring_width,
    )
    canvas.paste(ring, (placement.x, placement.y), ring)

    seal = _render_seal(placement.width)
    canvas.paste(seal, (placement.x, placement.y), seal)
    return canvas


def image_watermark_present(image: Image.Image) -> bool:
    """Re-detect the seal in a stored variant (per-ingest and monthly audit).

    The check is deliberately about the mark's palette, not byte-identity:
    WebP/JPEG compression shifts pixels, but a maroon fill plus white
    calligraphy/ring inside the proportional placement box survives.
    """
    placement = seal_placement(image.width, image.height)
    if placement.width < 8 or placement.height < 8:
        return False
    region = image.crop(placement.box).convert("RGB")
    # Pillow 13 renamed getdata(); support both while the pin moves forward.
    get_pixels = getattr(region, "get_flattened_data", None) or region.getdata
    pixels = list(get_pixels())  # pyright: ignore[reportArgumentType]
    if not pixels:
        return False

    maroon = sum(
        1 for pixel in pixels if _distance(pixel, BRAND_MAROON) <= MAROON_DISTANCE
    )
    white = sum(1 for pixel in pixels if min(pixel) >= 205)
    total = len(pixels)
    return (maroon / total) >= MAROON_MIN_RATIO and (white / total) >= WHITE_MIN_RATIO

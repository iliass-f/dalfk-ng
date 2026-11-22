#!/usr/bin/env python3
"""Rebuild the self-hosted Arabic font subsets (Story 1.4).

Only needed if the glyph set must grow (a new Arabic letter, a new locale). The
committed WOFF2 files are the build products; CI measures them, never rebuilds.

Usage (from the repo root):
    uv run --with fonttools --with brotli python apps/web/scripts/subset-fonts.py

Sources: Google Fonts' OFL-licensed Noto Naskh Arabic / Noto Sans Arabic
variable fonts (Arabic subset, pinned versions). The script instantiates the
static weights the design uses, subsets to the Arabic block + tashkeel +
Arabic-Indic digits + Arabic punctuation + the UI's marks, and writes
apps/web/public/fonts/.
"""

from __future__ import annotations

import os
import urllib.request

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FONT_DIR = os.path.join(ROOT, "public", "fonts")
TMP_DIR = os.path.join(ROOT, "node_modules", ".cache", "dalfk-fonts")

NASKH_URL = "https://fonts.gstatic.com/s/notonaskharabic/v44/RrQKbpV-9Dd1b1OAGA6M9PkyDuVBeN2DHV20Lg.woff2"
SANS_URL = "https://fonts.gstatic.com/s/notosansarabic/v33/nwpCtLGrOAZMl5nJ_wfgRg3DrWFZWsnVBJ_sS6tlqHHFlj4wv4r4xA.woff2"

# Modern Standard Arabic, Maghrebi letters used in the catalog, tashkeel,
# Arabic-Indic digits, Arabic punctuation, and the few marks the UI uses.
UNICODES = (
    "U+0020,U+0021,U+0025,U+0028,U+0029,U+002C,U+002D,U+002E,U+002F,"
    "U+0030-0039,U+003A,U+003B,U+003F,U+00AB,U+00BB,U+060C,U+061B,U+061F,"
    "U+0621-063A,U+0640,U+0641-064A,U+064B-0652,U+0653-0655,U+0660-0669,"
    "U+066A-066C,U+0670,U+0671,U+0679,U+067E,U+0686,U+0688-0691,U+0698,"
    "U+06A4,U+06A9,U+06AF,U+06BA,U+06BE,U+06C0-06C3,U+06CC,U+06D2-06D3,"
    "U+06D5,U+06F0-06F9,U+200C-200F,U+2010-2011,U+2013-2014,U+2018-2019,"
    "U+201C-201D,U+2022,U+2026,U+2039-203A,U+20AC,U+2190-2193,U+2212"
)

JOBS = [
    (NASKH_URL, "noto-naskh-arabic-400.woff2", 400),
    (NASKH_URL, "noto-naskh-arabic-700.woff2", 700),
    (SANS_URL, "noto-sans-arabic-400.woff2", 400),
    (SANS_URL, "noto-sans-arabic-600.woff2", 600),
]


def download(url: str, destination: str) -> str:
    if not os.path.exists(destination):
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        urllib.request.urlretrieve(url, destination)  # noqa: S310 (pinned HTTPS)
    return destination


def build(source: str, weight: int, destination: str) -> int:
    font = TTFont(source)
    if "fvar" in font:
        instantiateVariableFont(font, {"wght": weight}, inplace=True)

    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = [
        "ccmp",
        "locl",
        "init",
        "medi",
        "fina",
        "isol",
        "rlig",
        "liga",
        "calt",
        "mark",
        "mkmk",
        "kern",
    ]
    options.layout_scripts = ["arab", "latn"]
    options.name_IDs = [1, 2, 3, 4, 5, 6]
    options.name_languages = ["*"]
    options.notdef_outline = True

    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=subset.parse_unicodes(UNICODES))
    subsetter.subset(font)
    font.flavor = "woff2"
    font.save(destination)
    return os.path.getsize(destination)


def main() -> None:
    os.makedirs(FONT_DIR, exist_ok=True)
    sources: dict[str, str] = {}
    total_preload = 0
    for url, name, weight in JOBS:
        source = sources.get(url)
        if source is None:
            identifier = "naskh" if "naskh" in url else "sans"
            source = download(url, os.path.join(TMP_DIR, f"noto-{identifier}-variable.woff2"))
            sources[url] = source
        size = build(source, weight, os.path.join(FONT_DIR, name))
        print(f"{name}: {size} B")
        if weight in (700, 600) and name.endswith(("700.woff2", "600.woff2")):
            total_preload += size
    print(f"preload payload: {total_preload} B ({(total_preload / 1024):.1f} KB)")


if __name__ == "__main__":
    main()

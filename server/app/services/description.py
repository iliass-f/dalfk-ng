"""The one HTML sanitizer for publisher descriptions (Story 1.7, NFR-10).

Descriptions are authored as WYSIWYG HTML but rendered inside the public page,
so the allow-list is deliberately tiny: paragraphs, lists, emphasis, line
breaks and ordinary links. Everything else — scripts, styles, event handlers,
embedded frames/objects, inline styles — is removed server-side before the
payload reaches the builder. The browser never sees unfiltered author HTML.
"""

from __future__ import annotations

import re
from html import unescape

import nh3

# The exact allow-list from the story. Keep this in sync with the
# `.book-description` stylesheet, which styles only these elements.
ALLOWED_TAGS: frozenset[str] = frozenset(
    {"p", "ul", "ol", "li", "strong", "em", "br", "a"}
)

# Links may carry a destination and nothing else — no target, no class, no
# inline style. nh3 adds `rel="noopener noreferrer"` to every surviving link.
ALLOWED_ATTRIBUTES: dict[str, set[str]] = {"a": {"href"}}

# `tel:` keeps the order fallback working; `mailto:` is harmless. Relative
# links are allowed (they stay on this site); every other scheme is dropped.
ALLOWED_URL_SCHEMES: set[str] = {"http", "https", "mailto", "tel"}

_BLOCK_MARKUP = re.compile(r"<(?:p|ul|ol|li)\b", re.IGNORECASE)
_TAG_MARKUP = re.compile(r"<[^>]+>")
_WHITESPACE = re.compile(r"\s+")
EXCERPT_LIMIT = 160


def plain_text_excerpt(value: str | None, limit: int = EXCERPT_LIMIT) -> str | None:
    """A clean, word-boundary excerpt for `<meta name="description">` and OG.

    The story forbids raw WYSIWYG in the head, so the same sanitized HTML is
    flattened here: tags removed, entities decoded, whitespace collapsed, and
    the cut made at a space so no Arabic or French word is sliced in half.
    """
    if value is None:
        return None
    text = _WHITESPACE.sub(" ", unescape(_TAG_MARKUP.sub(" ", value))).strip()
    if not text:
        return None
    if len(text) <= limit:
        return text
    head = text[:limit]
    cut = head.rsplit(" ", 1)[0] if " " in head else head
    return f"{cut.rstrip()}…"


def sanitize_description(raw: str | None) -> str | None:
    """Return safe, renderable HTML for a publisher description.

    Plain text becomes a single styled paragraph (the story's rule); anything
    already using the allow-listed block tags is kept as authored. An empty or
    fully-stripped description returns ``None`` so the page omits the panel
    instead of rendering a blank frame.
    """
    if raw is None:
        return None
    value = raw.strip()
    if not value:
        return None

    cleaned = nh3.clean(
        value,
        tags=set(ALLOWED_TAGS),
        attributes={tag: set(attributes) for tag, attributes in ALLOWED_ATTRIBUTES.items()},
        url_schemes=set(ALLOWED_URL_SCHEMES),
        strip_comments=True,
        link_rel="noopener noreferrer",
    ).strip()
    if not cleaned:
        return None

    if not _BLOCK_MARKUP.search(cleaned):
        # nh3 has already escaped any stray angle brackets; wrapping the text
        # in <p> is safe and gives it the panel's body typography.
        return f"<p>{cleaned}</p>"
    return cleaned

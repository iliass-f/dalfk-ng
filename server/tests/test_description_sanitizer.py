"""Description sanitizer fixtures (Story 1.7, NFR-10).

The allow-list is a security boundary, so these are fixtures, not incidental
unit tests: every hostile construct the story names must be gone from the
rendered payload while the publisher's formatting survives.
"""

from __future__ import annotations

import pytest
from app.services.description import sanitize_description

XSS_FIXTURES = [
    # payload, assertions that must hold on the cleaned output
    ("<p>نص</p><script>alert(1)</script>", ["script", "alert(1)"]),
    ("<p>نص</p><style>body{display:none}</style>", ["style", "display:none"]),
    ('<p onclick="alert(1)">نص</p>', ["onclick", "alert(1)"]),
    ('<p>نص</p><img src="/x" onerror="alert(1)">', ["img", "onerror", "alert(1)"]),
    (
        '<p>نص</p><iframe src="https://evil.example"></iframe>',
        ["iframe", "evil.example"],
    ),
    (
        '<p>نص</p><object data="https://evil.example"></object>',
        ["object", "evil.example"],
    ),
    ('<p style="color:red">نص</p>', ["style", "color:red"]),
    ('<a href="javascript:alert(1)">نص</a>', ["javascript:", "alert(1)"]),
    ('<a href="data:text/html;base64,PHNjcmlwdD4=">نص</a>', ["data:", "base64"]),
    ("<p>نص</p><svg onload=alert(1)></svg>", ["svg", "onload", "alert(1)"]),
]


def test_description_sanitizer_xss_fixtures() -> None:
    for payload, forbidden in XSS_FIXTURES:
        cleaned = sanitize_description(payload)
        assert cleaned is not None
        for token in forbidden:
            assert token.lower() not in cleaned.lower(), f"{token!r} survived {payload!r}"

        # The result never carries an event handler attribute in any form.
        assert "onerror" not in cleaned
        assert "onload" not in cleaned
        assert "onclick" not in cleaned


def test_description_keeps_the_allow_list() -> None:
    cleaned = sanitize_description(
        "<p>نص <strong>قوي</strong> و<em>مائل</em><br>"
        '<a href="https://example.com/doc" target="_blank" class="x">رابط</a></p>'
        "<ul><li>أول</li><li>ثان</li></ul><ol><li>واحد</li></ol>"
    )

    assert cleaned is not None
    for tag in ("<p>", "<strong>", "<em>", "<br", "<ul>", "<li>", "<ol>"):
        assert tag in cleaned
    assert 'href="https://example.com/doc"' in cleaned
    assert 'rel="noopener noreferrer"' in cleaned
    assert "target=" not in cleaned
    assert "class=" not in cleaned


def test_plain_text_becomes_one_paragraph() -> None:
    assert sanitize_description("نص عادي بلا وسوم") == "<p>نص عادي بلا وسوم</p>"
    assert sanitize_description("<strong>نص</strong>") == "<p><strong>نص</strong></p>"


def test_empty_and_blank_descriptions_are_absent() -> None:
    assert sanitize_description(None) is None
    assert sanitize_description("   ") is None
    # A payload reduced entirely to nothing must not render an empty panel.
    assert sanitize_description("<script>alert(1)</script>") is None


@pytest.mark.parametrize(
    "payload",
    [
        '<a href="ftp://example.com/file">x</a>',
        '<a href="data:text/html;base64,PHNjcmlwdD4=">x</a>',
    ],
)
def test_links_keep_only_allowed_schemes(payload: str) -> None:
    cleaned = sanitize_description(payload)
    assert cleaned is not None
    assert "href=" not in cleaned


def test_relative_links_stay_on_site() -> None:
    cleaned = sanitize_description('<a href="/books/current">x</a>')
    assert cleaned is not None
    assert 'href="/books/current"' in cleaned

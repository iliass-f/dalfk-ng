"""Story 5.10 — the R2 accessibility and device gates' recorded contracts.

The automated half is the axe/reflow/keyboard Playwright suite; the manual half
is the bilingual accessibility checklist attached to the R2 launch checklist
beside the CNDP declaration and the ten-order parrot measurement.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WEB_E2E = REPO_ROOT / "apps" / "web" / "tests" / "e2e"
CHECKLIST = (REPO_ROOT / "docs" / "accessibility-release-checklist.md").read_text(
    encoding="utf-8"
)
R2_CHECKLIST = (
    REPO_ROOT / "docs" / "runbooks" / "r2-launch-checklist.md"
).read_text(encoding="utf-8")


def _spec(name: str) -> str:
    path = WEB_E2E / name
    assert path.exists(), f"{name} must live in apps/web/tests/e2e"
    return path.read_text(encoding="utf-8")


def test_the_axe_gate_covers_the_new_r2_routes() -> None:
    a11y = _spec("a11y.spec.ts")

    # The Gulf page arrives through the sitemap; checkout is transactional and
    # therefore explicit, in both its honest states.
    assert "/checkout" in a11y
    assert "empty tray" in a11y.lower()
    assert "filled tray" in a11y.lower()
    assert "seedCart" in a11y


def test_the_reflow_and_forced_color_gate_covers_checkout() -> None:
    reflow = _spec("reflow.spec.ts")

    assert "/checkout" in reflow
    assert "forcedColors" in reflow
    assert "/pages/gulf" in reflow


def test_the_keyboard_pass_is_automated_where_a_browser_can_prove_it() -> None:
    keyboard = _spec("checkout-keyboard.spec.ts")

    for token in (
        "Tab",
        "activeElement",
        "outline",
        "first error",
        "focus",
    ):
        assert token in keyboard, token


def test_the_checkout_and_ledger_sources_carry_the_announced_contracts() -> None:
    checkout = (
        REPO_ROOT / "apps" / "web" / "app" / "components" / "checkout" / "checkout-view.tsx"
    ).read_text(encoding="utf-8")
    ledger = (
        REPO_ROOT / "apps" / "admin" / "src" / "components" / "order-ledger.tsx"
    ).read_text(encoding="utf-8")

    # The promise is one atomic announcement; the running total is polite.
    assert 'aria-atomic="true"' in checkout
    assert 'aria-live="polite"' in checkout
    # A failed submit moves focus to the first invalid field.
    assert "document" in checkout and ".focus()" in checkout
    # The Ledger's state row is a radiogroup and the stale flag is announced.
    assert 'role="radiogroup"' in ledger
    assert "aria-pressed" in ledger
    assert 'role="status"' in ledger


def test_the_accessibility_checklist_carries_the_r2_pages_and_passes() -> None:
    lower = CHECKLIST.lower()
    for token in (
        "R2",
        "checkout",
        "ledger",
        "voiceover",
        "talkback",
        "200%",
        "forced colors",
        "2016-era android",
        "modern android",
        "recent iphone",
        "aria-atomic",
        "radiogroup",
        "stale",
        "keyboard",
    ):
        assert token.lower() in lower, token


def test_the_r2_launch_checklist_requires_the_r2_evidence_bundle() -> None:
    for token in (
        "Story 5.10",
        "NFR-14",
        "CNDP",
        "10/60",
        "evidence bundle",
    ):
        assert token in R2_CHECKLIST, token
    assert "axe" in R2_CHECKLIST.lower()

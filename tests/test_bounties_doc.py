"""Regression test for the recurring-bounty eligibility clarifications in
BOUNTIES.md (see https://github.com/bad-antics/lateralus-lang/issues/1813).
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
BOUNTIES = ROOT / "BOUNTIES.md"


def _text() -> str:
    return BOUNTIES.read_text(encoding="utf-8")


def test_recurring_bounties_state_availability():
    text = _text()
    assert "## \U0001F535 Recurring micro-bounties" in text
    assert "open-ended" in text
    assert "no close date" in text


def test_recurring_bounties_cover_ai_assistance_eligibility():
    text = _text()
    assert "AI-assisted submissions are eligible" in text


def test_bug_report_bounty_does_not_require_a_merged_fix():
    text = _text()
    assert "an accepted report is enough" in text
    assert "merged fix is not required" in text


def test_recurring_bounties_state_payment_timeline():
    text = _text()
    assert "14 days from acceptance" in text

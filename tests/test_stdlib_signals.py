import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SIGNALS_SOURCE = (REPO_ROOT / "stdlib" / "signals.ltl").read_text(encoding="utf-8")


def _correlate_embedded_python() -> str:
    """Extract the exact Python block used by stdlib.signals.correlate."""
    match = re.search(
        r"fn correlate\([^)]*\).*?@python\(\"(.*?)\"\)",
        SIGNALS_SOURCE,
        flags=re.DOTALL,
    )
    assert match is not None, "could not locate stdlib.signals.correlate"
    return match.group(1)


@pytest.mark.parametrize(
    ("x", "y", "expected"),
    [
        ([1], [0, 7], [7.0, 0.0]),
        ([1], [0, 0], [0.0, 0.0]),
        ([0, 7], [1], [0.0, 3.5]),
        ([1, 2, 3], [1, 2, 3], [1.0, 8.0 / 3.0, 14.0 / 3.0, 8.0 / 3.0, 1.0]),
    ],
)
def test_correlate_uses_both_signal_lengths(
    x: list[float], y: list[float], expected: list[float]
) -> None:
    ctx: dict[str, object] = {
        "a": {"samples": x},
        "b": {"samples": y},
    }
    exec(_correlate_embedded_python(), ctx)
    assert ctx["_result"] == expected


def test_correlate_empty_signal_has_no_lags() -> None:
    ctx: dict[str, object] = {
        "a": {"samples": [1.0]},
        "b": {"samples": []},
    }
    exec(_correlate_embedded_python(), ctx)
    assert ctx["_result"] == []

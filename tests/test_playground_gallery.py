"""Keep the source delivered to the playground editor in sync with the demos."""
import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs/website/playground/index.html"
WAVES = ("event_bus", "telemetry", "speedway", "columnar", "handshake", "search")


@pytest.fixture(scope="module")
def gallery() -> dict[str, str]:
    """Evaluate the actual JS strings, including any escaped quotes."""
    if not shutil.which("node"):
        pytest.skip("Node.js is required to evaluate playground examples")
    html = PAGE.read_text(encoding="utf-8")
    start = html.index("const EXAMPLES =")
    end = html.index("\n};", start) + 3
    script = html[start:end] + "\nprocess.stdout.write(JSON.stringify(EXAMPLES));"
    return json.loads(subprocess.check_output(["node", "-"], input=script.encode(), timeout=10))


@pytest.mark.parametrize("name", WAVES)
def test_wave_source(name: str, gallery: dict[str, str]) -> None:
    """Each selector option loads the entire checked-in example."""
    key = f"spiral_{name}"
    page = PAGE.read_text(encoding="utf-8")
    selector = re.search(r'<select[^>]*id="exampleSelect"[^>]*>(.*?)</select>', page, re.S)
    assert selector is not None
    assert selector[1].count(f'value="{key}"') == 1
    assert gallery[key] == (ROOT / f"examples/{key}.ltl").read_text(encoding="utf-8")

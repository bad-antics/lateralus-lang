"""Run the Lateralus trace example with the current Python backend."""

from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    module = (ROOT / "stdlib/opentelemetry.ltl").read_text(encoding="utf-8")
    example = (ROOT / "examples/otlp_trace_request.ltl").read_text(encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    with TemporaryDirectory() as directory:
        source = Path(directory) / "otlp_trace_request.ltl"
        source.write_text(module + "\n" + example, encoding="utf-8")
        subprocess.run(
            [sys.executable, "-m", "lateralus_lang", "run", str(source)],
            cwd=ROOT,
            env=env,
            check=True,
        )


if __name__ == "__main__":
    main()

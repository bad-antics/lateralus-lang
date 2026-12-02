"""Execute the stdlib.stats tutorial and native assertions with the real CLI."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASELINE_COMMIT = "74242b2ad2eab6ded08ee1775cb81c65a2002f30"
STATS_SHA256 = "3f5b4abfe28d7a00e599505f39df144d20a68cf31aae069e562395892bf415ff"


def main() -> None:
    """Validate module bytes and execute the example and native assertions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT,
                        help="Lateralus repository; defaults to this script's repository root")
    parser.add_argument("--receipt-dir", type=Path,
                        help="optional local output directory; no receipts are written by default")
    args = parser.parse_args()
    repo = args.repo.expanduser().resolve()
    module = repo / "stdlib/stats.ltl"
    if not module.is_file() or not (repo / "lateralus_lang/compiler.py").is_file():
        parser.error("--repo must identify a Lateralus checkout containing stdlib/stats.ltl")
    upstream = module.read_bytes()
    if hashlib.sha256(upstream).hexdigest() != STATS_SHA256:
        raise SystemExit(
            "stats.ltl differs from the documented baseline; review the new version first"
        )
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, (str(repo), env.get("PYTHONPATH"))))
    records = []
    programs = [
        ("example", ROOT / "examples/stats_sample_variance.ltl",
         (ROOT / "tests/fixtures/stats_sample_variance.stdout.txt").read_text()),
        ("native_tests", ROOT / "tests/stdlib_stats_sample_variance.ltl",
         "10 native assertions passed\n"),
    ]
    if args.receipt_dir:
        args.receipt_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lateralus-stats-") as directory:
        for label, program, expected in programs:
            combined = Path(directory) / (label + ".ltl")
            combined.write_bytes(upstream + b"\n" + program.read_bytes())
            result = subprocess.run([sys.executable, "-m", "lateralus_lang", "run", str(combined)],
                                    cwd=repo, env=env, capture_output=True, text=True,
                                    timeout=30, check=False)
            records.append({"program": label, "exit_code": result.returncode,
                            "stdout_matches_pinned_vector": result.stdout == expected,
                            "command": ["python3", "-m", "lateralus_lang", "run",
                                        "<temporary>/" + label + ".ltl"]})
            if args.receipt_dir:
                (args.receipt_dir / (label + ".stdout.txt")).write_text(result.stdout)
                (args.receipt_dir / (label + ".stderr.txt")).write_text(result.stderr)
            if result.returncode != 0 or result.stdout != expected:
                print(result.stdout, end="")
                print(result.stderr, end="", file=sys.stderr)
                raise SystemExit(
                    f"{label} failed: exit={result.returncode}; "
                    f"vector_match={result.stdout == expected}"
                )
            print(f"{label}: passed (actual CLI execution, exact stdout match)")
    if args.receipt_dir:
        receipt = {"baseline_commit": BASELINE_COMMIT, "stdlib_sha256": STATS_SHA256,
                   "python_version": sys.version.split()[0], "executions": records}
        (args.receipt_dir / "run_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()

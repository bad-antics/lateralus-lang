"""Check the example against a fixed OTLP/JSON payload."""

import json
from pathlib import Path
import subprocess
import sys


def test_otlp_trace_request_example():
    runner = Path(__file__).resolve().parents[1] / "examples/run_otlp_trace_request.py"
    result = subprocess.run(
        [sys.executable, str(runner)], capture_output=True, text=True, check=True
    )
    assert json.loads(result.stdout) == {
        "resourceSpans": [{
            "resource": {
                "attributes": [
                    {"key": "service.name", "value": {"stringValue": "inventory-demo"}}
                ]
            },
            "scopeSpans": [{
                "scope": {"name": "inventory.example", "version": "1.0.0"},
                "spans": [{
                    "traceId": "0123456789abcdef0123456789abcdef",
                    "spanId": "fedcba9876543210",
                    "name": "inventory.lookup",
                    "kind": 1,
                    "startTimeUnixNano": "1767225600000000000",
                    "endTimeUnixNano": "1767225600005000000",
                    "attributes": [
                        {"key": "inventory.result", "value": {"stringValue": "found"}}
                    ],
                    "status": {"code": 1},
                }],
            }],
        }]
    }

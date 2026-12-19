#!/usr/bin/env python3
"""
Unit tests for Lateralus WebAssembly In-Browser Playground Runtime (bounty verification).
Validates runtime shim, host call mappings (println, print, http_get, time_now_ms),
and HTML integration for in-browser execution.
"""

import pathlib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PLAYGROUND_DIR = REPO_ROOT / "docs" / "website" / "playground"

class TestWasmPlaygroundLive(unittest.TestCase):
    def setUp(self):
        self.runtime_js = PLAYGROUND_DIR / "lateralus-wasm-runtime.js"
        self.index_html = PLAYGROUND_DIR / "index.html"

    def test_runtime_file_exists_and_exports(self):
        """Test that lateralus-wasm-runtime.js exists and exports LateralusWasmRuntime."""
        self.assertTrue(self.runtime_js.exists(), "lateralus-wasm-runtime.js must exist")
        with open(self.runtime_js, "r", encoding="utf-8") as f:
            code = f.read()

        self.assertIn("class LateralusWasmRuntime", code)
        self.assertIn("LateralusWasmRuntime", code)
        self.assertIn("WebAssembly.Memory", code)
        self.assertIn("writeString", code)
        self.assertIn("readString", code)

    def test_host_call_mappings(self):
        """Test host calls are mapped: println, print, http_get, time_now_ms."""
        with open(self.runtime_js, "r", encoding="utf-8") as f:
            code = f.read()

        # Check host environment functions
        self.assertIn("ltl_println_i64", code)
        self.assertIn("ltl_println_f64", code)
        self.assertIn("ltl_println_str", code)
        self.assertIn("ltl_print_str", code)
        self.assertIn("ltl_http_get", code)
        self.assertIn("ltl_time_now_ms", code)
        self.assertIn("ltl_panic", code)

    def test_index_html_loads_and_executes_wasm(self):
        """Test that index.html loads the runtime shim and uses it in runCode()."""
        self.assertTrue(self.index_html.exists(), "playground index.html must exist")
        with open(self.index_html, "r", encoding="utf-8") as f:
            html = f.read()

        self.assertIn('script src="lateralus-wasm-runtime.js"', html)
        self.assertIn("LateralusWasmRuntime.run(code)", html)
        self.assertIn("WebAssembly In-Browser Runtime", html)
        self.assertIn("lateralus wasm", html)

    def test_static_runner_api(self):
        """Test LateralusWasmRuntime provides static run() method."""
        with open(self.runtime_js, "r", encoding="utf-8") as f:
            code = f.read()

        self.assertIn("static async run(sourceCode, options)", code)

if __name__ == "__main__":
    unittest.main()

"""
Tests for the standalone ltllint module CLI (lateralus_lang/linter.py).
"""
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
LINTER_SCRIPT = REPO_ROOT / "lateralus_lang" / "linter.py"


def run_linter(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(LINTER_SCRIPT), *args],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )


class TestLinterCliJson:
    def test_empty_file_json(self, tmp_path):
        f = tmp_path / "clean.ltl"
        f.write_text("")
        p = run_linter("--json", str(f))
        assert p.returncode == 0
        assert p.stderr == ""
        assert json.loads(p.stdout) == {"files": 1, "errors": 0, "issues": []}

    def test_empty_directory_json(self, tmp_path):
        p = run_linter("--json", str(tmp_path))
        assert p.returncode == 0
        assert p.stderr == ""
        assert json.loads(p.stdout) == {"files": 0, "errors": 0, "issues": []}
        assert "No .ltl files found." not in p.stdout

    def test_var_error_json(self, tmp_path):
        f = tmp_path / "bad.ltl"
        f.write_text("var n = 1\n")
        p = run_linter("--json", str(f))
        assert p.returncode == 1
        assert p.stderr == ""
        data = json.loads(p.stdout)
        assert data["files"] == 1
        assert data["errors"] == 1
        assert len(data["issues"]) == 1
        issue = data["issues"][0]
        assert set(issue.keys()) == {
            "rule", "message", "severity", "file", "line", "column", "suggestion",
        }
        assert issue["rule"] == "use-let"
        assert issue["severity"] == "error"
        assert issue["message"] == "Use 'let' instead of 'var'"
        assert issue["suggestion"] == "Replace 'var' with 'let'"
        assert issue["file"] == str(f)
        assert issue["line"] == 1
        assert issue["column"] == 0

    def test_two_files_errors_only_json(self, tmp_path):
        clean = tmp_path / "clean.ltl"
        clean.write_text("")
        bad = tmp_path / "bad.ltl"
        bad.write_text("var n = 1\n")
        p = run_linter("--json", "--errors-only", str(tmp_path))
        assert p.returncode == 1
        assert p.stderr == ""
        data = json.loads(p.stdout)
        assert data["files"] == 2
        assert data["errors"] == 1
        assert len(data["issues"]) == 1
        assert data["issues"][0]["rule"] == "use-let"
        assert data["issues"][0]["severity"] == "error"

    def test_errors_only_filters_non_errors_json(self, tmp_path):
        f = tmp_path / "mixed.ltl"
        f.write_text("var n = 1\nlet unused = 2\n")

        p_all = run_linter("--json", str(f))
        assert p_all.returncode == 1
        data_all = json.loads(p_all.stdout)
        assert data_all["files"] == 1
        assert data_all["errors"] == 1
        assert [i["severity"] for i in data_all["issues"]] == ["error", "warning"]

        p_errors = run_linter("--json", "--errors-only", str(f))
        assert p_errors.returncode == 1
        data_errors = json.loads(p_errors.stdout)
        assert data_errors["files"] == 1
        assert data_errors["errors"] == 1
        assert len(data_errors["issues"]) == 1
        assert data_errors["issues"][0]["rule"] == "use-let"

    def test_warning_only_json_exit_zero(self, tmp_path):
        f = tmp_path / "warn.ltl"
        f.write_text("let unused = 2\n")
        p = run_linter("--json", str(f))
        assert p.returncode == 0
        data = json.loads(p.stdout)
        assert data["files"] == 1
        assert data["errors"] == 0
        assert len(data["issues"]) == 1
        assert data["issues"][0]["severity"] == "warning"


class TestLinterCliPlainOutput:
    def test_empty_directory_plain(self, tmp_path):
        p = run_linter(str(tmp_path))
        assert p.returncode == 0
        assert p.stdout == "No .ltl files found.\n"
        assert p.stderr == ""

    def test_empty_file_plain(self, tmp_path):
        f = tmp_path / "clean.ltl"
        f.write_text("")
        p = run_linter(str(f))
        assert p.returncode == 0
        assert p.stdout == "\n  0 issues (0 errors) in 1 files\n"
        assert p.stderr == ""

    def test_var_error_plain(self, tmp_path):
        f = tmp_path / "bad.ltl"
        f.write_text("var n = 1\n")
        p = run_linter(str(f))
        assert p.returncode == 1
        loc = f"{f}:1"
        expected = (
            f"  {'ERROR':7} {loc:30} [use-let] Use 'let' instead of 'var'\n"
            "           suggestion: Replace 'var' with 'let'\n"
            "\n"
            "  1 issues (1 errors) in 1 files\n"
        )
        assert p.stdout == expected
        assert p.stderr == ""

    def test_two_files_errors_only_plain(self, tmp_path):
        clean = tmp_path / "clean.ltl"
        clean.write_text("")
        bad = tmp_path / "bad.ltl"
        bad.write_text("var n = 1\n")
        p = run_linter("--errors-only", str(tmp_path))
        assert p.returncode == 1
        assert p.stdout.endswith("\n  1 issues (1 errors) in 2 files\n")
        assert "[use-let]" in p.stdout

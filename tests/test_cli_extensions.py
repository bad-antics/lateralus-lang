"""
tests/test_cli_extensions.py — Tests for CLI extension commands
"""
from types import SimpleNamespace

from lateralus_lang.cli_extensions import (
    cmd_bench,
    cmd_compile,
    cmd_decompile,
    cmd_doc,
    cmd_engines,
    cmd_hash,
    cmd_inspect,
    register_subcommands,
)

SAMPLE_LTL = '''
fn greet(name: str) -> str {
    return "Hello, " + name + "!"
}

fn main() {
    let msg = greet("LATERALUS")
    println(msg)
}
'''

SAMPLE_LTLML = '''---
title: Test
author: Test Author
---

# Test Heading

A paragraph with **bold** text.
'''


class TestCmdCompile:
    def test_compile_success(self, tmp_path):
        src = tmp_path / "test.ltl"
        src.write_text(SAMPLE_LTL)
        out = tmp_path / "test.ltlc"

        args = SimpleNamespace(
            file=str(src),
            output=str(out),
            no_compress=False,
            debug=False,
            sign_key=None,
        )
        result = cmd_compile(args)
        assert result == 0
        assert out.exists()
        assert out.stat().st_size > 0

    def test_compile_missing_file(self):
        args = SimpleNamespace(
            file="/nonexistent/path.ltl",
            output=None,
            no_compress=False,
            debug=False,
            sign_key=None,
        )
        result = cmd_compile(args)
        assert result == 1

    def test_compile_with_debug(self, tmp_path):
        src = tmp_path / "debug.ltl"
        src.write_text(SAMPLE_LTL)

        args = SimpleNamespace(
            file=str(src),
            output=None,
            no_compress=False,
            debug=True,
            sign_key=None,
        )
        result = cmd_compile(args)
        assert result == 0

    def test_compile_with_signing(self, tmp_path):
        src = tmp_path / "signed.ltl"
        src.write_text(SAMPLE_LTL)

        args = SimpleNamespace(
            file=str(src),
            output=None,
            no_compress=False,
            debug=False,
            sign_key="my-secret-key",
        )
        result = cmd_compile(args)
        assert result == 0


class TestCmdDecompile:
    def test_decompile_success(self, tmp_path):
        # First compile
        src = tmp_path / "original.ltl"
        src.write_text(SAMPLE_LTL)
        ltlc = tmp_path / "original.ltlc"

        compile_args = SimpleNamespace(
            file=str(src), output=str(ltlc),
            no_compress=False, debug=False, sign_key=None,
        )
        cmd_compile(compile_args)

        # Then decompile
        out = tmp_path / "recovered.ltl"
        decompile_args = SimpleNamespace(
            file=str(ltlc), output=str(out), sign_key=None,
        )
        result = cmd_decompile(decompile_args)
        assert result == 0
        assert out.exists()
        content = out.read_text()
        assert "greet" in content

    def test_decompile_missing_file(self):
        args = SimpleNamespace(
            file="/nonexistent/file.ltlc",
            output=None,
            sign_key=None,
        )
        result = cmd_decompile(args)
        assert result == 1


class TestCmdInspect:
    def test_inspect_success(self, tmp_path):
        src = tmp_path / "inspect.ltl"
        src.write_text(SAMPLE_LTL)
        ltlc = tmp_path / "inspect.ltlc"

        compile_args = SimpleNamespace(
            file=str(src), output=str(ltlc),
            no_compress=False, debug=True, sign_key=None,
        )
        cmd_compile(compile_args)

        inspect_args = SimpleNamespace(file=str(ltlc), json=False)
        result = cmd_inspect(inspect_args)
        assert result == 0

    def test_inspect_json(self, tmp_path, capsys):
        src = tmp_path / "json_inspect.ltl"
        src.write_text(SAMPLE_LTL)
        ltlc = tmp_path / "json_inspect.ltlc"

        compile_args = SimpleNamespace(
            file=str(src), output=str(ltlc),
            no_compress=False, debug=False, sign_key=None,
        )
        cmd_compile(compile_args)

        inspect_args = SimpleNamespace(file=str(ltlc), json=True)
        result = cmd_inspect(inspect_args)
        assert result == 0

        import json
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert "format" in data


class TestCmdDoc:
    def test_doc_success(self, tmp_path):
        src = tmp_path / "test.ltlml"
        src.write_text(SAMPLE_LTLML)
        out = tmp_path / "test.html"

        args = SimpleNamespace(file=str(src), output=str(out))
        result = cmd_doc(args)
        assert result == 0
        assert out.exists()
        content = out.read_text()
        assert "<h1" in content

    def test_doc_missing_file(self):
        args = SimpleNamespace(file="/nonexistent/doc.ltlml", output=None)
        result = cmd_doc(args)
        assert result == 1


class TestCmdEngines:
    def test_engines_command(self):
        args = SimpleNamespace()
        result = cmd_engines(args)
        assert result == 0


class TestCmdHash:
    def test_hash_string(self):
        args = SimpleNamespace(file=None, string="hello world", algorithm="sha256")
        result = cmd_hash(args)
        assert result == 0

    def test_hash_file(self, tmp_path):
        f = tmp_path / "hashme.txt"
        f.write_text("test content")

        args = SimpleNamespace(file=str(f), string=None, algorithm="sha256")
        result = cmd_hash(args)
        assert result == 0

    def test_hash_missing_file(self):
        args = SimpleNamespace(file="/nonexistent/file.txt", string=None, algorithm="sha256")
        result = cmd_hash(args)
        assert result == 1


class TestCmdBench:
    def test_bench_success_reproducer(self, tmp_path, capsys):
        src = tmp_path / "bench_min.ltl"
        src.write_text("fn main() { return 1 }\n", encoding="utf-8")

        args = SimpleNamespace(file=str(src), iterations=2, verbose=True)
        result = cmd_bench(args)
        captured = capsys.readouterr()

        assert result == 0
        assert captured.err == ""
        assert "Results (2 successful runs):" in captured.out
        assert "Run 1:" in captured.out
        assert "Run 2:" in captured.out
        assert "Average :" in captured.out
        assert "Median  :" in captured.out
        assert "Min     :" in captured.out
        assert "Max     :" in captured.out
        assert "Total   :" in captured.out

    def test_bench_sample_ltl(self, tmp_path):
        src = tmp_path / "sample.ltl"
        src.write_text(SAMPLE_LTL, encoding="utf-8")

        args = SimpleNamespace(file=str(src), iterations=2, verbose=False)
        result = cmd_bench(args)
        assert result == 0

    def test_bench_missing_file(self, capsys):
        args = SimpleNamespace(file="/nonexistent/bench.ltl", iterations=2, verbose=False)
        result = cmd_bench(args)
        captured = capsys.readouterr()

        assert result == 1
        assert "Error: File not found:" in captured.err

    def test_bench_invalid_source_fails(self, tmp_path, capsys):
        src = tmp_path / "broken.ltl"
        src.write_text("fn main( { @@@ invalid\n", encoding="utf-8")

        args = SimpleNamespace(file=str(src), iterations=2, verbose=False)
        result = cmd_bench(args)
        captured = capsys.readouterr()

        assert result == 1
        assert "ERROR -" in captured.err
        assert "All runs failed." in captured.err

    def test_bench_invalid_iterations(self, tmp_path, capsys):
        src = tmp_path / "iter.ltl"
        src.write_text("fn main() { return 1 }\n", encoding="utf-8")

        for bad_n in (0, -3):
            args = SimpleNamespace(file=str(src), iterations=bad_n, verbose=False)
            assert cmd_bench(args) == 1
            captured = capsys.readouterr()
            assert "Error: Iterations must be at least 1." in captured.err

    def test_bench_even_runs_true_median(self, tmp_path, monkeypatch, capsys):
        import lateralus_lang.cli_extensions as cli_ext
        from lateralus_lang.compiler import CompileResult, Compiler, Target

        src = tmp_path / "median.ltl"
        src.write_text("fn main() { return 1 }\n", encoding="utf-8")

        # Simulated elapsed durations: 4.0, 1.0, 3.0, 2.0 ms -> true median 2.500 ms
        ticks = iter([
            0, 4_000_000,
            10_000_000, 11_000_000,
            20_000_000, 23_000_000,
            30_000_000, 32_000_000,
        ])
        monkeypatch.setattr(cli_ext.time, "perf_counter_ns", lambda: next(ticks))
        monkeypatch.setattr(
            Compiler,
            "run_source",
            lambda self, source, filename="<source>", target=Target.PYTHON: CompileResult(
                ok=True, target=target, source_file=filename
            ),
        )

        args = SimpleNamespace(file=str(src), iterations=4, verbose=False)
        result = cmd_bench(args)
        captured = capsys.readouterr()

        assert result == 0
        assert "Results (4 successful runs):" in captured.out
        assert "Average : 2.500 ms" in captured.out
        assert "Median  : 2.500 ms" in captured.out
        assert "Min     : 1.000 ms" in captured.out
        assert "Max     : 4.000 ms" in captured.out
        assert "Total   : 10.000 ms" in captured.out


class TestRegisterSubcommands:
    def test_register_all(self):
        import argparse
        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers()
        register_subcommands(subparsers)

        # Verify all commands are registered by trying to parse them
        for cmd in ["compile", "decompile", "inspect", "doc", "engines", "hash", "bench"]:
            # Just make sure the subcommand exists; don't actually run it
            try:
                args = parser.parse_args([cmd, "--help"] if cmd == "engines" else [cmd, "test.ltl"])
                assert hasattr(args, "func"), f"Command {cmd} should have a func attribute"
            except SystemExit:
                pass  # --help causes SystemExit, that's fine

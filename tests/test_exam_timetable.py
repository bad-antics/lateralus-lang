"""Tests for the incremental exam timetable scoring reference and Lateralus port."""

from __future__ import annotations

import importlib.util
import itertools
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = REPO_ROOT / "examples" / "exam_timetable"
REFERENCE_PATH = EXAMPLES / "reference.py"
LTL_PATH = EXAMPLES / "exam_timetable.ltl"
TOOL_LTL_PATH = EXAMPLES / "exam_timetable_tool.ltl"
TIMING_PATH = EXAMPLES / "TIMING.md"

HAS_GCC = shutil.which("gcc") is not None


def _load_reference():
    spec = importlib.util.spec_from_file_location("exam_timetable_reference", REFERENCE_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ref = _load_reference()


def _run(
    cmd: list[str],
    *,
    env: dict[str, str] | None = None,
    input_text: str | None = None,
) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
    )


def _lateralus_cmd() -> tuple[list[str], dict[str, str]]:
    env = dict(os.environ)
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(REPO_ROOT) if not existing else f"{REPO_ROOT}{os.pathsep}{existing}"
    exe = shutil.which("lateralus")
    if exe:
        return [exe], env
    return [sys.executable, "-m", "lateralus_lang"], env


def _parse_ints(stdout: str) -> list[int]:
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    return [int(line) for line in lines]


def _parse_int_lines(stdout: str) -> list[int]:
    values = _parse_ints(stdout)
    assert len(values) == 7, f"expected 7 output lines, got {values!r}"
    return values


def _format_case_input(case, moves, verify_each: int = 0) -> str:
    tokens = [
        str(case.n_exams),
        str(case.n_periods),
        str(len(case.pairs)),
        str(len(moves)),
        str(verify_each),
    ]
    for a, b in case.pairs:
        tokens.extend((str(a), str(b)))
    tokens.extend(str(period) for period in case.initial_periods)
    for exam, period in moves:
        tokens.extend((str(exam), str(period)))
    return " ".join(tokens) + "\n"


def _reference_stdin_stdout(case, moves, verify_each: int = 0) -> str:
    proc = _run(
        [sys.executable, str(REFERENCE_PATH), "--stdin"],
        input_text=_format_case_input(case, moves, verify_each),
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _compile_ltl_to_binary(source: Path, tmp_path: Path, name: str) -> Path:
    lat_cmd, lat_env = _lateralus_cmd()
    c_file = tmp_path / f"{name}.c"
    binary = tmp_path / name
    compile_proc = _run([*lat_cmd, "c", str(source), "-o", str(c_file)], env=lat_env)
    assert compile_proc.returncode == 0, compile_proc.stderr
    assert c_file.is_file()
    gcc_proc = _run(
        ["gcc", "-O2", "-std=c99", "-o", str(binary), str(c_file), "-lm"]
    )
    assert gcc_proc.returncode == 0, gcc_proc.stderr
    assert binary.is_file()
    return binary


def _expected_incident_visits(case, moves) -> int:
    periods = list(case.initial_periods)
    degree = [0] * case.n_exams
    for a, b in case.pairs:
        degree[a] += 1
        degree[b] += 1
    visits = 0
    for exam, new_period in moves:
        if not ref.is_legal_move(case, exam, new_period):
            continue
        if periods[exam] == new_period:
            continue
        visits += degree[exam]
        periods[exam] = new_period
    return visits


def _reference_cli_output() -> str:
    proc = _run([sys.executable, str(REFERENCE_PATH)])
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


# ---------------------------------------------------------------------------
# Python reference semantics
# ---------------------------------------------------------------------------


def test_semantics_definitions():
    assert ref.is_clash(3, 3) == 1
    assert ref.is_clash(3, 4) == 0

    assert ref.is_back_to_back(3, 4) == 1
    assert ref.is_back_to_back(4, 3) == 1
    assert ref.is_back_to_back(3, 3) == 0
    assert ref.is_back_to_back(3, 5) == 0
    # Same period is a clash only, never back-to-back.
    assert (ref.is_clash(2, 2), ref.is_back_to_back(2, 2)) == (1, 0)

    case = ref.Case(n_exams=2, n_periods=4, pairs=((0, 1),), initial_periods=(2, 2))
    assert ref.full_score([2, 2], case.pairs) == (1, 0)
    assert ref.full_score([2, 3], case.pairs) == (0, 1)
    assert ref.full_score([2, 0], case.pairs) == (0, 0)


def test_small_case_incremental_matches_full_rescore():
    case = ref.Case(
        n_exams=4,
        n_periods=3,
        pairs=((0, 1), (0, 2), (1, 2), (2, 3), (0, 3)),
        initial_periods=(0, 0, 1, 2),
    )
    incidence = ref.build_incidence(case.n_exams, case.pairs)
    state = ref.initial_state(case)
    assert (state.clashes, state.back_to_back) == ref.full_score(
        state.periods, case.pairs
    )

    moves = [
        (0, 0),   # legal no-op (already in period 0)
        (0, 1),   # legal period change
        (4, 1),   # illegal exam index
        (-1, 0),  # illegal exam index
        (1, 3),   # illegal period index (n_periods == 3)
        (1, -1),  # illegal period index
        (1, 0),   # legal period change
        (2, 1),   # legal no-op (exam 2 is in period 1)
        (2, 2),   # legal period change
        (3, 1),   # legal period change
    ]

    for exam, new_period in moves:
        before_periods = list(state.periods)
        before_c, before_b = ref.full_score(state.periods, case.pairs)
        legal = ref.is_legal_move(case, exam, new_period)
        dc, db, checked = ref.score_move(state, incidence, case, exam, new_period)
        after_c, after_b = ref.full_score(state.periods, case.pairs)

        assert (after_c, after_b) == (state.clashes, state.back_to_back)
        assert (dc, db) == (after_c - before_c, after_b - before_b)

        if not legal:
            assert state.periods == before_periods
            assert (dc, db, checked) == (0, 0, 0)
        elif before_periods[exam] == new_period:
            assert state.periods == before_periods
            assert (dc, db, checked) == (0, 0, 0)
        else:
            assert checked == len(incidence[exam])
            assert state.periods[exam] == new_period

    assert state.moves_applied == 6
    assert state.moves_rejected == 4


def test_random_synthetic_cases_match_full_rescore():
    for seed in range(5):
        rng = random.Random(seed)
        n_exams = rng.randint(2, 9)
        n_periods = rng.randint(1, 5)
        all_pairs = list(itertools.combinations(range(n_exams), 2))
        n_pairs = rng.randint(0, len(all_pairs))
        pairs = tuple(sorted(rng.sample(all_pairs, n_pairs)))
        initial = tuple(rng.randrange(n_periods) for _ in range(n_exams))
        case = ref.Case(
            n_exams=n_exams,
            n_periods=n_periods,
            pairs=pairs,
            initial_periods=initial,
        )
        moves = list(ref.generate_moves(seed * 1000 + 7, 80, n_exams, n_periods))
        legal_rng = random.Random(seed + 99)
        moves += [
            (legal_rng.randrange(n_exams), legal_rng.randrange(n_periods))
            for _ in range(60)
        ]

        state, mismatches = ref.run_sequence(case, moves, check_each=True)
        assert mismatches == []
        assert (state.clashes, state.back_to_back) == ref.full_score(
            state.periods, case.pairs
        )
        assert state.moves_applied + state.moves_rejected == len(moves)
        assert state.pairs_checked == _expected_incident_visits(case, moves)
        if n_pairs:
            assert state.pairs_checked <= state.moves_applied * n_pairs


def test_only_incident_pairs_visited():
    target_pairs = ((0, 1), (0, 2))
    unrelated_pairs = (
        (4, 5),
        (5, 6),
        (6, 7),
        (7, 8),
        (8, 9),
        (9, 10),
        (10, 11),
        (4, 11),
        (5, 10),
        (6, 11),
        (4, 7),
        (8, 11),
    )
    pairs = target_pairs + unrelated_pairs
    case = ref.Case(
        n_exams=12,
        n_periods=12,
        pairs=pairs,
        initial_periods=tuple(range(12)),
    )
    incidence = ref.build_incidence(case.n_exams, case.pairs)
    state = ref.initial_state(case)

    incident_ids = {pair_id for _, pair_id in incidence[0]}
    unaffected_ids = set(range(len(pairs))) - incident_ids
    assert len(incident_ids) == 2
    assert len(unaffected_ids) == len(unrelated_pairs)

    visited: list[int] = []
    before_c, before_b = state.clashes, state.back_to_back
    dc, db, checked = ref.score_move(
        state, incidence, case, 0, 5, visited=visited
    )
    assert checked == 2 == len(incidence[0]) < len(pairs)
    assert set(visited) == incident_ids
    assert set(visited).isdisjoint(unaffected_ids)
    assert state.periods[0] == 5
    assert (state.clashes, state.back_to_back) == ref.full_score(
        state.periods, case.pairs
    )
    assert (dc, db) == (
        state.clashes - before_c,
        state.back_to_back - before_b,
    )

    # Exam 3 has no incident pairs: moving it must inspect nothing.
    visited = []
    dc0, db0, checked0 = ref.score_move(state, incidence, case, 3, 0, visited=visited)
    assert (dc0, db0, checked0) == (0, 0, 0)
    assert visited == []
    assert state.periods[3] == 0
    assert state.moves_applied == 2

    # Illegal move: rejected, nothing visited, state unchanged.
    visited = []
    snapshot = list(state.periods)
    assert ref.score_move(state, incidence, case, 0, 12, visited=visited) == (0, 0, 0)
    assert visited == []
    assert state.periods == snapshot
    assert state.moves_rejected == 1
    assert state.moves_applied == 2

    # Same-period move: applied no-op, nothing visited.
    visited = []
    assert ref.score_move(state, incidence, case, 0, 5, visited=visited) == (0, 0, 0)
    assert visited == []
    assert state.periods == snapshot
    assert state.moves_applied == 3
    assert state.moves_rejected == 1


def test_move_legality_and_noop():
    case = ref.Case(n_exams=3, n_periods=2, pairs=((0, 1), (1, 2)), initial_periods=(0, 1, 0))
    assert ref.is_legal_move(case, 0, 0)
    assert ref.is_legal_move(case, 2, 1)
    assert not ref.is_legal_move(case, -1, 0)
    assert not ref.is_legal_move(case, 3, 0)
    assert not ref.is_legal_move(case, 0, -1)
    assert not ref.is_legal_move(case, 0, 2)

    incidence = ref.build_incidence(case.n_exams, case.pairs)
    state = ref.initial_state(case)
    before = (list(state.periods), state.clashes, state.back_to_back)

    # Same-period move: legal no-op (applied, not rejected, no state change).
    assert ref.score_move(state, incidence, case, 0, 0) == (0, 0, 0)
    assert state.moves_applied == 1
    assert state.moves_rejected == 0
    assert state.pairs_checked == 0
    assert (state.periods, state.clashes, state.back_to_back) == before

    # Out-of-range moves are rejected and leave everything untouched.
    for exam, period in ((-1, 0), (3, 0), (1, -1), (1, 2)):
        assert ref.score_move(state, incidence, case, exam, period) == (0, 0, 0)
        assert (state.periods, state.clashes, state.back_to_back) == before
    assert state.moves_rejected == 4
    assert state.moves_applied == 1
    assert state.pairs_checked == 0


# ---------------------------------------------------------------------------
# Lateralus port: data, sequence, access pattern, interpreter, compiled C
# ---------------------------------------------------------------------------


def _parse_ltl_case_data(source: str):
    scalars = {}
    for match in re.finditer(
        r"^\s*let\s+(?:mut\s+)?([A-Za-z_]\w*)\s*=\s*(-?\d+)\s*$", source, re.MULTILINE
    ):
        scalars[match.group(1)] = int(match.group(2))
    arrays = {}
    for name in ("pair_a", "pair_b", "periods"):
        match = re.search(
            rf"^\s*let\s+(?:mut\s+)?{name}\s*=\s*\[([0-9,\s]+)\]", source, re.MULTILINE
        )
        assert match, f"array {name} not found in .ltl"
        arrays[name] = [int(part) for part in match.group(1).split(",") if part.strip()]
    return scalars, arrays


def test_lateralus_case_and_sequence_match_reference():
    source = LTL_PATH.read_text(encoding="utf-8")
    scalars, arrays = _parse_ltl_case_data(source)

    assert scalars["n_exams"] == ref.BENCH_CASE.n_exams == 30
    assert scalars["n_periods"] == ref.BENCH_CASE.n_periods == 8
    assert scalars["n_pairs"] == len(ref.BENCH_CASE.pairs) == 180
    assert scalars["n_moves"] == ref.N_MOVES == 50000
    assert scalars["lcg_mod"] == ref.LCG_MOD == 2147483648
    assert scalars["lcg_mul"] == ref.LCG_MUL == 1103515245
    assert scalars["lcg_inc"] == ref.LCG_INC == 12345
    assert scalars["lcg_seed"] == ref.LCG_SEED == 20261220
    assert scalars["checksum_mul"] == ref.CHECKSUM_MUL == 131
    assert scalars["checksum_mod"] == ref.CHECKSUM_MOD == 1000000007

    assert tuple(arrays["pair_a"]) == ref.PAIR_A
    assert tuple(arrays["pair_b"]) == ref.PAIR_B
    assert tuple(arrays["periods"]) == ref.INITIAL_PERIODS
    assert len(arrays["pair_a"]) == len(arrays["pair_b"]) == 180
    assert len(arrays["periods"]) == 30
    assert tuple(zip(arrays["pair_a"], arrays["pair_b"])) == ref.BENCH_CASE.pairs
    assert tuple(arrays["periods"]) == ref.BENCH_CASE.initial_periods
    for a, b in zip(arrays["pair_a"], arrays["pair_b"]):
        assert 0 <= a < b < scalars["n_exams"]

    # LCG/checksum formula parity on a deterministic prefix.
    prefix = list(
        ref.generate_moves(
            ref.LCG_SEED, 500, ref.BENCH_CASE.n_exams, ref.BENCH_CASE.n_periods
        )
    )
    state = ref.LCG_SEED
    checksum = 0
    replayed = []
    for _ in range(500):
        state = (state * ref.LCG_MUL + ref.LCG_INC) % ref.LCG_MOD
        exam = state % (ref.BENCH_CASE.n_exams + 2) - 1
        state = (state * ref.LCG_MUL + ref.LCG_INC) % ref.LCG_MOD
        new_period = state % (ref.BENCH_CASE.n_periods + 1)
        replayed.append((exam, new_period))
        checksum = (
            checksum * ref.CHECKSUM_MUL + (exam + 1) * 1000 + new_period
        ) % ref.CHECKSUM_MOD
    assert replayed == prefix
    assert checksum == ref.move_checksum(prefix)


def test_lateralus_move_loop_only_iterates_incident_range():
    source = LTL_PATH.read_text(encoding="utf-8")
    start = source.index("while m < n_moves")
    end = source.index("// Independent full rescore")
    move_loop = source[start:end]
    assert "adj_start[exam]" in move_loop
    assert "adj_start[exam + 1]" in move_loop
    assert "while j < end" in move_loop
    assert "pairs_checked = pairs_checked + 1" in move_loop
    assert "while i < n_pairs" not in move_loop
    assert "while k < n_pairs" not in move_loop


def test_reference_cli_output():
    stdout = _reference_cli_output()
    values = _parse_int_lines(stdout)
    state, self_check_failures, checksum = ref.run_benchmark()
    expected = [
        state.clashes,
        state.back_to_back,
        state.pairs_checked,
        state.moves_applied,
        state.moves_rejected,
        self_check_failures,
        checksum,
    ]
    assert values == expected
    assert values[5] == 0

    moves = list(
        ref.generate_moves(
            ref.LCG_SEED, ref.N_MOVES, ref.BENCH_CASE.n_exams, ref.BENCH_CASE.n_periods
        )
    )
    assert values[2] == _expected_incident_visits(ref.BENCH_CASE, moves)
    assert values[2] < values[3] * len(ref.BENCH_CASE.pairs)
    assert values[6] == ref.move_checksum(moves)


def test_lateralus_interpreter_matches_reference_prefix(tmp_path):
    source = LTL_PATH.read_text(encoding="utf-8")
    needle = "let n_moves = 50000"
    assert source.count(needle) == 1
    reduced = source.replace(needle, "let n_moves = 200")
    tmp_ltl = tmp_path / "exam_timetable_200.ltl"
    tmp_ltl.write_text(reduced, encoding="utf-8")

    proc = _run([sys.executable, "-m", "lateralus_lang", "run", str(tmp_ltl)])
    assert proc.returncode == 0, proc.stderr

    state, self_check_failures, checksum = ref.run_benchmark(n_moves=200)
    expected = "\n".join(
        str(value)
        for value in (
            state.clashes,
            state.back_to_back,
            state.pairs_checked,
            state.moves_applied,
            state.moves_rejected,
            self_check_failures,
            checksum,
        )
    )
    assert proc.stdout.strip() == expected
    assert self_check_failures == 0


@pytest.mark.skipif(not HAS_GCC, reason="GCC not installed")
def test_lateralus_c_compile_and_run_matches_reference(tmp_path):
    lat_cmd, lat_env = _lateralus_cmd()
    c_file = tmp_path / "exam_timetable.c"
    binary = tmp_path / "exam_timetable"

    compile_proc = _run(
        [*lat_cmd, "c", str(LTL_PATH), "-o", str(c_file)], env=lat_env
    )
    assert compile_proc.returncode == 0, compile_proc.stderr
    assert c_file.is_file()

    gcc_proc = _run(
        ["gcc", "-O2", "-std=c99", "-o", str(binary), str(c_file), "-lm"]
    )
    assert gcc_proc.returncode == 0, gcc_proc.stderr
    assert binary.is_file()

    run_proc = _run([str(binary)])
    assert run_proc.returncode == 0, run_proc.stderr

    reference_stdout = _reference_cli_output()
    assert run_proc.stdout == reference_stdout
    values = _parse_int_lines(run_proc.stdout)
    assert values[5] == 0
    moves = list(
        ref.generate_moves(
            ref.LCG_SEED, ref.N_MOVES, ref.BENCH_CASE.n_exams, ref.BENCH_CASE.n_periods
        )
    )
    assert values[2] == _expected_incident_visits(ref.BENCH_CASE, moves)
    assert values[2] < values[3] * len(ref.BENCH_CASE.pairs)


@pytest.mark.skipif(not HAS_GCC, reason="GCC not installed")
def test_tool_accepts_second_and_arbitrary_synthetic_cases(tmp_path):
    binary = _compile_ltl_to_binary(TOOL_LTL_PATH, tmp_path, "exam_timetable_tool")

    second_case = ref.Case(
        n_exams=5,
        n_periods=3,
        pairs=((0, 1), (0, 2), (1, 3), (2, 4), (3, 4), (0, 4)),
        initial_periods=(0, 1, 2, 0, 2),
    )
    second_moves = [
        (0, 1),
        (0, 0),
        (1, 2),
        (2, 1),
        (4, 0),
        (3, 2),
        (-1, 1),
        (1, -1),
        (5, 0),
        (0, 3),
        (0, 1),
    ]

    rng = random.Random(20261220)
    n_exams, n_periods = 12, 5
    all_pairs = list(itertools.combinations(range(n_exams), 2))
    random_case = ref.Case(
        n_exams=n_exams,
        n_periods=n_periods,
        pairs=tuple(sorted(rng.sample(all_pairs, 20))),
        initial_periods=tuple(rng.randrange(n_periods) for _ in range(n_exams)),
    )
    random_moves = [
        (rng.randrange(-2, n_exams + 2), rng.randrange(-2, n_periods + 2))
        for _ in range(250)
    ]

    bench_prefix = list(
        ref.generate_moves(
            ref.LCG_SEED, 200, ref.BENCH_CASE.n_exams, ref.BENCH_CASE.n_periods
        )
    )

    for case, moves in (
        (second_case, second_moves),
        (random_case, random_moves),
        (ref.BENCH_CASE, bench_prefix),
    ):
        for verify_each in (0, 1):
            input_text = _format_case_input(case, moves, verify_each)
            proc = _run([str(binary)], input_text=input_text)
            assert proc.returncode == 0, proc.stderr
            assert proc.stdout == _reference_stdin_stdout(case, moves, verify_each)

            if verify_each:
                state, mismatch_count, digest = ref.run_checked(case, moves)
            else:
                state = ref.run_sequence(case, moves)
                mismatch_count, digest = 0, 0
            expected = [
                state.clashes,
                state.back_to_back,
                state.pairs_checked,
                state.moves_applied,
                state.moves_rejected,
                0,
                ref.move_checksum(moves),
            ]
            if verify_each:
                expected.extend([mismatch_count, digest])
            assert _parse_ints(proc.stdout) == expected


@pytest.mark.skipif(not HAS_GCC, reason="GCC not installed")
def test_lateralus_verify_each_mode_matches_reference(tmp_path):
    source = LTL_PATH.read_text(encoding="utf-8")
    needle = "let verify_each = 0"
    assert source.count(needle) == 1
    verify_ltl = tmp_path / "exam_timetable_verify.ltl"
    verify_ltl.write_text(source.replace(needle, "let verify_each = 1"), encoding="utf-8")
    binary = _compile_ltl_to_binary(verify_ltl, tmp_path, "exam_timetable_verify")

    proc = _run([str(binary)])
    assert proc.returncode == 0, proc.stderr
    values = _parse_ints(proc.stdout)
    assert len(values) == 9

    moves = list(
        ref.generate_moves(
            ref.LCG_SEED, ref.N_MOVES, ref.BENCH_CASE.n_exams, ref.BENCH_CASE.n_periods
        )
    )
    state, mismatch_count, digest = ref.run_checked(ref.BENCH_CASE, moves)
    full_c, full_b = ref.full_score(state.periods, ref.BENCH_CASE.pairs)
    assert (full_c, full_b) == (state.clashes, state.back_to_back)
    expected = [
        state.clashes,
        state.back_to_back,
        state.pairs_checked,
        state.moves_applied,
        state.moves_rejected,
        0,
        ref.move_checksum(moves),
        mismatch_count,
        digest,
    ]
    assert values == expected
    assert values[7:] == [0, 866131609]


@pytest.mark.skipif(not HAS_GCC, reason="GCC not installed")
def test_verify_each_detects_transient_error_cancelled_by_final_state(tmp_path):
    source = LTL_PATH.read_text(encoding="utf-8")
    assert source.count("let verify_each = 0") == 1
    assert source.count("let n_moves = 50000") == 1
    reduced = source.replace("let verify_each = 0", "let verify_each = 1")
    reduced = reduced.replace("let n_moves = 50000", "let n_moves = 500")
    needle = "        }\n        m = m + 1\n    }\n\n    // Independent full rescore"
    assert reduced.count(needle) == 1
    injected = (
        "        }\n"
        "        if m == 5 { total_clashes = total_clashes + 1 }\n"
        "        if m == 6 { total_clashes = total_clashes - 1 }\n"
        "        m = m + 1\n    }\n\n    // Independent full rescore"
    )
    glitch_ltl = tmp_path / "exam_timetable_glitch.ltl"
    glitch_ltl.write_text(reduced.replace(needle, injected), encoding="utf-8")
    binary = _compile_ltl_to_binary(glitch_ltl, tmp_path, "exam_timetable_glitch")

    proc = _run([str(binary)])
    assert proc.returncode == 0, proc.stderr
    values = _parse_ints(proc.stdout)
    assert len(values) == 9

    moves = list(
        ref.generate_moves(ref.LCG_SEED, 500, ref.BENCH_CASE.n_exams, ref.BENCH_CASE.n_periods)
    )
    clean_state, clean_mismatches, clean_digest = ref.run_checked(ref.BENCH_CASE, moves)
    assert clean_mismatches == 0
    assert (clean_state.clashes, clean_state.back_to_back) == ref.full_score(
        clean_state.periods, ref.BENCH_CASE.pairs
    )
    assert values[5] == 0
    assert values[6] == ref.move_checksum(moves)
    assert values[7] > 0
    assert values[8] != clean_digest

    # The Python per-move verifier also detects a transient error that is
    # cancelled before the final state.
    original_score_move = ref.score_move
    call_count = 0

    def flaky_score_move(state, incidence, case, exam, new_period, visited=None):
        nonlocal call_count
        call_count += 1
        result = original_score_move(
            state, incidence, case, exam, new_period, visited=visited
        )
        if call_count == 6:
            state.clashes += 1
        elif call_count == 7:
            state.clashes -= 1
        return result

    try:
        ref.score_move = flaky_score_move
        py_state, py_mismatches, py_digest = ref.run_checked(
            ref.BENCH_CASE, moves[:20]
        )
    finally:
        ref.score_move = original_score_move
    assert py_mismatches > 0
    assert (py_state.clashes, py_state.back_to_back) == ref.full_score(
        py_state.periods, ref.BENCH_CASE.pairs
    )
    assert py_digest != 0


# ---------------------------------------------------------------------------
# Timing report and README status
# ---------------------------------------------------------------------------


def test_timing_report_has_required_fields():
    report = TIMING_PATH.read_text(encoding="utf-8")
    lower = report.lower()

    for token in (
        "n_exams = 30",
        "n_periods = 8",
        "n_pairs = 180",
        "n_moves = 50000",
        "seed = 20261220",
        "2147483648",
        "1103515245",
        "12345",
        "183456675",
    ):
        assert token in report, f"missing timing input token: {token}"

    assert re.search(r"excluded from (all )?timing", lower)
    assert "lateralus c" in lower
    assert "gcc" in lower
    assert "-o2 -std=c99" in lower
    assert "time.perf_counter()" in report
    assert "seconds" in lower
    assert "fresh process" in lower
    assert "byte-identical" in lower
    assert "warmup" in lower
    assert re.search(r"warmup runs per backend \(discarded\):\s*\d+", lower)
    assert re.search(r"timed runs per backend:\s*\d+", lower)
    assert "interleav" in lower
    assert "measurement order" in lower
    assert re.search(r"warmup 1:\s*`python` then `lateralus-c`", lower)
    assert re.search(r"timed run 1:\s*`python` then `lateralus-c`", lower)
    assert re.search(r"timed run 2:\s*`lateralus-c` then `python`", lower)
    assert f"| Working directory | {REPO_ROOT} |" in report

    # Per-run samples table: all runs listed for both backends, in seconds.
    rows = re.findall(
        r"^\|\s*(\d+)\s*\|\s*([0-9]+\.[0-9]+)\s*\|\s*([0-9]+\.[0-9]+)\s*\|$",
        report,
        re.MULTILINE,
    )
    assert len(rows) >= 5
    run_numbers = [int(row[0]) for row in rows]
    assert run_numbers == list(range(1, len(rows) + 1))
    py_samples = [float(row[1]) for row in rows]
    c_samples = [float(row[2]) for row in rows]
    assert all(value > 0 for value in py_samples + c_samples)

    summary_match = re.search(
        r"^\|\s*`python`\s*\|\s*([0-9]+\.[0-9]+)\s*\|\s*([0-9]+\.[0-9]+)\s*\|"
        r"\s*([0-9]+\.[0-9]+)\s*\|\s*([0-9]+\.[0-9]+)\s*\|",
        report,
        re.MULTILINE,
    )
    assert summary_match, "python summary row missing"
    summary_py = [float(x) for x in summary_match.groups()]
    assert summary_py[0] == pytest.approx(min(py_samples), abs=1e-6)
    assert summary_py[1] == pytest.approx(statistics.median(py_samples), abs=1e-6)

    summary_c_match = re.search(
        r"^\|\s*`lateralus-c`\s*\|\s*([0-9]+\.[0-9]+)\s*\|\s*([0-9]+\.[0-9]+)\s*\|"
        r"\s*([0-9]+\.[0-9]+)\s*\|\s*([0-9]+\.[0-9]+)\s*\|",
        report,
        re.MULTILINE,
    )
    assert summary_c_match, "lateralus-c summary row missing"
    summary_c = [float(x) for x in summary_c_match.groups()]
    assert summary_c[0] == pytest.approx(min(c_samples), abs=1e-6)
    assert summary_c[1] == pytest.approx(statistics.median(c_samples), abs=1e-6)
    assert "min" in lower and "median" in lower

    for env_key in ("generated at", "platform", "processor", "cpu count", "python", "gcc", "lateralus"):
        assert env_key in lower, f"missing environment field: {env_key}"

    assert "synthetic" in lower
    assert "no real pupil" in lower

    values = _parse_int_lines(_reference_cli_output())
    assert "\n".join(str(v) for v in values) in report
    assert "exit code" in lower


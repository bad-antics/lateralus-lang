"""Compact Python reference for incremental exam timetable scoring.

Synthetic timetables only; no real pupil/candidate data is used.

Semantics (mirrored by exam_timetable.ltl and documented in README.md):
  - exams are 0..n_exams-1; periods are 0..n_periods-1
  - pairs are unique (a, b) with a < b that share candidates
  - clash(a, b)        iff period[a] == period[b]
  - back_to_back(a, b) iff |period[a] - period[b]| == 1
  - a move is (exam, new_period); legal iff both indices are in range
  - an illegal move is rejected (state unchanged, no pairs checked)
  - a legal move to the current period is a no-op (applied, no pairs checked)
  - otherwise only pairs incident to `exam` are inspected for the delta
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

LCG_MOD = 2147483648
LCG_MUL = 1103515245
LCG_INC = 12345
LCG_SEED = 20261220
CHECKSUM_MUL = 131
CHECKSUM_MOD = 1000000007
N_MOVES = 50000
STEP_DIGEST_MUL = 1000003
STEP_DIGEST_CLASH_COEF = 1009


@dataclass(frozen=True)
class Case:
    n_exams: int
    n_periods: int
    pairs: tuple[tuple[int, int], ...]
    initial_periods: tuple[int, ...]


@dataclass
class State:
    periods: list[int]
    clashes: int
    back_to_back: int
    pairs_checked: int = 0
    moves_applied: int = 0
    moves_rejected: int = 0


# Synthetic benchmark case (fixed-seed random data, no real pupils).
PAIR_A = (
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
    2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
    3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,
    4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4,
    5, 5, 5, 5, 5, 5, 5, 5, 5, 5,
    6, 6, 6, 6, 6, 6, 6,
    7, 7, 7, 7, 7, 7, 7, 7,
    8, 8, 8, 8, 8,
    9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9,
    10, 10, 10, 10, 10, 10, 10,
    11, 11, 11, 11, 11, 11,
    12, 12, 12, 12, 12, 12, 12,
    13, 13, 13, 13, 13,
    14, 14, 14, 14,
    15, 15, 15,
    16, 16, 16, 16, 16,
    17, 17, 17, 17,
    18, 18, 18, 18, 18, 18, 18, 18, 18, 18,
    19, 19, 19, 19, 19, 19,
    20, 20,
    21, 21,
    22, 22, 22,
    23,
    24,
    25,
    26, 26,
    27,
    28,
)
PAIR_B = (
    1, 7, 8, 9, 10, 12, 13, 14, 17, 18, 20, 22, 23, 28,
    6, 8, 10, 11, 15, 16, 17, 18, 19, 20, 21, 22, 25, 29,
    3, 5, 7, 9, 10, 12, 14, 15, 16, 17, 21, 24, 26, 29,
    5, 6, 7, 9, 10, 11, 18, 21, 22, 23, 26,
    5, 8, 10, 11, 12, 14, 15, 17, 19, 20, 21, 23, 25, 26, 28,
    12, 16, 19, 21, 22, 23, 25, 27, 28, 29,
    7, 11, 13, 20, 22, 28, 29,
    8, 9, 11, 14, 17, 18, 24, 29,
    14, 17, 21, 25, 28,
    10, 11, 13, 15, 21, 22, 24, 25, 27, 28, 29,
    12, 13, 14, 19, 21, 23, 25,
    17, 22, 25, 26, 27, 28,
    13, 15, 17, 18, 19, 22, 26,
    18, 22, 23, 25, 26,
    15, 21, 24, 28,
    23, 25, 26,
    17, 19, 23, 27, 28,
    18, 21, 25, 27,
    19, 20, 21, 22, 23, 24, 25, 26, 27, 29,
    22, 23, 24, 25, 27, 28,
    26, 28,
    25, 28,
    24, 27, 29,
    25,
    29,
    29,
    28, 29,
    28,
    29,
)
INITIAL_PERIODS = (
    1, 1, 5, 4, 5, 0, 7, 0, 1, 4,
    7, 6, 4, 1, 1, 6, 1, 3, 1, 0,
    3, 2, 3, 5, 1, 3, 7, 1, 6, 2,
)

BENCH_CASE = Case(
    n_exams=30,
    n_periods=8,
    pairs=tuple(zip(PAIR_A, PAIR_B)),
    initial_periods=INITIAL_PERIODS,
)


def is_clash(p1: int, p2: int) -> int:
    return 1 if p1 == p2 else 0


def is_back_to_back(p1: int, p2: int) -> int:
    return 1 if abs(p1 - p2) == 1 else 0


def is_legal_move(case: Case, exam: int, new_period: int) -> bool:
    return 0 <= exam < case.n_exams and 0 <= new_period < case.n_periods


def full_score(periods: list[int], pairs: tuple[tuple[int, int], ...]) -> tuple[int, int]:
    clashes = 0
    back_to_back = 0
    for a, b in pairs:
        pa = periods[a]
        pb = periods[b]
        clashes += is_clash(pa, pb)
        back_to_back += is_back_to_back(pa, pb)
    return clashes, back_to_back


def build_incidence(
    n_exams: int, pairs: tuple[tuple[int, int], ...]
) -> list[list[tuple[int, int]]]:
    incidence: list[list[tuple[int, int]]] = [[] for _ in range(n_exams)]
    for pair_id, (a, b) in enumerate(pairs):
        incidence[a].append((b, pair_id))
        incidence[b].append((a, pair_id))
    return incidence


def pair_deltas(old_p: int, new_p: int, other_p: int) -> tuple[int, int]:
    delta_clash = is_clash(new_p, other_p) - is_clash(old_p, other_p)
    delta_b2b = is_back_to_back(new_p, other_p) - is_back_to_back(old_p, other_p)
    return delta_clash, delta_b2b


def initial_state(case: Case) -> State:
    periods = list(case.initial_periods)
    clashes, back_to_back = full_score(periods, case.pairs)
    return State(periods=periods, clashes=clashes, back_to_back=back_to_back)


def score_move(
    state: State,
    incidence: list[list[tuple[int, int]]],
    case: Case,
    exam: int,
    new_period: int,
    visited: list[int] | None = None,
) -> tuple[int, int, int]:
    """Apply one candidate move incrementally.

    Returns (delta_clash, delta_back_to_back, pairs_checked_this_move).
    Only pairs incident to `exam` are visited; unaffected pairs are skipped.
    """
    if not is_legal_move(case, exam, new_period):
        state.moves_rejected += 1
        return 0, 0, 0
    old_p = state.periods[exam]
    if old_p == new_period:
        state.moves_applied += 1
        return 0, 0, 0
    delta_clash = 0
    delta_b2b = 0
    checked = 0
    for other, pair_id in incidence[exam]:
        if visited is not None:
            visited.append(pair_id)
        dc, db = pair_deltas(old_p, new_period, state.periods[other])
        delta_clash += dc
        delta_b2b += db
        checked += 1
    state.periods[exam] = new_period
    state.clashes += delta_clash
    state.back_to_back += delta_b2b
    state.pairs_checked += checked
    state.moves_applied += 1
    return delta_clash, delta_b2b, checked


def generate_moves(seed: int, n_moves: int, n_exams: int, n_periods: int):
    """Deterministic candidate move sequence shared with the Lateralus port."""
    state = seed
    for _ in range(n_moves):
        state = (state * LCG_MUL + LCG_INC) % LCG_MOD
        exam = state % (n_exams + 2) - 1
        state = (state * LCG_MUL + LCG_INC) % LCG_MOD
        new_period = state % (n_periods + 1)
        yield exam, new_period


def move_checksum(moves) -> int:
    checksum = 0
    for exam, new_period in moves:
        checksum = (checksum * CHECKSUM_MUL + (exam + 1) * 1000 + new_period) % CHECKSUM_MOD
    return checksum


def run_sequence(case: Case, moves, *, check_each: bool = False):
    incidence = build_incidence(case.n_exams, case.pairs)
    state = initial_state(case)
    mismatches: list[tuple[int, int, int, int, int]] = []
    for index, (exam, new_period) in enumerate(moves):
        score_move(state, incidence, case, exam, new_period)
        if check_each:
            full_c, full_b = full_score(state.periods, case.pairs)
            if (full_c, full_b) != (state.clashes, state.back_to_back):
                mismatches.append(
                    (index, state.clashes, state.back_to_back, full_c, full_b)
                )
    if check_each:
        return state, mismatches
    return state


def run_benchmark(n_moves: int = N_MOVES) -> tuple[State, int, int]:
    moves = list(generate_moves(LCG_SEED, n_moves, BENCH_CASE.n_exams, BENCH_CASE.n_periods))
    state = run_sequence(BENCH_CASE, moves)
    full_c, full_b = full_score(state.periods, BENCH_CASE.pairs)
    self_check_failures = 0
    if full_c != state.clashes:
        self_check_failures += 1
    if full_b != state.back_to_back:
        self_check_failures += 1
    return state, self_check_failures, move_checksum(moves)


def run_checked(case: Case, moves):
    """Like run_sequence(check_each=True), plus per-move total digest.

    Returns (state, mismatch_count, step_digest). mismatch_count counts
    mismatching metrics per move (two possible per move), matching the
    Lateralus verify-each mode.
    """
    incidence = build_incidence(case.n_exams, case.pairs)
    state = initial_state(case)
    mismatch_count = 0
    digest = 0
    for exam, new_period in moves:
        score_move(state, incidence, case, exam, new_period)
        full_c, full_b = full_score(state.periods, case.pairs)
        if state.clashes != full_c:
            mismatch_count += 1
        if state.back_to_back != full_b:
            mismatch_count += 1
        digest = (
            digest * STEP_DIGEST_MUL
            + state.clashes * STEP_DIGEST_CLASH_COEF
            + state.back_to_back
        ) % CHECKSUM_MOD
    return state, mismatch_count, digest


def parse_case_input(text: str):
    """Parse the shared stdin format used by exam_timetable_tool.ltl.

    Header: n_exams n_periods n_pairs n_moves verify_each
    Then:   n_pairs * (a b), n_exams initial periods, n_moves * (exam period)
    """
    values = [int(token) for token in text.split()]
    if len(values) < 5:
        raise ValueError("input needs 5 header integers")
    n_exams, n_periods, n_pairs, n_moves, verify_flag = values[:5]
    if n_exams < 0 or n_periods < 0 or n_pairs < 0 or n_moves < 0:
        raise ValueError("negative header count")
    pos = 5
    pairs_end = pos + 2 * n_pairs
    if pairs_end + n_exams + 2 * n_moves != len(values):
        raise ValueError("input token count does not match header")
    pairs = tuple(
        (values[pos + 2 * i], values[pos + 2 * i + 1]) for i in range(n_pairs)
    )
    pos = pairs_end
    initial = tuple(values[pos:pos + n_exams])
    pos += n_exams
    moves = tuple(
        (values[pos + 2 * i], values[pos + 2 * i + 1]) for i in range(n_moves)
    )
    case = Case(
        n_exams=n_exams,
        n_periods=n_periods,
        pairs=pairs,
        initial_periods=initial,
    )
    return case, moves, verify_flag != 0


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "--stdin":
        if len(args) != 1:
            print("usage: reference.py [--stdin]", file=sys.stderr)
            return 2
        case, moves, verify_each = parse_case_input(sys.stdin.read())
        if verify_each:
            state, step_mismatches, step_digest = run_checked(case, moves)
        else:
            state = run_sequence(case, moves)
            step_mismatches = 0
            step_digest = 0
        full_c, full_b = full_score(state.periods, case.pairs)
        self_check_failures = 0
        if full_c != state.clashes:
            self_check_failures += 1
        if full_b != state.back_to_back:
            self_check_failures += 1
        values = [
            state.clashes,
            state.back_to_back,
            state.pairs_checked,
            state.moves_applied,
            state.moves_rejected,
            self_check_failures,
            move_checksum(moves),
        ]
        if verify_each:
            values.extend([step_mismatches, step_digest])
        for value in values:
            print(value)
        return 0
    state, self_check_failures, checksum = run_benchmark()
    values = (
        state.clashes,
        state.back_to_back,
        state.pairs_checked,
        state.moves_applied,
        state.moves_rejected,
        self_check_failures,
        checksum,
    )
    for value in values:
        print(value)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

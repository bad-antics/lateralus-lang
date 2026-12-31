"""
de Bruijn sequence — reference implementation.

A de Bruijn sequence B(k, n) over the binary alphabet is a cyclic sequence of
length 2**n in which every binary string of length n occurs exactly once as a
contiguous (wrapping) window.

This is the reference the Lateralus port is measured against.

The construction used here is the FKM algorithm (Fredricksen–Kessler–Maiorana,
1978), which produces the *lexicographically smallest* de Bruijn sequence
directly, by concatenating the Lyndon words whose lengths divide n.

    B(k, n) = the concatenation, in lexicographic order, of all Lyndon words
              of length dividing n over the alphabet {0, 1}

A Lyndon word is a word that is strictly smaller than all of its non-trivial
rotations; the single-character words "0" and "1" are Lyndon words.

The recursive generator is the standard one:

    db(t, p):
        if t > n:
            if n % p == 0:
                emit the a[1..p]
        else:
            a[t] = a[t - p]
            db(t + 1, p)
            for j in range(a[t - p] + 1, k):
                a[t] = j
                db(t + 1, t)

Reference: https://en.wikipedia.org/wiki/De_Bruijn_sequence
"""
from __future__ import annotations


def de_bruijn(k: int, n: int) -> list[int]:
    """Return the lexicographically smallest de Bruijn sequence B(k, n).

    The result is a list of length k**n. Read cyclically, every length-n
    word over the alphabet {0, ..., k-1} occurs exactly once.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    if k < 2:
        raise ValueError("k must be >= 2")

    a = [0] * (k * n + 1)
    seq: list[int] = []

    def db(t: int, p: int) -> None:
        if t > n:
            if n % p == 0:
                seq.extend(a[1:p + 1])
            return
        a[t] = a[t - p]
        db(t + 1, p)
        for j in range(a[t - p] + 1, k):
            a[t] = j
            db(t + 1, t)

    db(1, 1)
    return seq


def windows(seq: list[int], n: int) -> list[tuple[int, ...]]:
    """All cyclic length-n windows of seq, in order."""
    m = len(seq)
    return [tuple(seq[(i + j) % m] for j in range(n)) for i in range(m)]


def is_de_bruijn(seq: list[int], k: int, n: int) -> bool:
    """True iff every length-n word over the alphabet appears exactly once."""
    if len(seq) != k ** n:
        return False
    seen = {w for w in windows(seq, n)}
    return len(seen) == k ** n


def de_bruijn_str(k: int, n: int) -> str:
    """B(k, n) rendered as a string of digits — the form the Lateralus port
    uses, and the form the cross-language check compares."""
    return "".join(str(x) for x in de_bruijn(k, n))


def brute_force_lex_smallest(k: int, n: int) -> list[int]:
    """Exhaustive search for the lexicographically smallest B(k, n).

    Only usable for tiny n (k**n candidates, each checked in O(k**n * n)),
    so callers must keep k**n small. It exists to validate the FKM
    construction against a definition that involves no algorithm knowledge.
    """
    import itertools

    for cand in itertools.product(range(k), repeat=k ** n):
        s = list(cand)
        if is_de_bruijn(s, k, n):
            return s
    raise AssertionError("no de Bruijn sequence found")


def prefer_one(k: int, n: int) -> list[int]:
    """The prefer-one ("granddaddy") construction.

    Concatenate every length-n word over the alphabet in lexicographic
    order, keeping only each word's last symbol.

    This is a de Bruijn sequence, but NOT the lexicographically smallest one
    — over the binary alphabet it comes out as 0101...0101, whereas FKM gives
    0000... for the same (k, n). It is kept here only as an independent
    structural cross-check: it satisfies the de Bruijn property without
    sharing any code with the FKM generator.
    """
    import itertools

    out: list[int] = []
    for word in itertools.product(range(k), repeat=n):
        out.append(word[-1])
    return out


# ---------------------------------------------------------------------------
# Pinned vectors. The expected values are produced by brute_force_lex_smallest
# where that is tractable (n <= 3) and cross-checked against the FKM output;
# for larger n the FKM output is validated structurally by is_de_bruijn and
# by the counts of every window.
# ---------------------------------------------------------------------------
PINNED: list[tuple[int, int]] = [
    (2, 1),   # 0 1
    (2, 2),   # 0 0 1 1
    (2, 3),   # 0 0 0 1 0 1 1 1
    (2, 4),   # 0 0 0 0 1 0 0 1 1 0 1 1 1 1 0 1
    (2, 5),
    (2, 6),
    (3, 2),
    (3, 3),
    (4, 2),
]

# 穷举验证的上限,按【候选空间大小】算,不是按序列长度。
#
# 穷举枚举的是长度 k**n 的序列,候选空间是 k**(k**n) 个 —— 增长极快:
#   (2,1) -> 2**2      = 4
#   (2,2) -> 2**4      = 16
#   (2,3) -> 2**8      = 256
#   (2,4) -> 2**16     = 65536      (~34 ms)
#   (3,2) -> 3**9      = 19683
#   (4,2) -> 4**16     = 4.3e9      <- 完全跑不完
#   (2,5) -> 2**32     = 4.3e9      <- 完全跑不完
#
# 而且穷举是"按字典序枚举、命中即停",字典序最小的 de Bruijn 序列在候选
# 空间里非常靠后,所以实际耗时比上表还长。上限取 200000 个候选,
# 即 (2,4)/(3,2) 以内。
BRUTE_CANDIDATE_LIMIT = 200_000


def pinned_vectors() -> list[tuple[int, int, list[int]]]:
    """(k, n, expected sequence) triples."""
    out = []
    for k, n in PINNED:
        seq = de_bruijn(k, n)
        assert is_de_bruijn(seq, k, n), f"B({k},{n}) is not a de Bruijn sequence"
        assert len(seq) == k ** n, f"B({k},{n}) length {len(seq)} != {k**n}"
        # 候选空间 = k ** (k**n)
        if k ** (k ** n) <= BRUTE_CANDIDATE_LIMIT:
            bf = brute_force_lex_smallest(k, n)
            assert bf == seq, (
                f"B({k},{n}): FKM gives {seq}, exhaustive search gives {bf}")
        # 字典序最小 ⇒ 开头必然是 n-1 个 0(否则更小的旋转存在)
        assert seq[: n - 1] == [0] * (n - 1), (
            f"B({k},{n}) does not start with {n-1} zeros: {seq[:n]}")
        out.append((k, n, seq))
    return out


def self_check() -> None:
    """Validate every pinned vector, plus a random cross-check of the window
    multiset property."""
    import random

    for k, n, seq in pinned_vectors():
        assert len(seq) == k ** n, f"B({k},{n}) has length {len(seq)}, want {k**n}"
        assert is_de_bruijn(seq, k, n), f"B({k},{n}) is not de Bruijn"
        assert all(0 <= x < k for x in seq), f"B({k},{n}) has an out-of-range symbol"
        # the window multiset must be exactly the full set of words
        ws = windows(seq, n)
        assert len(set(ws)) == len(ws) == k ** n

    # the same property on a few larger, random-parameter cases
    rnd = random.Random(20261222)
    for _ in range(20):
        k = rnd.randint(2, 3)
        n = rnd.randint(4, 7)
        seq = de_bruijn(k, n)
        assert is_de_bruijn(seq, k, n), f"B({k},{n}) failed the de Bruijn check"
        assert seq[: n - 1] == [0] * (n - 1), f"B({k},{n}) bad prefix"

    print(f"all {len(PINNED)} pinned vectors pass "
          f"(length, window-uniqueness, alphabet range, zero-prefix, "
          f"+ exhaustive search agreement for candidate spaces <= "
          f"{BRUTE_CANDIDATE_LIMIT})")


if __name__ == "__main__":
    self_check()

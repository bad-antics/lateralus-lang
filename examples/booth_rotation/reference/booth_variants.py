"""
booth_variants.py — 试若干已知版本的 Booth 实现,用暴力法当裁判,
挑出正确且 O(n) 的那个作为参考实现。

这一步的意义:参考实现本身必须先被证明正确,否则钉住的测试向量
就是错的 —— 而整条"逐位对拍"链路都建立在它上面。
"""
from __future__ import annotations


def brute(s: str) -> str:
    n = len(s)
    if n == 0:
        return ""
    return min(s[i:] + s[:i] for i in range(n))


# ── 变体 A: 经典 Duval 风格(KMP 失配 + 候选表 g)───────────────────
def booth_a(s: str) -> int:
    """返回最小旋转的起始下标。用两个表 f/g 的写法。"""
    n = len(s)
    if n == 0:
        return 0
    s2 = s + s
    f = [-1] * (2 * n)
    k = 0
    for j in range(1, 2 * n):
        sj = s2[j]
        i = f[j - k - 1]
        while i != -1 and sj != s2[j + 1 + i]:
            if sj < s2[j + 1 + i]:
                k = j - i - 1
            i = f[i]
        if sj != s2[j + k + 1]:
            k = j - k - 1
        f[j] = k
    return k


# ── 变体 B: 只用 f 表,j 从 0 到 2n-1,k 维护候选 ──────────────────
def booth_b(s: str) -> int:
    n = len(s)
    if n == 0:
        return 0
    s2 = s + s
    f = [-1] * (2 * n)
    k = 0
    for j in range(1, 2 * n):
        i = f[j - k - 1]
        while i != -1 and s2[j] != s2[j + 1 + i]:
            if s2[j] < s2[j + 1 + i]:
                k = j - i - 1
            i = f[i]
        if s2[j] != s2[j + k + 1]:
            k = j - k - 1
        f[j] = k
    return k


# ── 变体 C: 经典"两个候选"写法(有些教材用)────────────────────────
def booth_c(s: str) -> int:
    n = len(s)
    if n == 0:
        return 0
    s2 = s + s
    f = [-1] * (2 * n)
    k = 0
    for j in range(1, 2 * n):
        sj = s2[j]
        i = f[j - k - 1]
        while i != -1 and sj != s2[j + 1 + i]:
            if sj < s2[j + 1 + i]:
                k = j - i - 1
            i = f[i]
        if sj != s2[j + k + 1]:
            k = j - k - 1
        f[j] = k
    return k


# ── 变体 D: 教科书"最小表示法"(常见竞赛模板)─────────────────────
def booth_d(s: str) -> int:
    """经典最小表示法:双指针 i/j,配合 k 匹配长度。"""
    n = len(s)
    if n == 0:
        return 0
    s2 = s + s
    i, j, k = 0, 1, 0
    while i < n and j < n and k < n:
        a = s2[i + k]
        b = s2[j + k]
        if a == b:
            k += 1
            continue
        if a > b:
            i = i + k + 1
            if i <= j:
                i = j + 1
        else:
            j = j + k + 1
            if j <= i:
                j = i + 1
        k = 0
    return min(i, j)


# ── 变体 E: 同 D,但用两倍串索引 mod n(更接近"逐行镜像"友好)─────
def booth_e(s: str) -> int:
    n = len(s)
    if n == 0:
        return 0
    s2 = s + s
    i, j, k = 0, 1, 0
    while i < n and j < n and k < n:
        a = s2[(i + k) % (2 * n)]
        b = s2[(j + k) % (2 * n)]
        if a == b:
            k += 1
            continue
        if a > b:
            i = i + k + 1
            if i <= j:
                i = j + 1
        else:
            j = j + k + 1
            if j <= i:
                j = i + 1
        k = 0
    return min(i, j)


VARIANTS = {
    "A (f 表, j 1..2n)": booth_a,
    "B": booth_b,
    "C": booth_c,
    "D (双指针 i/j)": booth_d,
    "E (双指针 + mod)": booth_e,
}

if __name__ == "__main__":
    import itertools
    import random

    tests = [
        "", "a", "aa", "abc", "bca", "cab", "cba", "abab", "baba",
        "banana", "aaaaaab", "baaaaaa", "bbaa", "zyx", "hello", "world",
        "aaaaabaaaaaa", "abracadabra", "GATAGACA", "abcabcabc",
    ]
    # 随机串
    rnd = random.Random(20261222)
    for _ in range(400):
        n = rnd.randint(1, 14)
        tests.append("".join(rnd.choice("ab") for _ in range(n)))
    for _ in range(200):
        n = rnd.randint(1, 14)
        tests.append("".join(rnd.choice("abc") for _ in range(n)))

    for name, fn in VARIANTS.items():
        bad = None
        for s in tests:
            try:
                idx = fn(s)
                if not s:
                    continue
                got = s[idx:] + s[:idx]
            except IndexError as e:
                bad = f"{s!r} -> IndexError {e}"
                break
            if got != brute(s):
                bad = f"{s!r}: idx={idx} got {got!r} want {brute(s)!r}"
                break
        if bad:
            print(f"  FAIL  {name}: {bad}")
        else:
            print(f"  OK    {name}  ({len(tests)} 个用例全过)")

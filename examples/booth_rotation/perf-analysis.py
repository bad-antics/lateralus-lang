#!/usr/bin/env python3
"""
perf-analysis.py — 定位 Lateralus 侧慢在哪里。

假设:Booth 算法本身是 O(n);慢的原因是 Lateralus 的字符串操作在
Python 后端里不是 O(1) 引用语义 —— 每次 s[i] 都可能产生一次拷贝。

做法:逐步剥离,分别测
  (1) 只做 s2 = s + s
  (2) s2 = s + s 之后反复读 s2[i]
  (3) 完整算法
和 Python 侧同样三步对比,看差距出在哪一步。
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import time

PY = sys.executable
N = 20000
WORK = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\lat-git").resolve()

env = dict(os.environ)
env["PYTHONPATH"] = str(WORK)
env["PYTHONUTF8"] = "1"
env["PYTHONIOENCODING"] = "utf-8"

import random
rnd = random.Random(20261222)
S = "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(N))

# ── Python 侧逐步 ──
def py_step1(s):
    return len(s + s)

def py_step2(s):
    s2 = s + s
    acc = 0
    i = 0
    while i < len(s2):
        acc = acc + len(s2[i])
        i = i + 1
    return acc

def py_step3(s):
    n = len(s)
    s2 = s + s
    i, j, k = 0, 1, 0
    while i < n and j < n and k < n:
        a = s2[i + k]
        b = s2[j + k]
        if a == b:
            k += 1
        elif a > b:
            i = i + k + 1
            if i <= j: i = j + 1
            k = 0
        else:
            j = j + k + 1
            if j <= i: j = i + 1
            k = 0
    return min(i, j)

# ── Lateralus 侧逐步 ──
def build_ltl(stage: int) -> str:
    if stage == 1:
        body = """    let s2 = inputs[0] + inputs[0]
    println(str(len(s2)))"""
    elif stage == 2:
        body = """    let s2 = inputs[0] + inputs[0]
    let mut i = 0
    let mut acc = 0
    while i < len(s2) {
        acc = acc + len(s2[i])
        i = i + 1
    }
    println(str(acc))"""
    else:
        body = """    let s = inputs[0]
    let n = len(s)
    let s2 = s + s
    let mut i = 0
    let mut j = 1
    let mut k = 0
    while i < n && j < n && k < n {
        let a = s2[i + k]
        let b = s2[j + k]
        if a == b {
            k = k + 1
        } else if a > b {
            i = i + k + 1
            if i <= j { i = j + 1 }
            k = 0
        } else {
            j = j + k + 1
            if j <= i { j = i + 1 }
            k = 0
        }
    }
    if i < j { println(str(i)) } else { println(str(j)) }"""
    return (
        "module examples.perfstep\n\n"
        "fn main() {\n"
        f'    let inputs = ["{S}"]\n'
        f"{body}\n"
        "}\n\nmain()\n"
    )


def run_ltl(stage: int, reps: int = 3) -> float:
    src = build_ltl(stage)
    best = float("inf")
    for _ in range(reps):
        with tempfile.NamedTemporaryFile("w", suffix=".ltl", delete=False,
                                         encoding="utf-8", dir=str(WORK)) as f:
            f.write(src)
            tmp = f.name
        try:
            t0 = time.perf_counter()
            p = subprocess.run([PY, "-m", "lateralus_lang", "run", tmp],
                               capture_output=True, text=True, env=env, timeout=1800)
            dt = time.perf_counter() - t0
            if p.returncode != 0:
                print(f"  stage{stage} 失败: {p.stderr.strip()[:160]}")
                return float("nan")
            best = min(best, dt)
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return best


def timed(fn, *a):
    t0 = time.perf_counter()
    fn(*a)
    return time.perf_counter() - t0


print(f"输入长度 {N}")
print()
print(f"{'阶段':<44}{'Python':>12}{'Lateralus':>14}{'倍数':>10}")
print("-" * 80)

STAGES = [
    ("1. s2 = s + s                       (拷贝)", py_step1, 1),
    ("2. + 逐字符读 s2[i]  (n 次索引)      ", py_step2, 2),
    ("3. 完整 Booth 算法(只返回下标)      ", py_step3, 3),
]

for label, pyfn, stage in STAGES:
    py_t = min(timed(pyfn, S) for _ in range(3))
    lt_t = run_ltl(stage)
    ratio = lt_t / py_t if py_t > 0 else float("nan")
    print(f"{label:<44}{py_t * 1000:>10.2f}ms{lt_t * 1000:>12.2f}ms{ratio:>9.1f}x")

print()
print("解读:如果第 1 步(纯拷贝)就慢很多,说明 Lateralus 的字符串拼接不是")
print("      引用语义;如果第 2 步(逐字符索引)才拉开差距,说明 s[i] 是 O(n)。")

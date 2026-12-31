#!/usr/bin/env python3
"""
perf-analysis2.py — 分离"启动开销"与"计算耗时"。

上一版把整个 `lateralus run` 的时间当成计算时间,但那里面包含:
  - .ltl -> Python 转译
  - 写临时文件
  - 起一个 Python 解释器加载运行时

这一版改成:
  1. 先转译一次(.ltl -> .py),只计转译时间
  2. 再单独跑生成的 .py,只计计算时间
这样 Python 参考实现与 Lateralus 移植版才在同一口径上比较。
"""
import os
import pathlib
import random
import subprocess
import sys
import tempfile
import time

PY = sys.executable
N = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
WORK = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\lat-git").resolve()

env = dict(os.environ)
env["PYTHONPATH"] = str(WORK)
env["PYTHONUTF8"] = "1"
env["PYTHONIOENCODING"] = "utf-8"

rnd = random.Random(20261222)
S = "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(N))

sys.path.insert(0, str(pathlib.Path(__file__).parent / "reference"))
from booth import least_rotation  # noqa: E402

ALGO = '''fn least_rotation(s: str) -> int {
    let n = len(s)
    if n == 0 { return 0 }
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
    if i < j { return i }
    return j
}
'''

LTL = ("module examples.perf2\n\n" + ALGO + f"""
fn main() {{
    let inputs = ["{S}"]
    println(str(least_rotation(inputs[0])))
}}

main()
""")

tmp = WORK / "_perf2.ltl"
py_out = WORK / "_perf2.py"
tmp.write_text(LTL, encoding="utf-8", newline="\n")

print(f"输入长度 {N}")
print()

# ── 1) 转译时间 ──
t0 = time.perf_counter()
p = subprocess.run([PY, "-m", "lateralus_lang", "py", str(tmp), "-o", str(py_out)],
                   capture_output=True, text=True, env=env, timeout=600)
transpile_t = time.perf_counter() - t0
if p.returncode != 0:
    print("转译失败:", p.stderr[:400])
    sys.exit(1)
print(f"  .ltl -> Python 转译              : {transpile_t * 1000:9.2f} ms   (一次性开销)")

# ── 2) 纯计算时间:单独跑生成的 .py ──
best = float("inf")
for _ in range(5):
    t0 = time.perf_counter()
    r = subprocess.run([PY, str(py_out)], capture_output=True, text=True, timeout=600)
    best = min(best, time.perf_counter() - t0)
ltl_val = r.stdout.strip()
print(f"  Lateralus 计算(生成的 .py)     : {best * 1000:9.2f} ms   index={ltl_val}")

# ── 3) Python 参考实现(纯计算,无解释器启动)──
py_best = float("inf")
py_val = None
for _ in range(5):
    t0 = time.perf_counter()
    py_val = least_rotation(S)
    py_best = min(py_best, time.perf_counter() - t0)
print(f"  Python 参考实现(纯计算)        : {py_best * 1000:9.2f} ms   index={py_val}")

print()
print(f"  结果一致: {str(py_val) == ltl_val}")
print(f"  纯计算对比: Lateralus 是 Python 的 {(best / py_best):.2f} 倍耗时")

# ── 4) 空程序的解释器启动基线 ──
empty = WORK / "_perf2_empty.py"
empty.write_text("print('')\n", encoding="utf-8", newline="\n")
base = float("inf")
for _ in range(5):
    t0 = time.perf_counter()
    subprocess.run([PY, str(empty)], capture_output=True, text=True, timeout=600)
    base = min(base, time.perf_counter() - t0)
print(f"  (参考)空 Python 程序启动开销    : {base * 1000:9.2f} ms")
print(f"  => 扣除启动开销后,Lateralus 计算 : {(best - base) * 1000:9.2f} ms")
print(f"     Python 参考实现              : {py_best * 1000:9.2f} ms")

for f in (tmp, py_out, empty):
    try:
        os.unlink(f)
    except OSError:
        pass

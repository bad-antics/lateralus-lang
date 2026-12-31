"""
bench.py — 性能对比(口径已校正)。

踩过的坑:最初用 `lateralus run` 计时,把三件事混在一起:
  - .ltl -> Python 转译            (~317 ms)
  - 加载 30 KB 的 Lateralus 运行时  (~480 ms)
  - 算法本身
前两项是常数开销,与输入大小无关,却完全淹没了 n=20000 的算法耗时。

校正后的口径:两边都生成一个自包含的 .py 脚本,各自用 `python script.py`
运行,于是双方都承担同等的解释器启动开销;再各自减去"空脚本"的启动基线,
得到纯计算时间。同一份输入、同一台机器、同样跑 5 次取最快。

三档:
  1. Python 参考实现(自包含 .py)
  2. Lateralus -> Python 后端(生成的 .py)
  3. Lateralus -> JS 后端 -> Node
第 3 档代表"转译后"的口径(本机无 C 编译器,lateralus c 只输出 C99 源码)。
"""
from __future__ import annotations

import os
import pathlib
import random
import subprocess
import sys
import tempfile
import time

PY = sys.executable
NODE = r"C:\Users\QQ\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"

LTL_ALGO = '''fn least_rotation(s: str) -> int {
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

# 与 LTL_ALGO 逐行镜像的 Python 版本(同一算法、同样的字符串操作语义)
PY_ALGO = '''def least_rotation(s):
    n = len(s)
    if n == 0:
        return 0
    s2 = s + s
    i = 0
    j = 1
    k = 0
    while i < n and j < n and k < n:
        a = s2[i + k]
        b = s2[j + k]
        if a == b:
            k = k + 1
        elif a > b:
            i = i + k + 1
            if i <= j:
                i = j + 1
            k = 0
        else:
            j = j + k + 1
            if j <= i:
                j = i + 1
            k = 0
    if i < j:
        return i
    return j
'''


def ltl_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")


def time_cmd(cmd, reps: int = 5, cwd=None, env=None) -> tuple[float, str]:
    best = float("inf")
    out = ""
    for _ in range(reps):
        t0 = time.perf_counter()
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, env=env, timeout=1800)
        dt = time.perf_counter() - t0
        if p.returncode != 0:
            return float("nan"), (p.stderr or p.stdout)[:300]
        best = min(best, dt)
        out = p.stdout.strip()
    return best, out


def main() -> None:
    workdir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\lat-git").resolve()
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
    reps = int(sys.argv[3]) if len(sys.argv) > 3 else 5

    rnd = random.Random(20261222)
    S = "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(n))

    env = dict(os.environ)
    env["PYTHONPATH"] = str(workdir)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    print(f"输入:1 个长度 {n} 的随机字符串;每个实现跑 {reps} 次取最快")
    print("口径:双方都跑自包含脚本,再各自减去同语言的空脚本启动基线")
    print()

    ltl = ("module examples.bench\n\n" + LTL_ALGO + f"""
fn main() {{
    let inputs = ["{ltl_escape(S)}"]
    println(str(least_rotation(inputs[0])))
}}

main()
""")

    # ── 1. Python 参考实现(自包含 .py)──
    py_script = workdir / "_bench_ref.py"
    py_script.write_text(
        PY_ALGO + f"\ns = {S!r}\nprint(least_rotation(s))\n",
        encoding="utf-8", newline="\n")
    py_empty = workdir / "_bench_ref_empty.py"
    py_empty.write_text("print('')\n", encoding="utf-8", newline="\n")
    py_t, py_out = time_cmd([PY, str(py_script)], reps)
    py_base, _ = time_cmd([PY, str(py_empty)], reps)

    # ── 2. Lateralus -> Python 后端 ──
    ltl_path = workdir / "_bench.ltl"
    ltl_path.write_text(ltl, encoding="utf-8", newline="\n")
    py_out_path = workdir / "_bench_ltl.py"
    subprocess.run([PY, "-m", "lateralus_lang", "py", str(ltl_path), "-o", str(py_out_path)],
                   capture_output=True, text=True, env=env, timeout=600)
    ltl_t, ltl_out = time_cmd([PY, str(py_out_path)], reps)

    # ── 3. Lateralus -> JS 后端 -> Node ──
    js_path = workdir / "_bench_ltl.js"
    j = subprocess.run([PY, "-m", "lateralus_lang", "js", str(ltl_path), "-o", str(js_path)],
                       capture_output=True, text=True, env=env, timeout=600)
    js_t = js_base = float("nan")
    js_out = ""
    if j.returncode == 0 and js_path.exists():
        node_empty = workdir / "_bench_empty.js"
        node_empty.write_text("console.log('');\n", encoding="utf-8", newline="\n")
        js_t, js_out = time_cmd([NODE, str(js_path)], reps)
        js_base, _ = time_cmd([NODE, str(node_empty)], reps)

    def ms(x):
        return f"{x * 1000:9.2f} ms"

    print(f"  Python 参考实现  启动基线      : {ms(py_base)}")
    print(f"  Python 参考实现  端到端        : {ms(py_t)}   index={py_out}")
    print(f"  Python 参考实现  纯计算        : {ms(py_t - py_base)}")
    print()
    print(f"  Lateralus(Py)   启动基线      : {ms(py_base)}")
    print(f"  Lateralus(Py)   端到端        : {ms(ltl_t)}   index={ltl_out}")
    print(f"  Lateralus(Py)   纯计算        : {ms(ltl_t - py_base)}")
    print()
    if js_t == js_t:  # not NaN
        print(f"  Lateralus(JS)    启动基线      : {ms(js_base)}")
        print(f"  Lateralus(JS)    端到端        : {ms(js_t)}   index={js_out}")
        print(f"  Lateralus(JS)    纯计算        : {ms(js_t - js_base)}")

    print()
    print(f"  结果一致: python={py_out} lateralus-py={ltl_out} lateralus-js={js_out}")
    agree = (py_out == ltl_out) and (not js_out or js_out == py_out)
    print(f"  三方一致: {agree}")
    if py_t - py_base > 0 and ltl_t - py_base > 0:
        print(f"  纯计算 Lateralus(Py) / Python  : {(ltl_t - py_base) / (py_t - py_base):.2f}x")
    if js_t == js_t and js_t - js_base > 0 and py_t - py_base > 0:
        print(f"  纯计算 Lateralus(JS)  / Python  : {(js_t - js_base) / (py_t - py_base):.2f}x")

    for f in (py_script, py_empty, ltl_path, py_out_path, js_path):
        try:
            os.unlink(f)
        except OSError:
            pass


if __name__ == "__main__":
    main()

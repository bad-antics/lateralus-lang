"""
bench.py — 性能对比:Python 参考实现 vs Lateralus 移植版。

口径与 Booth 那份相同,原因也一样:
  - 不能用 `lateralus run` 计时(它含转译 + 30KB runtime preamble 加载)
  - 两边都跑自包含脚本,各自减去同语言的空脚本启动基线
  - 用 JS 后端 + Node 作为"转译后"的性能口径(本机无 C 编译器,
    `lateralus c` 只输出 C99 源码)

基准规模取 n=10..14 的二进制 de Bruijn 序列(长度 2^n)。
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent / "reference"))
from debruijn import de_bruijn_str  # noqa: E402

PY = sys.executable
NODE = r"C:\Users\QQ\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"

LTL_ALGO = '''fn sym(x: int) -> str {
    if x == 0 { return "0" }
    if x == 1 { return "1" }
    if x == 2 { return "2" }
    if x == 3 { return "3" }
    return "?"
}

fn int_pow(base: int, exp: int) -> int {
    let mut result = 1
    let mut b = base
    let mut e = exp
    while e > 0 {
        if e % 2 == 1 { result = result * b }
        b = b * b
        e = int(e / 2)
    }
    return result
}

fn db(a: list, out: str, k: int, n: int, t: int, p: int) -> str {
    if t > n {
        if n % p == 0 {
            let mut i = 1
            while i <= p {
                out = out + sym(a[i])
                i = i + 1
            }
        }
        return out
    }
    a[t] = a[t - p]
    out = db(a, out, k, n, t + 1, p)
    let mut j = a[t - p] + 1
    while j < k {
        a[t] = j
        out = db(a, out, k, n, t + 1, t)
        j = j + 1
    }
    return out
}

fn de_bruijn(k: int, n: int) -> str {
    let mut a = []
    let mut z = 0
    while z < k * n + 1 { a = a + [0]; z = z + 1 }
    return db(a, "", k, n, 1, 1)
}

fn checksum(seq: str) -> int {
    let mut acc = 0
    let mut i = 0
    while i < len(seq) {
        let mut v = 0
        if seq[i] == "1" { v = 1 }
        else if seq[i] == "2" { v = 2 }
        else if seq[i] == "3" { v = 3 }
        acc = (acc * 31 + v) % 1000000007
        i = i + 1
    }
    return acc
}
'''

# 与 LTL_ALGO 逐行镜像的 Python 版本
PY_ALGO = '''def sym(x):
    if x == 0:
        return "0"
    if x == 1:
        return "1"
    if x == 2:
        return "2"
    if x == 3:
        return "3"
    return "?"


def int_pow(base, exp):
    result = 1
    b = base
    e = exp
    while e > 0:
        if e % 2 == 1:
            result = result * b
        b = b * b
        e = e // 2
    return result


def db(a, out, k, n, t, p):
    if t > n:
        if n % p == 0:
            i = 1
            while i <= p:
                out = out + sym(a[i])
                i = i + 1
        return out
    a[t] = a[t - p]
    out = db(a, out, k, n, t + 1, p)
    j = a[t - p] + 1
    while j < k:
        a[t] = j
        out = db(a, out, k, n, t + 1, t)
        j = j + 1
    return out


def de_bruijn(k, n):
    a = list(range(0, k * n + 1))
    return db(a, "", k, n, 1, 1)


def checksum(seq):
    acc = 0
    for ch in seq:
        acc = (acc * 31 + int(ch)) % 1000000007
    return acc
'''


def time_cmd(cmd, reps: int = 5, cwd=None, env=None):
    best = float("inf")
    out = ""
    for _ in range(reps):
        t0 = time.perf_counter()
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, env=env, timeout=3600)
        dt = time.perf_counter() - t0
        if p.returncode != 0:
            return float("nan"), (p.stderr or p.stdout)[:300]
        best = min(best, dt)
        out = p.stdout.strip()
    return best, out


def main() -> None:
    workdir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\lat-git").resolve()
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 13
    reps = int(sys.argv[3]) if len(sys.argv) > 3 else 3

    env = dict(os.environ)
    env["PYTHONPATH"] = str(workdir)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    print(f"input: B(2, {n}), sequence length 2**{n} = {2**n}")
    print(f"each implementation run {reps}x, fastest taken; "
          f"empty-script baseline of the same language subtracted")
    print()

    ltl = ("module examples.bench\n\n" + LTL_ALGO + f"""
fn main() {{
    println(str(checksum(de_bruijn(2, {n}))))
}}

main()
""")

    # ── Python 参考实现(自包含 .py)──
    py_script = workdir / "_bench_db.py"
    py_script.write_text(PY_ALGO + f"\ns = de_bruijn(2, {n})\nprint(checksum(s))\n",
                          encoding="utf-8", newline="\n")
    py_empty = workdir / "_bench_db_empty.py"
    py_empty.write_text("print('')\n", encoding="utf-8", newline="\n")
    py_t, py_out = time_cmd([PY, str(py_script)], reps)
    py_base, _ = time_cmd([PY, str(py_empty)], reps)

    # ── Lateralus -> Python 后端 ──
    ltl_path = workdir / "_bench_db.ltl"
    ltl_path.write_text(ltl, encoding="utf-8", newline="\n")
    py_out_path = workdir / "_bench_db_ltl.py"
    subprocess.run([PY, "-m", "lateralus_lang", "py", str(ltl_path), "-o", str(py_out_path)],
                   capture_output=True, text=True, env=env, timeout=1200)
    ltl_t, ltl_out = time_cmd([PY, str(py_out_path)], reps)

    # ── Lateralus -> JS 后端 -> Node ──
    # 需要打了上游 PR #2769 的 codegen(JS 后端的 `+` 要能拼接 list),
    # 否则工作数组会变成字符串,测出来的是另一回事。
    js_path = workdir / "_bench_db.js"
    j = subprocess.run([PY, "-m", "lateralus_lang", "js", str(ltl_path), "-o", str(js_path)],
                       capture_output=True, text=True, env=env, timeout=1200)
    js_t = js_base = float("nan")
    js_out = ""
    if j.returncode == 0 and js_path.exists():
        node_empty = workdir / "_bench_db_empty.js"
        node_empty.write_text("console.log('');\n", encoding="utf-8", newline="\n")
        js_t, js_out = time_cmd([NODE, str(js_path)], reps)
        js_base, _ = time_cmd([NODE, str(node_empty)], reps)

    def ms(x):
        return f"{x * 1000:9.2f} ms"

    print(f"  Python reference  baseline    : {ms(py_base)}")
    print(f"  Python reference  end-to-end  : {ms(py_t)}   checksum={py_out}")
    print(f"  Python reference  compute only: {ms(py_t - py_base)}")
    print()
    print(f"  Lateralus(Py)     end-to-end  : {ms(ltl_t)}   checksum={ltl_out}")
    print(f"  Lateralus(Py)     compute only: {ms(ltl_t - py_base)}")
    print()
    if js_t == js_t:
        print(f"  Lateralus(JS)      end-to-end  : {ms(js_t)}   checksum={js_out}")
        print(f"  Lateralus(JS)      compute only: {ms(js_t - js_base)}")
        print()

    agree = (py_out == ltl_out) and (not js_out or js_out == py_out)
    print(f"  results agree: python={py_out} lateralus-py={ltl_out} lateralus-js={js_out}")
    print(f"  agreement: {agree}")
    if py_t - py_base > 0 and ltl_t - py_base > 0:
        print(f"  compute Lateralus(Py) / Python : {(ltl_t - py_base) / (py_t - py_base):.2f}x")
    if js_t == js_t and js_t - js_base > 0 and py_t - py_base > 0:
        print(f"  compute Lateralus(JS)  / Python : {(js_t - js_base) / (py_t - py_base):.2f}x")

    for f in (py_script, py_empty, ltl_path, py_out_path, js_path):
        try:
            os.unlink(f)
        except OSError:
            pass


if __name__ == "__main__":
    main()

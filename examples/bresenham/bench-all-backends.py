"""
bench-all-backends.py — 四个实现的对比:
  Python 参考实现 / Lateralus→Python / Lateralus→JavaScript / Lateralus→C

C 后端用 lateralus c 生成 C99,再用 MinGW gcc 编译。
每个实现都跑自包含脚本,减去同语言的空脚本基线。
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import time

PY = r"C:\Users\QQ\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
NODE = r"C:\Users\QQ\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
GCC = r"E:\dsh\.tools\mingw\extracted\mingw64\bin\gcc.exe"
W = pathlib.Path(r"E:\dsh\_upstream")
env = dict(os.environ); env["PYTHONPATH"] = str(W); env["PYTHONUTF8"] = "1"; env["PYTHONIOENCODING"] = "utf-8"

# 三条长线
LINES = [(0, 0, 4096, 1024), (0, 0, 512, 4096), (0, 0, 2048, 2048)]

LTL_ALGO = '''fn bresenham_pairs(x0: int, y0: int, x1: int, y1: int) -> str {
    let mut dx: int = x1 - x0
    if dx < 0 { dx = 0 - dx }
    let mut dy: int = y1 - y0
    if dy < 0 { dy = 0 - dy }
    let mut sx: int = 1
    if x0 >= x1 { sx = 0 - 1 }
    let mut sy: int = 1
    if y0 >= y1 { sy = 0 - 1 }
    let mut err: int = dx - dy
    let mut x: int = x0
    let mut y: int = y0
    let mut out: str = ""
    while true {
        if len(out) > 0 { out = out + ";" }
        out = out + str(x) + "," + str(y)
        if x == x1 && y == y1 { break }
        let e2: int = 2 * err
        if e2 > 0 - dy {
            err = err - dy
            x = x + sx
        }
        if e2 < dx {
            err = err + dx
            y = y + sy
        }
    }
    return out
}

fn checksum(pairs: str) -> int {
    let mut acc: int = 0
    let mut i: int = 0
    while i < len(pairs) {
        acc = (acc * 31 + len(pairs)) % 1000000007
        i = i + 1
    }
    return acc
}
'''

PY_ALGO = '''def bresenham_pairs(x0, y0, x1, y1):
    dx = abs(x1 - x0); dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    out = []
    x, y = x0, y0
    while True:
        out.append(f"{x},{y}")
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy; x += sx
        if e2 < dx:
            err += dx; y += sy
    return ";".join(out)


def checksum(pairs):
    # The same accumulation as the Lateralus version: the length of the
    # string is added once per character.
    acc = 0
    n = len(pairs)
    for _ in range(n):
        acc = (acc * 31 + n) % 1000000007
    return acc
'''


def time_cmd(cmd, reps=5, cwd=None, env=None):
    best = float("inf")
    out = ""
    for _ in range(reps):
        t0 = time.perf_counter()
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, env=env, timeout=3600)
        dt = time.perf_counter() - t0
        if p.returncode != 0:
            return float("nan"), (p.stderr or p.stdout)[:400]
        best = min(best, dt)
        out = p.stdout.strip()
    return best, out


def main() -> None:
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    lines_ltl = "\n".join(
        f'    let l{i} = bresenham_pairs({a}, {b}, {c}, {d})' for i, (a, b, c, d) in enumerate(LINES))
    checks_ltl = "\n".join(
        f'    acc = (acc + checksum(l{i})) % 1000000007' for i in range(len(LINES)))
    ltl = ("module examples.bench\n\n" + LTL_ALGO + f"""
fn main() -> None {{
{lines_ltl}
    let mut acc: int = 0
{checks_ltl}
    println(str(acc))
}}

main()
""")

    py_body = "\n".join(f"l{i} = bresenham_pairs({a}, {b}, {c}, {d})" for i, (a, b, c, d) in enumerate(LINES))
    py_checks = "\n".join(f"acc = (acc + checksum(l{i})) % 1000000007" for i in range(len(LINES)))

    results = {}

    # ── Python 参考 ──
    py_script = W / "_b1.py"
    py_script.write_text(PY_ALGO + f"\n{py_body}\nacc = 0\n{py_checks}\nprint(acc)\n",
                         encoding="utf-8", newline="\n")
    py_empty = W / "_b1e.py"
    py_empty.write_text("print('')\n", encoding="utf-8", newline="\n")
    t, o = time_cmd([PY, str(py_script)], reps)
    base, _ = time_cmd([PY, str(py_empty)], reps)
    results["Python reference"] = (t - base, o)

    # ── Lateralus -> Python ──
    ltl_path = W / "_b1.ltl"
    ltl_path.write_text(ltl, encoding="utf-8", newline="\n")
    py_out = W / "_b1_ltl.py"
    subprocess.run([PY, "-m", "lateralus_lang", "py", str(ltl_path), "-o", str(py_out)],
                   capture_output=True, text=True, env=env, timeout=1200)
    t, o = time_cmd([PY, str(py_out)], reps)
    results["Lateralus -> Python"] = (t - base, o)

    # ── Lateralus -> JS ──
    js_out = W / "_b1.js"
    subprocess.run([PY, "-m", "lateralus_lang", "js", str(ltl_path), "-o", str(js_out)],
                   capture_output=True, text=True, env=env, timeout=1200)
    node_empty = W / "_b1e.js"
    node_empty.write_text("console.log('');\n", encoding="utf-8", newline="\n")
    t, o = time_cmd([NODE, str(js_out)], reps)
    nb, _ = time_cmd([NODE, str(node_empty)], reps)
    results["Lateralus -> JavaScript"] = (t - nb, o)

    # ── Lateralus -> C ──
    c_out = W / "_b1.c"
    r = subprocess.run([PY, "-m", "lateralus_lang", "c", str(ltl_path), "-o", str(c_out)],
                       capture_output=True, text=True, env=env, timeout=1200)
    results["Lateralus -> C"] = (float("nan"), "转译失败")
    if r.returncode == 0:
        exe = W / "_b1.exe"
        rc = subprocess.run([GCC, "-O2", "-std=c99", "-o", str(exe), str(c_out)],
                            capture_output=True, text=True, timeout=1200)
        if rc.returncode == 0:
            t, o = time_cmd([str(exe)], reps)
            results["Lateralus -> C"] = (t, o)   # 原生二进制,无启动开销
        else:
            errs = [l.strip() for l in rc.stderr.split("\n") if "error:" in l]
            results["Lateralus -> C"] = (float("nan"), "编译失败: " + (errs[0][:120] if errs else "?"))

    # ── 报告 ──
    print("input: three long lines (4096, 512, 2048 pixels), fastest of N runs")
    print("method: self-contained script per implementation; the empty-script")
    print("        baseline of the same language is subtracted (the C binary")
    print("        has no startup cost, so nothing is subtracted)")
    print()
    ref = results["Python reference"][0]
    for name, (t, o) in results.items():
        ms = f"{t * 1000:9.3f} ms" if t == t else "      n/a"
        ratio = f"{t / ref:6.2f}x" if (t == t and ref > 0) else "     —"
        print(f"  {name:24} {ms}   {ratio:>8}   checksum={o}")
    print()
    outs = {name: o for name, (t, o) in results.items()}
    agree = len(set(outs.values())) == 1
    print(f"  all checksums agree: {agree}  ->  {outs}")

    for f in (py_script, py_empty, ltl_path, py_out, js_out, node_empty, c_out):
        try:
            os.unlink(f)
        except OSError:
            pass
    try:
        os.unlink(W / "_b1.exe")
    except OSError:
        pass


if __name__ == "__main__":
    main()

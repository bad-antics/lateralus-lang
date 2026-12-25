"""
crosscheck.py — 跨语言逐位对拍:Python 参考实现 vs Lateralus 移植版。

对每一批随机端点:
  1. Python 侧算出像素序列
  2. 写一个只含端点的 .ltl,让 Lateralus 侧算出同样的序列并打印
  3. 逐字节比较两边的输出

用法:
    python crosscheck.py <lateralus 工作目录> <轮数> [每轮用例数]
"""
from __future__ import annotations

import os
import pathlib
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent / "reference"))
from bresenham import bresenham, brute_force_line  # noqa: E402

PY = sys.executable


def render_pairs(pts) -> str:
    return ";".join(f"{x},{y}" for x, y in pts)


def gen_params(rnd: random.Random, count: int):
    out = []
    for _ in range(count):
        out.append((
            rnd.randint(-40, 40), rnd.randint(-40, 40),
            rnd.randint(-40, 40), rnd.randint(-40, 40),
        ))
    return out


def build_ltl(params) -> str:
    pieces = [f'[{x0}, {y0}, {x1}, {y1}]' for x0, y0, x1, y1 in params]
    groups, cur, cur_len = [], [], 0
    for p in pieces:
        if cur and cur_len + len(p) + 2 > 64:
            groups.append(cur)
            cur, cur_len = [], 0
        cur.append(p)
        cur_len += len(p) + 2
    if cur:
        groups.append(cur)
    rows = []
    for gi, g in enumerate(groups):
        op = "    let params = " if gi == 0 else "        + "
        rows.append(op + "[" + ", ".join(g) + "]")
    body = "\n".join(rows)

    return f'''module examples.crosscheck

fn bresenham_pairs(x0: int, y0: int, x1: int, y1: int) -> str {{
    let mut dx = x1 - x0
    if dx < 0 {{ dx = 0 - dx }}
    let mut dy = y1 - y0
    if dy < 0 {{ dy = 0 - dy }}
    let mut sx = 1
    if x0 >= x1 {{ sx = 0 - 1 }}
    let mut sy = 1
    if y0 >= y1 {{ sy = 0 - 1 }}
    let mut err = dx - dy
    let mut x = x0
    let mut y = y0
    let mut out = ""
    while true {{
        if len(out) > 0 {{ out = out + ";" }}
        out = out + str(x) + "," + str(y)
        if x == x1 && y == y1 {{ break }}
        let e2 = 2 * err
        if e2 > 0 - dy {{
            err = err - dy
            x = x + sx
        }}
        if e2 < dx {{
            err = err + dx
            y = y + sy
        }}
    }}
    return out
}}

fn main() {{
{body}
    let mut t = 0
    while t < len(params) {{
        let x0 = params[t][0]
        let y0 = params[t][1]
        let x1 = params[t][2]
        let y1 = params[t][3]
        println(bresenham_pairs(x0, y0, x1, y1))
        t = t + 1
    }}
}}

main()
'''


def main() -> None:
    workdir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\lat-git").resolve()
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    per_round = int(sys.argv[3]) if len(sys.argv) > 3 else 25

    rnd = random.Random(20261222)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(workdir)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    total = 0
    mismatches = 0
    for r in range(rounds):
        params = gen_params(rnd, per_round)
        ltl = build_ltl(params)

        with tempfile.NamedTemporaryFile("w", suffix=".ltl", delete=False,
                                         encoding="utf-8", dir=str(workdir)) as f:
            f.write(ltl)
            tmp = f.name
        try:
            p = subprocess.run([PY, "-m", "lateralus_lang", "run", tmp],
                               capture_output=True, text=True, env=env, timeout=900)
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass

        if p.returncode != 0:
            print(f"  round {r}: Lateralus 运行失败 rc={p.returncode}")
            print("  " + p.stderr.strip()[:300])
            mismatches += len(params)
            continue

        lt_lines = [l for l in p.stdout.splitlines() if l.strip()]
        if len(lt_lines) != len(params):
            print(f"  round {r}: 输出行数 {len(lt_lines)} != 用例数 {len(params)}")
            mismatches += len(params)
            continue

        for (x0, y0, x1, y1), line in zip(params, lt_lines):
            total += 1
            py = render_pairs(bresenham(x0, y0, x1, y1))
            if line != py:
                mismatches += 1
                print(f"  MISMATCH round {r}")
                print(f"    endpoints : ({x0},{y0}) -> ({x1},{y1})")
                print(f"    python    : {py}")
                print(f"    lateralus : {line}")
            elif bresenham(x0, y0, x1, y1) != brute_force_line(x0, y0, x1, y1):
                mismatches += 1
                print(f"  NOT-INDEPENDENT round {r}: ({x0},{y0})->({x1},{y1})")

        print(f"  round {r}: {per_round} 个用例已对拍")

    print()
    print(f"共对拍 {total} 个随机用例,不一致 {mismatches} 个")
    if mismatches == 0 and total > 0:
        print("Python 参考实现与 Lateralus 移植版逐位一致")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())

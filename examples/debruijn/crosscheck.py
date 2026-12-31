"""
crosscheck.py — 跨语言逐位对拍:Python 参考实现 vs Lateralus 移植版。

对每一批随机 (k, n) 参数:
  1. Python 侧算出 B(k, n) 的序列
  2. 写一个只含参数的 .ltl,让 Lateralus 侧算出同样的序列并打印
  3. 逐字节比较两边的输出

输入是【随机生成】的 (k, n),不是手写的,所以两边必须真正算出同一个答案。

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
from debruijn import de_bruijn, de_bruijn_str, is_de_bruijn  # noqa: E402

PY = sys.executable


def gen_params(rnd: random.Random, count: int) -> list[tuple[int, int]]:
    out = []
    for _ in range(count):
        k = rnd.randint(2, 4)
        n = rnd.randint(1, 6)
        out.append((k, n))
    return out


def build_ltl(params: list[tuple[int, int]]) -> str:
    """生成一个只做计算的 .ltl,每行打印 <k> <n> <sequence>。"""
    groups: list[list[str]] = []
    g: list[str] = []
    glen = 0
    for k, n in params:
        p = f'[{k}, {n}]'
        if g and glen + len(p) + 2 > 64:
            groups.append(g)
            g = []
            glen = 0
        g.append(p)
        glen += len(p) + 2
    if g:
        groups.append(g)
    rows = []
    for gi, gg in enumerate(groups):
        op = "    let params = " if gi == 0 else "        + "
        rows.append(op + "[" + ", ".join(gg) + "]")

    body = "\n".join(rows)
    return f'''module examples.crosscheck

fn sym(x: int) -> str {{
    if x == 0 {{ return "0" }}
    if x == 1 {{ return "1" }}
    if x == 2 {{ return "2" }}
    if x == 3 {{ return "3" }}
    return "?"
}}

fn int_pow(base: int, exp: int) -> int {{
    let mut result = 1
    let mut b = base
    let mut e = exp
    while e > 0 {{
        if e % 2 == 1 {{ result = result * b }}
        b = b * b
        e = int(e / 2)
    }}
    return result
}}

fn db(a: list, out: str, k: int, n: int, t: int, p: int) -> str {{
    if t > n {{
        if n % p == 0 {{
            let mut i = 1
            while i <= p {{
                out = out + sym(a[i])
                i = i + 1
            }}
        }}
        return out
    }}
    a[t] = a[t - p]
    out = db(a, out, k, n, t + 1, p)
    let mut j = a[t - p] + 1
    while j < k {{
        a[t] = j
        out = db(a, out, k, n, t + 1, t)
        j = j + 1
    }}
    return out
}}

fn de_bruijn(k: int, n: int) -> str {{
    let mut a = []
    let mut z = 0
    while z < k * n + 1 {{ a = a + [0]; z = z + 1 }}
    return db(a, "", k, n, 1, 1)
}}

fn main() {{
{body}
    let mut t = 0
    while t < len(params) {{
        let k = params[t][0]
        let n = params[t][1]
        println(str(k) + "\\t" + str(n) + "\\t" + de_bruijn(k, n))
        t = t + 1
    }}
}}

main()
'''


def main() -> None:
    workdir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\lat-git").resolve()
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    per_round = int(sys.argv[3]) if len(sys.argv) > 3 else 12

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

        for (k, n), line in zip(params, lt_lines):
            total += 1
            parts = line.split("\t")
            if len(parts) != 3:
                print(f"  round {r}: 输出格式异常 {line!r}")
                mismatches += 1
                continue
            lt_k, lt_n, lt_seq = parts
            py_seq = de_bruijn_str(k, n)
            if (lt_k, lt_n) != (str(k), str(n)):
                mismatches += 1
                print(f"  MISMATCH(param) round {r}: got {lt_k},{lt_n} want {k},{n}")
            elif lt_seq != py_seq:
                mismatches += 1
                print(f"  MISMATCH round {r}")
                print(f"    k,n       : {k},{n}")
                print(f"    python    : {py_seq}")
                print(f"    lateralus : {lt_seq}")
            elif not is_de_bruijn(de_bruijn(k, n), k, n):
                mismatches += 1
                print(f"  NOT-DE-BRUIJN round {r}: B({k},{n})")

        print(f"  round {r}: {per_round} 个用例已对拍")

    print()
    print(f"共对拍 {total} 个随机用例,不一致 {mismatches} 个")
    if mismatches == 0 and total > 0:
        print("Python 参考实现与 Lateralus 移植版逐位一致 ✓")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())

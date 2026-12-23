"""
crosscheck.py — 跨语言逐位对拍:Python 参考实现 vs Lateralus 移植版。

对每一批随机输入:
  1. Python 侧算出 (最小旋转字符串, 起始下标)
  2. 写一个只含输入的 .ltl,让 Lateralus 侧算出同样的两件事并打印
  3. 逐字节比较两边的输出

关键点:输入是【随机生成】的,不是手写的,所以两边必须真正算出同一个答案,
而不是碰巧对上了固定答案。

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
from booth import least_rotation, rotation  # noqa: E402

PY = sys.executable
ALPHABETS = ["ab", "abc", "abcde", "0123456789", "ABCDEFGHIJ", "abcdefghijklmnopqrstuvwxyz"]


def ltl_escape(s: str) -> str:
    out = []
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        else:
            out.append(ch)
    return "".join(out)


def gen_inputs(rnd: random.Random, count: int) -> list[str]:
    out = []
    for _ in range(count):
        alpha = rnd.choice(ALPHABETS)
        n = rnd.randint(0, 40)
        out.append("".join(rnd.choice(alpha) for _ in range(n)))
    return out


def build_ltl(inputs: list[str]) -> str:
    """生成一个只做计算的 .ltl,每行打印 <index> <rotation> <start>。"""
    parts = []
    for s in inputs:
        parts.append(f'"{ltl_escape(s)}"')
    rows = []
    cur = "    let inputs = "
    groups: list[list[str]] = []
    g: list[str] = []
    glen = 0
    for p in parts:
        if g and glen + len(p) + 2 > 64:
            groups.append(g)
            g = []
            glen = 0
        g.append(p)
        glen += len(p) + 2
    if g:
        groups.append(g)
    for gi, gg in enumerate(groups):
        op = "    let inputs = " if gi == 0 else "        + "
        rows.append(op + "[" + ", ".join(gg) + "]")

    body = "\n".join(rows)
    return f'''module examples.crosscheck

fn least_rotation(s: str) -> int {{
    let n = len(s)
    if n == 0 {{ return 0 }}
    let s2 = s + s
    let mut i = 0
    let mut j = 1
    let mut k = 0
    while i < n && j < n && k < n {{
        let a = s2[i + k]
        let b = s2[j + k]
        if a == b {{
            k = k + 1
        }} else if a > b {{
            i = i + k + 1
            if i <= j {{ i = j + 1 }}
            k = 0
        }} else {{
            j = j + k + 1
            if j <= i {{ j = i + 1 }}
            k = 0
        }}
    }}
    if i < j {{ return i }}
    return j
}}

fn rotation(s: str, start: int) -> str {{
    return slice(s, start, len(s)) + slice(s, 0, start)
}}

fn main() {{
{body}
    let mut t = 0
    while t < len(inputs) {{
        let s = inputs[t]
        println(str(t) + "\\t" + rotation(s, least_rotation(s)) + "\\t" + str(least_rotation(s)))
        t = t + 1
    }}
}}

main()
'''


def main() -> None:
    workdir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\lat-git").resolve()
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    per_round = int(sys.argv[3]) if len(sys.argv) > 3 else 40

    rnd = random.Random(20261222)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(workdir)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    total = 0
    mismatches = 0
    for r in range(rounds):
        inputs = gen_inputs(rnd, per_round)
        ltl = build_ltl(inputs)

        with tempfile.NamedTemporaryFile("w", suffix=".ltl", delete=False,
                                         encoding="utf-8", dir=str(workdir)) as f:
            f.write(ltl)
            tmp = f.name
        try:
            p = subprocess.run([PY, "-m", "lateralus_lang", "run", tmp],
                               capture_output=True, text=True, env=env, timeout=600)
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass

        if p.returncode != 0:
            print(f"  round {r}: Lateralus 运行失败 rc={p.returncode}")
            print("  " + p.stderr.strip()[:300])
            mismatches += len(inputs)
            continue

        lt_lines = [l for l in p.stdout.splitlines() if l.strip()]
        if len(lt_lines) != len(inputs):
            print(f"  round {r}: 输出行数 {len(lt_lines)} != 用例数 {len(inputs)}")
            mismatches += len(inputs)
            continue

        for idx, (s, line) in enumerate(zip(inputs, lt_lines)):
            total += 1
            # Python 侧的答案
            py_idx = least_rotation(s)
            py_rot = rotation(s, py_idx)
            # Lateralus 侧的答案: <t>\t<rotation>\t<start>
            parts = line.split("\t")
            if len(parts) != 3:
                print(f"  round {r} case {idx}: 输出格式异常 {line!r}")
                mismatches += 1
                continue
            lt_rot, lt_start = parts[1], parts[2]
            # 起始下标必须也完全一致(两边都是 min(i, j),应当返回同一个最小下标)
            if lt_rot != py_rot:
                mismatches += 1
                print(f"  MISMATCH round {r} case {idx}")
                print(f"    input       : {s!r}")
                print(f"    python      : {py_rot!r} (start {py_idx})")
                print(f"    lateralus   : {lt_rot!r} (start {lt_start})")
            elif int(lt_start) != py_idx:
                mismatches += 1
                print(f"  MISMATCH(start) round {r} case {idx}: {s!r}")
                print(f"    python start={py_idx}  lateralus start={lt_start}")
                print(f"    python rot={py_rot!r}  lateralus rot={lt_rot!r}")

        print(f"  round {r}: {per_round} 个用例已对拍")

    print()
    print(f"共对拍 {total} 个随机用例,不一致 {mismatches} 个")
    if mismatches == 0 and total > 0:
        print("Python 参考实现与 Lateralus 移植版逐位一致 ✓")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())

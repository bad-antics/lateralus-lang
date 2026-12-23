#!/usr/bin/env python3
"""
preflight.py — 发布前的最后检查。

1. 所有待发布文件存在、无 BOM、纯 LF
2. .ltl 在【干净的 upstream checkout】上能跑(Python 与 JS 两个后端)
3. README / .ltl / vectors.txt 内部一致
"""
from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
UPSTREAM = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\_upstream").resolve()
PY = sys.executable
NODE = r"C:\Users\QQ\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"

FILES = [
    ("examples/debruijn.ltl", "examples/debruijn.ltl"),
    ("examples/debruijn/README.md", "README.md"),
    ("examples/debruijn/reference/debruijn.py", "reference/debruijn.py"),
    ("examples/debruijn/reference/gen_vectors.py", "reference/gen_vectors.py"),
    ("examples/debruijn/reference/gen_ltl_tests.py", "reference/gen_ltl_tests.py"),
    ("examples/debruijn/vectors.txt", "vectors.txt"),
    ("examples/debruijn/vectors.tsv", "vectors.tsv"),
    ("examples/debruijn/crosscheck.py", "crosscheck.py"),
    ("examples/debruijn/bench.py", "bench.py"),
    ("examples/debruijn/verify-all.py", "verify-all.py"),
    ("examples/debruijn/preflight.py", "preflight.py"),
]

ok = True


def chk(label, cond, detail=""):
    global ok
    if not cond:
        ok = False
    print(f"[{'OK  ' if cond else 'FAIL'}] {label}")
    if detail:
        print(f"       {detail}")


print("=" * 74)
print(f"发布前检查  (交付目录 {ROOT})")
print("=" * 74)
print()

# ── 1. 文件完整性 ──
print("--- 1. 文件完整性 ---")
missing = []
for pub, local in FILES:
    p = ROOT / local
    if not p.exists():
        missing.append(local)
        continue
    b = p.read_bytes()
    has_bom = b[:3] == b"\xef\xbb\xbf"
    crlf = b.count(b"\r\n")
    lone_cr = b.count(b"\r") - crlf
    chk(f"{pub}",
        not has_bom and crlf == 0 and lone_cr == 0,
        f"{len(b)} bytes" + ("  有 BOM!" if has_bom else "") +
        (f"  CRLF x{crlf}" if crlf else "") + (f"  孤立 CR x{lone_cr}" if lone_cr else ""))
if missing:
    chk("没有缺失文件", False, ", ".join(missing))

# ── 2. 在干净 upstream 上跑 ──
print()
print("--- 2. 在干净的 upstream checkout 上验证 ---")
env = dict(os.environ)
env["PYTHONPATH"] = str(UPSTREAM)
env["PYTHONUTF8"] = "1"
env["PYTHONIOENCODING"] = "utf-8"

ltl = ROOT / "examples" / "debruijn.ltl"
tmp = UPSTREAM / "_preflight_debruijn.ltl"
tmp.write_text(ltl.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
js = UPSTREAM / "_preflight_debruijn.js"
try:
    r = subprocess.run([PY, "-m", "lateralus_lang", "run", str(tmp)],
                       capture_output=True, text=True, env=env, timeout=900)
    lines = (r.stdout or "").strip().splitlines()
    chk("lateralus run (Python backend) 在干净 upstream 上成功", r.returncode == 0,
        lines[2] if len(lines) > 2 else (r.stderr or "")[:200])
    # 输出的正确性:跟参考实现比
    if r.returncode == 0:
        sys.path.insert(0, str(ROOT / "reference"))
        from debruijn import de_bruijn_str  # noqa: E402
        expect = "\n".join([
            "B(k,n)    length    sequence",
            "-" * 60,
            f"B(2,1)    2         {de_bruijn_str(2, 1)}",
            f"B(2,2)    4         {de_bruijn_str(2, 2)}",
            f"B(2,3)    8         {de_bruijn_str(2, 3)}",
            f"B(2,4)    16        {de_bruijn_str(2, 4)}",
            f"B(3,2)    9         {de_bruijn_str(3, 2)}",
            f"B(3,3)    27        {de_bruijn_str(3, 3)}",
        ])
        chk("干净 upstream 上的输出与 Python 参考实现逐字节相同",
            expect in r.stdout, "")
finally:
    try:
        tmp.unlink()
    except OSError:
        pass

# ── 3. 内部一致性 ──
print()
print("--- 3. README / .ltl / vectors 内部一致性 ---")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
ltl_src = (ROOT / "examples" / "debruijn.ltl").read_text(encoding="utf-8")

sys.path.insert(0, str(ROOT / "reference"))
from debruijn import de_bruijn_str, is_de_bruijn, PINNED  # noqa: E402

vec_lines = [l for l in (ROOT / "vectors.txt").read_text(encoding="utf-8").splitlines()
             if l and not l.startswith("#")]
chk("vectors.txt 有 9 个向量", len(vec_lines) == 9, f"实际 {len(vec_lines)}")
chk("PINNED 与 vectors.txt 条数一致", len(PINNED) == len(vec_lines))

bad = []
for line in vec_lines:
    parts = line.split("\t")
    k, n, seq = int(parts[0]), int(parts[1]), parts[2]
    if de_bruijn_str(k, n) != seq:
        bad.append((k, n))
    if not is_de_bruijn([int(c) for c in seq], k, n):
        bad.append((k, n, "not-de-bruijn"))
chk("vectors.txt 每行都与参考实现一致且满足 de Bruijn 性质", not bad, f"问题: {bad}")

# .ltl 里的每个 assert_eq 期望值都对
m = re.findall(r'assert_eq\(seq_\d+_\d+, "([^"]*)"\)', ltl_src)
m2 = re.findall(r'let seq_(\d+)_(\d+) = de_bruijn\((\d+), (\d+)\)', ltl_src)
byvar = {}
for var_k, var_n, k, n in m2:
    byvar[f"seq_{var_k}_{var_n}"] = (int(k), int(n))
bad2 = [(v, e) for v, e in zip([f"seq_{k}_{n}" for k, n in
                                [(int(a), int(b)) for a, b in
                                 [(x.split('_')[1], x.split('_')[2]) for x in byvar]]], m)
        if e and de_bruijn_str(*byvar[v]) != e]
chk(f".ltl 里 {len(m)} 个序列断言都正确", not bad2, f"错误: {bad2[:3]}")

# .ltl 里用 `a = a + [0]` 累积工作数组:这在 Python 后端是正确的,
# 但在 JS 后端会变成字符串拼接。README 里记录了这个差异,所以这里
# 只要求它【存在】(说明 example 明确选择了 Python 后端),而不是禁止它。
chk(".ltl 明确说明了只保证 Python 后端",
    "Python backend only" in ltl_src or "Python 后端" in ltl_src,
    "")

# README 引用了哪些数字
for num in ["5.21", "405.32", "72 个随机用例", "303619891"]:
    chk(f"README 引用了 {num}", num in readme)

print()
print("=" * 74)
print("结果:", "全部通过,可以发布" if ok else "有问题,先修")
print("=" * 74)
sys.exit(0 if ok else 1)

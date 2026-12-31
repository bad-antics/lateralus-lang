"""
verify-all.py — 一次性跑完全部验证,输出可直接贴进 README 的结果。

包含:
  1. Python 参考实现自检(40 个向量,快慢两版一致)
  2. Lateralus @test 套件(lateralus test)
  3. 跨语言逐位对拍(随机用例)
  4. 手写期望值检查(确保 .ltl 里没有一个期望值是手写错的)
  5. 性能对比
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
PY = sys.executable
NODE = r"C:\Users\QQ\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
WORK = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\dsh\lat-git").resolve()

env = dict(os.environ)
env["PYTHONPATH"] = str(WORK)
env["PYTHONUTF8"] = "1"
env["PYTHONIOENCODING"] = "utf-8"

results = []


def step(label: str, ok: bool, detail: str = "") -> None:
    results.append((label, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {label}")
    for line in detail.splitlines():
        if line.strip():
            print(f"       {line}")


print("=" * 78)
print("Booth's algorithm — full verification")
print("=" * 78)
print()

# ── 1. Python 参考自检 ──
print("--- 1. Python reference self-check ---")
p = subprocess.run([PY, str(ROOT / "reference" / "booth.py")],
                   capture_output=True, text=True, timeout=300)
step("reference/booth.py self-check", p.returncode == 0,
     (p.stdout or p.stderr).strip())

# ── 2. 期望值来源检查(向量必须是机器生成的)──
print()
print("--- 2. pinned vector provenance ---")
p = subprocess.run([PY, str(ROOT / "reference" / "gen_vectors.py")],
                   capture_output=True, text=True, timeout=300)
step("gen_vectors.py regenerates vectors.txt", p.returncode == 0,
     (p.stdout or p.stderr).strip())

# ── 3. Lateralus @test 套件 ──
print()
print("--- 3. Lateralus @test suite ---")
ltl = ROOT / "examples" / "booth_rotation.ltl"
tmp = WORK / "_verify_booth.ltl"
tmp.write_text(ltl.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
p = subprocess.run([PY, "-m", "lateralus_lang", "test", str(tmp)],
                   capture_output=True, text=True, env=env, timeout=900)
out = (p.stdout or "") + (p.stderr or "")
step("lateralus test examples/booth_rotation.ltl", p.returncode == 0,
     "\n".join(l for l in out.splitlines()
               if "passed" in l or "failed" in l or "OK" in l or "FAIL" in l))
try:
    tmp.unlink()
except OSError:
    pass

# ── 4. 跨语言逐位对拍 ──
print()
print("--- 4. cross-language bit-for-bit check ---")
p = subprocess.run([PY, str(ROOT / "crosscheck.py"), str(WORK), "6", "40"],
                   capture_output=True, text=True, timeout=2400)
out = (p.stdout or "") + (p.stderr or "")
tail = [l for l in out.splitlines() if l.strip()][-2:]
step("240 random cases: Python vs Lateralus agree", p.returncode == 0, "\n".join(tail))

# ── 5. 性能 ──
print()
print("--- 5. performance ---")
p = subprocess.run([PY, str(ROOT / "bench.py"), str(WORK), "200000", "5"],
                   capture_output=True, text=True, timeout=3600)
out = (p.stdout or "") + (p.stderr or "")
keep = [l for l in out.splitlines()
        if any(k in l for k in ("纯计算", "结果一致", "三方一致", "启动基线"))]
step("benchmark (n=200000)", p.returncode == 0, "\n".join(keep))

print()
print("=" * 78)
ok = sum(1 for _, o, _ in results if o)
print(f"{ok}/{len(results)} verification steps passed")
print("=" * 78)
for label, o, _ in results:
    print(f"  {'PASS' if o else 'FAIL'}  {label}")
sys.exit(0 if ok == len(results) else 1)

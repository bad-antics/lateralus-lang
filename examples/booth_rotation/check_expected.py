"""校验 Lateralus 文件里手写的每个期望值是否正确"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent / "reference"))
from booth import brute_force_least_rotation  # noqa: E402

# 从 .ltl 里抽出所有 assert_eq(least_rotation_string("X"), "Y")
import re

ltl = (pathlib.Path(__file__).parent / "examples" / "booth_rotation.ltl").read_text(encoding="utf-8")
pat = re.compile(r'assert_eq\(least_rotation_string\("((?:[^"\\]|\\.)*)"\),\s*"((?:[^"\\]|\\.)*)"\)')
bad = 0
n = 0
for m in pat.finditer(ltl):
    inp, exp = m.group(1), m.group(2)
    real = brute_force_least_rotation(inp)
    n += 1
    if real != exp:
        bad += 1
        print(f"  WRONG  input={inp!r}  我写的={exp!r}  实际={real!r}")
print(f"\n检查了 {n} 个手写期望值, {bad} 个错误")

# 也检查 assert_eq(least_rotation("X"), N)
pat2 = re.compile(r'assert_eq\(least_rotation\("((?:[^"\\]|\\.)*)"\),\s*(\d+)\)')
n2 = 0
for m in pat2.finditer(ltl):
    inp, idx = m.group(1), int(m.group(2))
    real = brute_force_least_rotation(inp)
    # 检查该下标的旋转确实是最小旋转
    rot = inp[idx:] + inp[:idx]
    n2 += 1
    if rot != real:
        bad += 1
        print(f"  WRONG  input={inp!r} index={idx} -> {rot!r}, 最小应为 {real!r}")
print(f"检查了 {n2} 个手写下标")
sys.exit(1 if bad else 0)

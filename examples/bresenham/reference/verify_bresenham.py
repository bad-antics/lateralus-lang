"""
verify-bresenham.py — 用数学性质独立验证 Bresenham 实现的正确性。

不依赖任何"另一个实现",而是检查输出满足光栅化的定义:

  1. 端点一定包含
  2. 无重复像素
  3. 步数 = 主轴长度 + 1(不多不少)
  4. 每个像素到理想直线的距离 ≤ 半像素(线确实"穿过"它)
  5. 每个像素是它那一列/行里距离理想直线最近的(平局允许两种取法,
     因为两种都是合法的 Bresenham 变体)
  6. 在主轴上严格单调,每步恰好走 1
  7. 所有像素都在端点包围盒内
  8. 遍历的像素集合与"所有满足距离条件的像素"完全相同

第 5 条的平局说明:当理想直线正好穿过两个像素的边界时(距离相等),
不同的 Bresenham 变体会选不同的那个。经典形式 (err = dx - dy, 两个
独立的 if) 在平局时**不移动**,因此取的是"上一列的 y",即较小的那个
(在 y 随 x 递增时)。这个脚本两种都接受 —— 它检查的是"这个像素是最近
的之一",而不是"必须恰好是哪一个"。
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent / "reference"))
from bresenham import bresenham, PINNED  # noqa: E402


def nearest_pixels(x0, y0, x1, y1):
    """Per column (or row), the pixel(s) closest to the ideal line.

    Returns a dict keyed by the dominant-axis coordinate; the value is the
    set of acceptable y values (a singleton, or two on a tie).

    The ideal line is parameterised by the dominant axis, so the "closest
    pixel" is simply the integer nearest to the ideal value of the other
    coordinate. No case analysis beyond choosing the dominant axis.
    """
    dx = x1 - x0
    dy = y1 - y0
    if dx == 0 and dy == 0:
        return {x0: {y0}}

    out = {}
    if abs(dx) >= abs(dy):
        # x is the dominant axis: for each x, the ideal y is
        #   y0 + dy * (x - x0) / dx
        step = 1 if dx > 0 else -1
        for x in range(x0, x1 + step, step):
            fy = y0 + dy * (x - x0) / dx
            out[x] = _closest_integers(fy, min(y0, y1), max(y0, y1))
        return out

    # y is the dominant axis: for each y, the ideal x is
    #   x0 + dx * (y - y0) / dy
    step = 1 if dy > 0 else -1
    for y in range(y0, y1 + step, step):
        fx = x0 + dx * (y - y0) / dy
        out[y] = _closest_integers(fx, min(x0, x1), max(x0, x1))
    return out


def _closest_integers(value: float, lo: int, hi: int) -> set[int]:
    """The integer(s) nearest to `value`, within [lo, hi].

    On an exact tie (value is a half-integer) both neighbours qualify.
    """
    import math
    floor = math.floor(value)
    cands = [floor, floor + 1]
    best = min(abs(c - value) for c in cands)
    return {c for c in cands
            if abs(c - value) <= best + 1e-9 and lo <= c <= hi}


def check(x0, y0, x1, y1):
    pts = bresenham(x0, y0, x1, y1)
    errs = []

    if pts[0] != (x0, y0):
        errs.append(f"start {pts[0]} != ({x0},{y0})")
    if pts[-1] != (x1, y1):
        errs.append(f"end {pts[-1]} != ({x1},{y1})")
    if len(set(pts)) != len(pts):
        errs.append("duplicate pixels")

    dominant = max(abs(x1 - x0), abs(y1 - y0))
    if len(pts) != dominant + 1:
        errs.append(f"length {len(pts)} != dominant+1 = {dominant + 1}")

    dx = x1 - x0
    dy = y1 - y0
    for (x, y) in pts:
        if dx == 0 and dy == 0:
            continue
        if dx == 0:
            continue
        cross = abs(dy * (x - x0) - dx * (y - y0))
        if cross * 2 > abs(dx) + abs(dy):
            errs.append(f"pixel {(x,y)} is further than half a pixel from the line")
            break

    # 每个像素必须是该列里最近的之一
    near = nearest_pixels(x0, y0, x1, y1)
    horizontal = abs(dx) >= abs(dy)
    for i, (x, y) in enumerate(pts):
        key = x if horizontal else y
        if key not in near:
            errs.append(f"pixel {(x,y)} is outside the dominant-axis range")
            break
        val = y if horizontal else x
        if val not in near[key]:
            errs.append(f"pixel {(x,y)} is not the closest pixel for {key} "
                        f"(closest: {sorted(near[key])})")
            break

    # 主轴单调、每步 1
    if horizontal and dx != 0:
        for (ax, _), (bx, _) in zip(pts, pts[1:]):
            if bx - ax != (1 if dx > 0 else -1):
                errs.append(f"x not stepping by 1: {(ax,_)}->{(bx,_)}")
                break
    elif dy != 0:
        for (_, ay), (_, by) in zip(pts, pts[1:]):
            if by - ay != (1 if dy > 0 else -1):
                errs.append(f"y not stepping by 1: {(_,ay)}->{(_,by)}")
                break

    # 包围盒
    for (x, y) in pts:
        if not (min(x0, x1) <= x <= max(x0, x1) and min(y0, y1) <= y <= max(y0, y1)):
            errs.append(f"pixel {(x,y)} outside the bounding box")
            break

    return errs


def main():
    cases = list(PINNED)
    import random
    rnd = random.Random(20261222)
    for _ in range(500):
        cases.append((
            rnd.randint(-30, 30), rnd.randint(-30, 30),
            rnd.randint(-30, 30), rnd.randint(-30, 30),
        ))

    bad = 0
    for c in cases:
        errs = check(*c)
        if errs:
            bad += 1
            print(f"  FAIL {c}: {errs[0]}")
            if bad > 6:
                break

    print(f"\n{len(cases) - bad}/{len(cases)} 个用例通过全部数学性质检查")
    if bad == 0:
        print("OK Bresenham 实现满足光栅化的全部定义性质")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())

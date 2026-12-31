"""Fixed-point discrete PID controller simulation (Python reference).

Pure 64-bit-safe integer arithmetic with truncation-toward-zero division
so results match the Lateralus C99 backend bit-for-bit.
"""
from __future__ import annotations

MOD = 1_000_000_007


def div_trunc(a: int, b: int) -> int:
    """Integer division truncating toward zero (matches C99 `/`)."""
    return -((-a) // b) if a < 0 else a // b


def clamp(val: int, lo: int, hi: int) -> int:
    if val < lo:
        return lo
    if val > hi:
        return hi
    return val


def simulate_pid(steps: int, sp: int, kp: int, ki: int, kd: int, u_max: int) -> int:
    """Simulate a damped second-order plant with anti-windup PID control."""
    y = 0
    v = 0
    integral = 0
    prev_err = sp
    max_y = 0
    sat_ticks = 0
    settle_tick = 0
    itae = 0
    int_limit = u_max * 20
    band = 500
    t = 0
    while t < steps:
        err = sp - y
        deriv = err - prev_err
        prev_err = err
        u_raw = div_trunc(kp * err + ki * integral + kd * deriv, 1000)
        u = clamp(u_raw, -u_max, u_max)
        if u != u_raw:
            sat_ticks += 1
        if u == u_raw or (u == u_max and err < 0) or (u == -u_max and err > 0):
            integral = clamp(integral + err, -int_limit, int_limit)
        dist = -6000 if (t % 5000 == 1200) else (4000 if (t % 7500 == 3700) else 0)
        acc = div_trunc(u + dist - div_trunc(v * 120, 1000) - div_trunc(y * 80, 1000), 4)
        v += acc
        y += div_trunc(v, 10)
        if y > max_y:
            max_y = y
        abs_err = -err if err < 0 else err
        if abs_err > band:
            settle_tick = t
        itae = (itae + (t + 1) * abs_err) % MOD
        t += 1
    return ((y % MOD) + (max_y % MOD) * 3 + sat_ticks * 7 + settle_tick * 11 + itae) % MOD


def main() -> None:
    r1 = simulate_pid(200_000, 100_000, 240, 35, 180, 50_000)
    r2 = simulate_pid(200_000, 80_000, 320, 50, 220, 40_000)
    r3 = simulate_pid(200_000, 120_000, 180, 25, 150, 60_000)
    print(f"{r1} {r2} {r3}")


if __name__ == "__main__":
    main()

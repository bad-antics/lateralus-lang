#!/usr/bin/env python3
"""Newmark-beta (average acceleration) damped-oscillator reference.

Original work for lateralus-lang bounty issue #1966 (MIT).
"""
import math

M, C, K = 1.0, 0.4, 4.0
DT = 1e-3
U0, V0 = 0.0, 0.0
AMP, OMEGA = 1.0, 3.0
STEPS = 500_000
FREE_TIMES = (0.25, 0.5, 1.0)


def newmark(steps, u0, v0, amp, omega):
    """Integrate m u'' + c u' + k u = amp sin(omega t); return (u, v, digest)."""
    c1 = 4.0 / (DT * DT)
    c2 = 4.0 / DT
    c3 = 2.0 / DT
    k_hat = K + C * c3 + M * c1
    half = 0.5 * DT
    u, v = u0, v0
    a = (0.0 - C * v0 - K * u0) / M
    digest = 0.0
    n = 1
    while n <= steps:
        t = float(n) * DT
        p = amp * math.sin(omega * t)
        u_new = (p + M * (c1 * u + c2 * v + a) + C * (c3 * u + v)) / k_hat
        a_new = c1 * (u_new - u) - c2 * v - a
        v_new = v + half * (a + a_new)
        u, v, a = u_new, v_new, a_new
        digest = digest + u * u + v * v
        n = n + 1
    return u, v, digest


def main():
    for t_end in FREE_TIMES:
        steps = int(round(t_end / DT))
        u, v, _ = newmark(steps, 1.0, 0.0, 0.0, 0.0)
        print(f"{u:.17g}")
        print(f"{v:.17g}")
    u, v, digest = newmark(STEPS, U0, V0, AMP, OMEGA)
    print(f"{u:.17g}")
    print(f"{v:.17g}")
    print(f"{digest:.17g}")


if __name__ == "__main__":
    main()

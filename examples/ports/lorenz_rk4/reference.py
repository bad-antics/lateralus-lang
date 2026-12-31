#!/usr/bin/env python3
"""Deterministic fixed-step RK4 Lorenz simulation with quantized checksums."""

SIGMA = 10.0
RHO = 28.0
BETA = 8.0 / 3.0
DT = 0.002
STEPS = 200_000


def deriv_x(x: float, y: float, _z: float) -> float:
    return SIGMA * (y - x)


def deriv_y(x: float, y: float, z: float) -> float:
    return x * (RHO - z) - y


def deriv_z(x: float, y: float, z: float) -> float:
    return x * y - BETA * z


def checksum(value: float, old_checksum: int) -> int:
    quantum = int(value * 1000.0)
    return (old_checksum * 131 + quantum) % 1000000007


def main() -> None:
    x = 1.0
    y = 1.0
    z = 1.0
    total = 0

    for _step in range(STEPS):
        ax1 = deriv_x(x, y, z)
        ay1 = deriv_y(x, y, z)
        az1 = deriv_z(x, y, z)

        x2 = x + DT * ax1 / 2.0
        y2 = y + DT * ay1 / 2.0
        z2 = z + DT * az1 / 2.0
        ax2 = deriv_x(x2, y2, z2)
        ay2 = deriv_y(x2, y2, z2)
        az2 = deriv_z(x2, y2, z2)

        x3 = x + DT * ax2 / 2.0
        y3 = y + DT * ay2 / 2.0
        z3 = z + DT * az2 / 2.0
        ax3 = deriv_x(x3, y3, z3)
        ay3 = deriv_y(x3, y3, z3)
        az3 = deriv_z(x3, y3, z3)

        x4 = x + DT * ax3
        y4 = y + DT * ay3
        z4 = z + DT * az3
        ax4 = deriv_x(x4, y4, z4)
        ay4 = deriv_y(x4, y4, z4)
        az4 = deriv_z(x4, y4, z4)

        x = x + DT * (ax1 + 2.0 * ax2 + 2.0 * ax3 + ax4) / 6.0
        y = y + DT * (ay1 + 2.0 * ay2 + 2.0 * ay3 + ay4) / 6.0
        z = z + DT * (az1 + 2.0 * az2 + 2.0 * az3 + az4) / 6.0

        total = checksum(x, total)
        total = checksum(y, total)
        total = checksum(z, total)

    print(STEPS)
    print(total)


if __name__ == "__main__":
    main()

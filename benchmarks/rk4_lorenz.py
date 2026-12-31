#!/usr/bin/env python3
"""Deterministic RK4 Lorenz attractor simulation with integer checksums over quantized state sums.

Used for validating Python-to-Lateralus ports and micro-bounties.
"""

def lorenz_deriv(state, sigma=10.0, rho=28.0, beta=8.0/3.0):
    x, y, z = state
    dx = sigma * (y - x)
    dy = x * (rho - z) - y
    dz = x * y - beta * z
    return (dx, dy, dz)

def rk4_step(state, dt):
    k1 = lorenz_deriv(state)
    
    state2 = (
        state[0] + 0.5 * dt * k1[0],
        state[1] + 0.5 * dt * k1[1],
        state[2] + 0.5 * dt * k1[2]
    )
    k2 = lorenz_deriv(state2)
    
    state3 = (
        state[0] + 0.5 * dt * k2[0],
        state[1] + 0.5 * dt * k2[1],
        state[2] + 0.5 * dt * k2[2]
    )
    k3 = lorenz_deriv(state3)
    
    state4 = (
        state[0] + dt * k3[0],
        state[1] + dt * k3[1],
        state[2] + dt * k3[2]
    )
    k4 = lorenz_deriv(state4)
    
    new_x = state[0] + (dt / 6.0) * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0])
    new_y = state[1] + (dt / 6.0) * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1])
    new_z = state[2] + (dt / 6.0) * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2])
    
    return (new_x, new_y, new_z)

def compute_checksum(steps=10000, dt=0.01):
    state = (1.0, 1.0, 1.0)
    quantized_sum = 0
    
    for _ in range(steps):
        state = rk4_step(state, dt)
        # Quantize state values by scaling and casting to integers for deterministic checksumming
        qx = int(state[0] * 1000.0)
        qy = int(state[1] * 1000.0)
        qz = int(state[2] * 1000.0)
        quantized_sum = (quantized_sum + qx + qy + qz) & 0xFFFFFFFF
        
    return quantized_sum

if __name__ == "__main__":
    chk = compute_checksum()
    print(f"RK4 Lorenz Checksum: {chk}")
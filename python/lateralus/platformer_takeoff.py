#!/usr/bin/env python3
"""
Python port for finding safe takeoff windows in a fixed-tick platformer.
Part of the Lateralus ecosystem tooling (bad-antics/lateralus-lang #3364).
"""

from typing import List, Tuple, Dict, Any, Optional

class PlatformerSim:
    def __init__(self, gravity: float = 1.0, jump_velocity: float = -10.0, max_ticks: int = 100):
        self.gravity = gravity
        self.jump_velocity = jump_velocity
        self.max_ticks = max_ticks

    def simulate_jump(self, start_x: float, start_y: float, obstacles: List[Dict[str, float]]) -> List[Tuple[float, float]]:
        """Simulates a jump trajectory tick-by-tick."""
        trajectory = []
        x, y = start_x, start_y
        vx, vy = 5.0, self.jump_velocity

        for tick in range(self.max_ticks):
            x += vx
            y += vy
            vy += self.gravity
            
            # Check collision with obstacles
            for obs in obstacles:
                if (
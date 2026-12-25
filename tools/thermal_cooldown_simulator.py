#!/usr/bin/env python3
"""Thermal Printer Row Cooldown Simulator.

A Python port of the thermal printer row cooldown simulation tool, designed
to model thermal accumulation, element dissipation, and adaptive speed throttling
for high-density thermal receipt/label printing.
"""

import sys
import math
from typing import List, Dict, Any, Optional

class ThermalSimulator:
    def __init__(
        self,
        ambient_temp: float = 25.0,
        max_print_temp: float = 65.0,
        target_cooldown_temp: float = 45.0,
        resistance: float = 100.0,
        voltage: float = 24.0,
        dot_heat_capacity: float = 0.005,
        cooling_coeff: float = 0.08,
        row_print_time_ms: float = 1.2
    ):
        """Initialize the thermal printer simulator with physical parameters.

        Args:
            ambient_temp: Ambient room temperature in Celsius.
            max_print_temp: Maximum allowable temperature before emergency pause (°C).
            target_cooldown_temp: Temperature to resume normal speed after pause (°C).
            resistance: Resistance of a single heating dot in Ohms.
            voltage: Supply voltage in Volts.
            dot_heat_capacity: Thermal mass coefficient of a dot.
            cooling_coeff: Newton's law of cooling dissipation coefficient.
            row_print_time_ms: Base duration to print a single row in milliseconds.
        """
        self.ambient_temp = ambient_temp
        self.max_print_temp = max_print_temp
        self.target_cooldown_temp = target_cooldown_temp
        
        # Energy per dot per row step: E = (V^2 / R) * t
        # Power in Watts, time in seconds
        power = (voltage ** 2) / resistance
        self.energy_per_dot = power * (row_print_time_ms / 1000.0)
        
        self.dot_heat_capacity = dot_heat_capacity
        self.cooling_coeff = cooling_coeff
        self.row_print_time_ms = row_print_time_ms

    def simulate_row(self, current_temp: float, active_dots: int, total_dots: int, elapsed_time_ms: Optional[float] = None) -> Dict[str, Any]:
        """Simulate printing a single row and calculate the resulting temperature.

        Args:
            current_temp: Current printhead/dot temperature in Celsius.
            active_dots: Number of energized heating dots in this row.
            total_dots: Total available heating dots in the row.
            elapsed_time_ms: Custom elapsed time for this row step (optional).

        Updated state dictionary containing temperature, pause required, etc.
        """
        dt = (elapsed_time_ms if elapsed_time_ms is not None else self.row_print_time_ms) / 1000.0

        # Heat input from energized dots
        heat_input = active_dots * self.energy_per_dot

        # Cooling dissipation (Newton's Law of Cooling)
        dissipation = self.cooling_coeff * (current_temp - self.ambient_temp) * dt

        # Temperature change: ΔT = (Heat Input - Dissipation) / Heat Capacity
        temp_delta = (heat_input - dissipation) / self.dot_heat_capacity
        new_temp = current_temp + temp_delta

        # Ensure temperature doesn't drop below ambient
        new_temp = max(self.ambient_temp, new_temp)

        # Check if thermal throttling / cooldown pause is required
        pause_required = False
        pause_duration_ms = 0.0

        if new_temp >= self.max_print_temp:
            pause_required = True
            # Estimate required pause to cool back to target_cooldown_temp
            # Using exponential decay approximation: T(t) = T_amb + (T_init - T_amb) * e^(-k*t)
            temp_excess_current = new_temp - self.ambient_temp
            temp_excess_target = self.target_cooldown_temp - self.ambient_temp
            if temp_excess_current > temp_excess_target and temp_excess_target > 0:
                # t = -ln(T_target / T_current) / k
                decay_ratio = temp_excess_target / temp_excess_current
                if decay_ratio > 0:
                    pause_duration_ms = max(1.0, -math.log(decay_ratio) / self.cooling_coeff * 1000.0)
                else:
                    pause_duration_ms = 10.0
            else:
                pause_duration_ms = 5.0

        return {
            "temperature": round(new_temp, 2),
            "heat_input_j": round(heat_input, 6),
            "dissipation_j": round(dissipation, 6),
            "pause_required": pause_required,
            -        "pause_duration_ms": round(pause_duration_ms, 2)
        }

    def simulate_job(self, row_dot_counts: List[int], total_dots: int = 384) -> List[Dict[str, Any]]:
        """Simulate an entire print job consisting of a sequence of row dot counts.

        Args:
            row_dot_counts: List containing the number of active dots per row.
            total_dots: Total row width capacity in dots.

        Returns:
            List of simulation step dictionaries for each row.
        """
        current_temp = self.ambient_temp
        history = []
        
        for idx, active_dots in enumerate(row_dot_counts):
            result = self.simulate_row(current_temp, active_dots, total_dots)
            current_temp = result["temperature"]
            
            # If a pause is triggered, simulate cooling during the pause
            if result["pause_required"]:
                pause_steps = int(result["pause_duration_ms"] / self.row_print_time_ms)
                for _ in range(max(1, pause_steps)):
                    cooling_res = self.simulate_row(current_temp, 0, total_dots)
                    current_temp = cooling_res["temperature"]
            
            history.append({
                "row": idx,
                "active_dots": active_dots,
                **result
            })
            
        return history


def main():
    """CLI entrypoint for thermal printer cooldown simulator."""
    simulator = ThermalSimulator()
    # Example test job: alternating low and high density rows
    sample_job = [50, 120, 300, 350, 380, 380, 370, 200, 50, 10, 50, 250, 370, 380]
    
    print(f"Starting Thermal Cooldown Simulation for {len(sample_job)} rows...")
    results = simulator.simulate_job(sample_job)
    
    for res in results:
        status = " [PAUSE]" if res["pause_required"] else ""
        print(f"Row {res['row']:3d} | Active Dots: {res['active_dots']:3d} | "
              f"Temp: {res['temperature']:6.2f}°C{status}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
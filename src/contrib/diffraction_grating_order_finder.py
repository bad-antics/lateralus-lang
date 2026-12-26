#!/usr/bin/env python3
"""Diffraction Grating Order Finder (Python Port).

Calculates possible diffraction orders (m) for a given diffraction grating,
incident light angle, wavelength, and maximum observable angle.
Grating equation: d * (sin(theta_m) + sin(theta_i)) = m * lambda
"""

import math
from typing import List, Dict, Union


def find_diffraction_orders(
    wavelength_nm: float,
    lines_per_mm: float,
    incident_angle_deg: float = 0.0,
    max_diffraction_angle_deg: float = 90.0
) -> Dict[str, Union[float, List[int]]]:
    """Calculate the valid diffraction orders (m) for a diffraction grating.

    Args:
        wavelength_nm: Wavelength of the incident light in nanometers (e.g., 532.0).
        lines_per_mm: Grating density in lines per millimeter (e.g., 600.0).
        incident_angle_deg: Angle of incidence in degrees relative to the normal (default 0.0).
        max_diffraction_angle_deg: Maximum absolute diffraction angle considered valid (default 90.0).

    Returns:
        A dictionary containing:
            - 'd_nm': Grating period (slit separation) in nanometers.
            - 'm_max': Theoretical maximum absolute order possible.
            - 'orders': Sorted list of integer diffraction orders that can be observed.
    """
    if wavelength_nm <= 0:
        raise ValueError("Wavelength must be strictly positive.")
    if lines_per_mm <= 0:
        raise ValueError("Grating line density must be strictly positive.")
    if not (0.0 <= max_diffraction_angle_deg <= 90.0):
        raise ValueError("Maximum diffraction angle must be between 0 and 90 degrees.")

    # Grating spacing d in mm, convert to nm (1 mm = 1e6 nm)
    d_mm = 1.0 / lines_per_mm
    d_nm = d_mm * 1e6

    theta_i_rad = math.radians(incident_angle_deg)
    theta_m_max_rad = math.radians(max_diffraction_angle_deg)

    sin_theta_i = math.sin(theta_i_rad)
    sin_theta_m_max = math.sin(theta_m_max_rad)

    # Maximum possible order based on absolute physical limits (sin(theta) <= 1)
    # d * (sin(theta_m) + sin(theta_i)) = m * lambda => m = d * (sin(theta_m) + sin(theta_i)) / lambda
    # For absolute max, sin(theta_m) = 1 (or based on max_diffraction_angle_deg)
    m_max_float = (d_nm * (sin_theta_m_max + abs(sin_theta_i))) / wavelength_nm
    m_abs_limit = int(math.floor(m_max_float))

    orders = set()
    for m in range(-m_abs_limit, m_abs_limit + 1):
        # Check if this order satisfies the equation within the max angle
        # sin(theta_m) = (m * lambda / d) - sin(theta_i)
        sin_theta_m = (m * wavelength_nm / d_nm) - sin_theta_i
        if abs(sin_theta_m) <= sin_theta_m_max + 1e-9:
            orders.add(m)

    return {
        "d_nm": d_nm,
        "m_max": m_abs_limit,
        "orders": sorted(list(orders))
    }


if __name__ == "__main__":
    # Example usage: 532 nm laser, 600 lines/mm grating, normal incidence
    res = find_diffraction_orders(wavelength_nm=532.0, lines_per_mm=600.0)
    print(f"Grating spacing d: {res['d_nm']:.2f} nm")
    print(f"Max absolute order: {res['m_max']}")
    print(f"Observable orders: {res['orders']}")
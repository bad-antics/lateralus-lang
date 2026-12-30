"""Python reference implementation of the daily snowpack and melt calculator."""

def simulate_snowpack(weather_series: list[tuple[float, float]]) -> tuple[float, float]:
    """Simulate daily snow accumulation and melt.

    Each weather entry is (snowfall, temperature).
    Snow melts only from the snowpack currently on the ground.
    Returns (peak_snowpack, total_melt).
    """
    snowpack = 0.0
    peak_snowpack = 0.0
    total_melt = 0.0

    for snowfall, temp in weather_series:
        snowpack += snowfall
        if snowfall > peak_snowpack:
            peak_snowpack = snowfall

        if temp > 0.0 and snowpack > 0.0:
            melt = temp * 2.0
            if melt > snowpack:
                melt = snowpack
            snowpack -= melt
            total_melt += melt

        if snowpack > peak_snowpack:
            peak_snowpack = snowpack

    return peak_snowpack, total_melt

if __name__ == "__main__":
    # Fixed weather series including accumulation, melt, thaw, and re-accumulation
    series = [
        (10.0, -2.0),
        (5.0, -1.0),
        (0.0, 4.0),   # thaw
        (2.0, 0.5),
        (15.0, -5.0),
        (0.0, 8.0),   # big thaw emptying the pack
        (1.0, -1.0),
    ]
    peak, melt = simulate_snowpack(series)
    print(f"Peak: {peak}, Melt: {melt}")

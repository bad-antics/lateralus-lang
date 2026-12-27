from dataclasses import dataclass
from typing import List, Tuple, Optional
from datetime import datetime, timedelta

@dataclass(frozen=True)
class TemperatureReading:
    timestamp: datetime
    temperature: float

@dataclass(frozen=True)
class ExcursionInterval:
    start_time: datetime
    end_time: datetime
    reading_count: int
    peak_deviation: float

def summarize_temperature_excursions(
    readings: List[TemperatureReading],
    min_temp: float,
    max_temp: float,
    max_gap: timedelta = timedelta(minutes=1)
) -> List[ExcursionInterval]:
    """
    Summarize cold-chain temperature excursions from a sequence of timestamped readings.
    
    A reading is an excursion if it is strictly less than min_temp or strictly greater than max_temp.
    Readings outside the [min_temp, max_temp] inclusive range are grouped into contiguous intervals.
    If the time gap between consecutive readings in an excursion exceeds `max_gap`, the interval is broken.
    
    Returns a list of ExcursionInterval objects detailing each sustained excursion.
    """
    if not readings:
        return []

    sorted_readings = sorted(readings, key=lambda r: r.timestamp)
    excursions: List[ExcursionInterval] = []

    current_start: Optional[datetime] = None
    current_end: Optional[datetime] = None
    count = 0
    peak_dev = 0.0

    def is_excursion(temp: float) -> bool:
        return temp < min_temp or temp > max_temp

    def calc_deviation(temp: float) -> float:
        if temp < min_temp:
            return min_temp - temp
        elif temp > max_temp:
            return temp - max_temp
        return 0.0

    for i, reading in enumerate(sorted_readings):
        if is_excursion(reading.temperature):
            dev = calc_deviation(reading.temperature)
            if current_start is None:
                # Start a new excursion interval
                current_start = reading.timestamp
                current_end = reading.timestamp
                count = 1
                peak_dev = dev
            else:
                # Check if gap exceeds max_gap from previous reading
                prev_reading = sorted_readings[i - 1]
                if (reading.timestamp - prev_reading.timestamp) > max_gap:
                    # Finalize current excursion
                    excursions.append(ExcursionInterval(
                        start_time=current_start,
                        end_time=current_end,
                        reading_count=count,
                        peak_deviation=peak_dev
                    ))
                    # Start new excursion
                    current_start = reading.timestamp
                    current_end = reading.timestamp
                    count = 1
                    peak_dev = dev
                else:
                    # Continue current excursion
                    current_end = reading.timestamp
                    count += 1
                    if dev > peak_dev:
                        peak_dev = dev
        else:
            # Within normal limits; finalize active excursion if any
            if current_start is not None:
                excursions.append(ExcursionInterval(
                    start_time=current_start,
                    end_time=current_end,
                    reading_count=count,
                    peak_deviation=peak_dev
                ))
                current_start = None
                current_end = None
                count = 0
                peak_dev = 0.0

    # Flush any trailing excursion
    if current_start is not None:
        excursions.append(ExcursionInterval(
            start_time=current_start,
            end_time=current_end,
            reading_count=count,
            peak_deviation=peak_dev
        ))

    return excursions
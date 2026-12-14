from typing import List, Tuple

def compute_minimum_berths(port_calls: List[Tuple[int, int]]) -> Tuple[int, int, int]:
    """
    Compute minimum berths, the first minute of peak occupancy, and total occupied 
    berth-minutes for a set of port calls given as half-open intervals [arrival, departure).
    
    Args:
        port_calls: A list of tuples representing (arrival, departure) times.
        
    Returns:
        A tuple of (min_berths, first_peak_minute, total_berth_minutes).
    """
    if not port_calls:
        return (0, 0, 0)

    events = []
    total_berth_minutes = 0

    for arrival, departure in port_calls:
        if departure > arrival:
            total_berth_minutes += (departure - arrival)
        # Event tuples: (time, type, duration_identifier)
        # type: -1 for departure, +1 for arrival
        # By sorting departure (-1) before arrival (+1) at the same minute,
        # we ensure that a ship departing at minute T frees up a berth before
        # a ship arriving at minute T requires one.
        events.append((arrival, 1, departure))
        events.append((departure, -1, arrival))

    # Sort events by time. If times are equal, departures (-1) come before arrivals (+1).
    events.sort(key=lambda x: (x[0], x[1]))

    current_berths = 0
    max_berths = 0
    first_peak_minute = 0
    
    # To correctly capture the first minute of peak occupancy when multiple minutes 
    # might share the max berth count, we track the state changes minutely or event-wise.
    # Since events happen at specific discrete timestamps, we can iterate through them.
    
    # Group events by timestamp to evaluate occupancy levels accurately across time
    i = 0
    n = len(events)
    while i < n:
        current_time = events[i][0]
        # Process all events happening at current_time
        while i < n and events[i][0] == current_time:
            _, event_type, _ = events[i]
            current_berths += event_type
            i += 1
            
        if current_berths > max_berths:
            max_berths = current_berths
            first_peak_minute = current_time

    return (max_berths, first_peak_minute, total_berth_minutes)
from dataclasses import dataclass
from typing import Any, Iterable, List, Sequence, Union


@dataclass
class Event:
    timestamp: float
    data: Any


@dataclass
class Session:
    start_time: float
    end_time: float
    events: List[Event]

    @property
    def duration(self) -> float:
        if not self.events:
            return 0.0
        return self.end_time - self.start_time

    @property
    def count(self) -> int:
        return len(self.events)


def split_into_sessions(
    events: Iterable[Union[Event, tuple[float, Any], dict[str, Any]]],
    idle_gap: float = 300.0,
) -> List[Session]:
    """Split a collection of timestamped events into discrete idle-gap sessions.

    Parameters:
    - events: An iterable of Event objects, or tuples of (timestamp, data), or dicts with 'timestamp' and 'data'.
    - idle_gap: The maximum allowable gap (in seconds) between consecutive events in the same session.

    Returns:
    - A list of Session objects, ordered chronologically.
    """
    normalized_events: List[Event] = []
    for item in events:
        if isinstance(item, Event):
            normalized_events.append(item)
        elif isinstance(item, (tuple, list)) and len(item) == 2:
            normalized_events.append(Event(timestamp=float(item[0]), data=item[1]))
        elif isinstance(item, dict) and "timestamp" in item:
            normalized_events.append(
                Event(timestamp=float(item["timestamp"]), data=item.get("data", item))
            )
        else:
            raise ValueError(f"Unsupported event representation: {item}")

    if not normalized_events:
        return []

    # Sort events strictly by timestamp to guarantee chronological integrity
    sorted_events = sorted(normalized_events, key=lambda e: e.timestamp)

    sessions: List[Session] = []
    current_session_events: List[Event] = [sorted_events[0]]

    for prev_event, curr_event in zip(sorted_events[:-1], sorted_events[1:]):
        gap = curr_event.timestamp - prev_event.timestamp
        if gap > idle_gap:
            # Finalize current session and start a new one
            sessions.append(
                Session(
                    start_time=current_session_events[0].timestamp,
                    end_time=current_session_events[-1].timestamp,
                    events=current_session_events,
                )
            )
            current_session_events = [curr_event]
        else:
            current_session_events.append(curr_event)

    # Append the final remaining session
    if current_session_events:
        sessions.append(
            Session(
                start_time=current_session_events[0].timestamp,
                end_time=current_session_events[-1].timestamp,
                events=current_session_events,
            )
        )

    return sessions
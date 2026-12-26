from datetime import datetime, timedelta

def add_days(dt: datetime, days: int) -> datetime:
    """Add a number of days to a datetime object, preserving milliseconds/microseconds."""
    new_dt = dt + timedelta(days=days)
    return new_dt

def add_seconds(dt: datetime, seconds: float) -> datetime:
    """Add seconds to a datetime object, preserving milliseconds/microseconds."""
    new_dt = dt + timedelta(seconds=seconds)
    return new_dt

def now() -> datetime:
    """Return current UTC datetime with full microsecond precision."""
    return datetime.utcnow()
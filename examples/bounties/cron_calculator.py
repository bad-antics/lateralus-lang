#!/usr/init/env python3
"""Cron Next-Fire Calculator (5-field, pinned vectors) for Lateralus Bounties."""
import sys
import re
from datetime import datetime, timezone, timedelta

def parse_field(field_str, min_val, max_val):
    if field_str == '*':
        return set(range(min_val, max_val + 1))
    
    values = set()
    parts = field_str.split(',')
    for part in parts:
        step = 1
        if '/' in part:
            range_part, step_str = part.split('/', 1)
            try:
                step = int(step_str)
                if step <= 0:
                    raise ValueError
            except ValueError:
                sys.stderr.write(f"Error: Invalid step in expression: {part}\n")
                sys.exit(1)
        else:
            range_part = part

        if range_part == '*':
            sub_range = range(min_val, max_val + 1, step)
            values.update(sub_range)
        elif '-' in range_part:
            start_str, end_str = range_part.split('-', 1)
            try:
                start = int(start_str)
                end = int(end_str)
            except ValueError:
                sys.stderr.write(f"Error: Invalid range in expression: {part}\n")
                sys.exit(1)
            if start < min_val or end > max_val or start > end:
                sys.stderr.write(f"Error: Range out of bounds: {part}\n")
                sys.exit(1)
            values.update(range(start, end + 1, step))
        else:
            try:
                val = int(range_part)
            except ValueError:
                sys.stderr.write(f"Error: Invalid value in expression: {part}\n")
                sys.exit(1)
            if val < min_val or val > max_val:
                sys.stderr.write(f"Error: Value out of bounds: {part}\n")
                sys.exit(1)
            # If a single value has a step, it acts from that value to max_val
            if step > 1:
                values.update(range(val, max_val + 1, step))
            else:
                values.add(val)
    return values

def parse_cron(cron_expr):
    fields = cron_expr.strip().split()
    if len(fields) != 5:
        sys.stderr.write(f"Error: Cron expression must have exactly 5 fields, got {len(fields)}\n")
        sys.exit(1)
    
    minutes = parse_field(fields[0], 0, 59)
    hours = parse_field(fields[1], 0, 23)
    days_of_month = parse_field(fields[2], 1, 31)
    months = parse_field(fields[3], 1, 12)
    # cron days of week: 0-6 where 0 or 7 is Sunday. Normalize 7 to 0.
    dow_raw = parse_field(fields[4], 0, 7)
    days_of_week = {d if d != 7 else 0 for d in dow_raw}
    
    return {
        'minute': minutes,
        'hour': hours,
        'day_of_month': days_of_month,
        'month': months,
        'day_of_week': days_of_week,
        'dom_is_wildcard': fields[2] == '*',
        'dow_is_wildcard': fields[4] == '*'
    }

def days_in_month(year, month):
    if month in (1, 3, 5, 7, 8, 10, 12):
        return 31
    if month in (4, 6, 9, 11):
        return 30
    # February leap year check
    if (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0):
        return 29
    return 28

def next_fire(cron_expr, start_time: datetime):
    parsed = parse_cron(cron_expr)
    # Start checking from the next minute
    dt = start_time.replace(second=0, microsecond=0) + timedelta(minutes=1)
    
    # Safety limit to prevent infinite loops on malformed logical constraints
    max_iterations = 500000
    for _ in range(max_iterations):
        if dt.month not in parsed['month']:
            # Jump to the first day of the next month
            if dt.month == 12:
                dt = datetime(dt.year + 1, 1, 1, 0, 0, tzinfo=timezone.utc)
            else:
                dt = datetime(dt.year, dt.month + 1, 1, 0, 0, tzinfo=timezone.utc)
            continue
            
        dim = days_in_month(dt.year, dt.month)
        if dt.day > dim:
            if dt.month == 12:
                dt = datetime(dt.year + 1, 1, 1, 0, 0, tzinfo=timezone.utc)
            else:
                dt = datetime(dt.year, dt.month + 1, 1, 0, 0, tzinfo=timezone.utc)
            continue

        # DOM/DOW OR-semantics if both are restricted, AND if both are specified
        dom_match = dt.day in parsed['day_of_month']
        # datetime.weekday(): Monday=0, Sunday=6. Cron Sunday=0 or 7.
        cron_dow = (dt.weekday() + 1) % 7
        dow_match = cron_dow in parsed['day_of_week']

        if parsed['dom_is_wildcard'] and parsed['dow_is_wildcard']:
            date_match = True
        elif parsed['dom_is_wildcard']:
            date_match = dow_match
        elif parsed['dow_is_wildcard']:
            date_match = dom_match
        else:
            date_match = dom_match or dow_match

        if not date_match:
            dt = dt + timedelta(days=1)
            dt = dt.replace(hour=0, minute=0)
            continue

        if dt.hour not in parsed['hour']:
            dt = dt + timedelta(hours=1)
            dt = dt.replace(minute=0)
            continue

        if dt.minute not in parsed['minute']:
            dt = dt + timedelta(minutes=1)
            continue

        return dt

    sys.stderr.write("Error: Next fire time exceeded search horizon.\n")
    sys.exit(1)

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: cron_calculator.py '<cron_expr>' '<iso_start_time>'")
        sys.exit(1)
    expr = sys.argv[1]
    start = datetime.fromisoformat(sys.argv[2])
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    result = next_fire(expr, start)
    print(result.isoformat())
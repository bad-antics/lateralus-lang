"""
LATERALUS Standard Library — data
Python implementation of stdlib/data.ltl
Data structures and containers.
"""
from __future__ import annotations

# --- Stack ------------------------------------------------------------

def stack_new() -> dict:
    return {"items": [], "size": 0}


def stack_push(s: dict, value) -> dict:
    s["items"] = s["items"] + [value]
    s["size"] += 1
    return s


def stack_pop(s: dict) -> dict:
    if s["size"] == 0:
        raise RuntimeError("Stack underflow")
    value = s["items"][s["size"] - 1]
    s["items"] = s["items"][:s["size"] - 1]
    s["size"] -= 1
    return {"stack": s, "value": value}


def stack_peek(s: dict):
    if s["size"] == 0:
        raise RuntimeError("Stack is empty")
    return s["items"][s["size"] - 1]


def stack_is_empty(s: dict) -> bool:
    return s["size"] == 0


# --- Queue ------------------------------------------------------------

def queue_new() -> dict:
    return {"items": [], "size": 0}


def queue_enqueue(q: dict, value) -> dict:
    q["items"] = q["items"] + [value]
    q["size"] += 1
    return q


def queue_dequeue(q: dict) -> dict:
    if q["size"] == 0:
        raise RuntimeError("Queue underflow")
    value = q["items"][0]
    q["items"] = q["items"][1:]
    q["size"] -= 1
    return {"queue": q, "value": value}


def queue_peek(q: dict):
    if q["size"] == 0:
        raise RuntimeError("Queue is empty")
    return q["items"][0]


def queue_is_empty(q: dict) -> bool:
    return q["size"] == 0


# --- Set (map-based) -------------------------------------------------

def set_new() -> dict:
    return {"data": {}}


def set_add(s: dict, value) -> dict:
    data = s.get("data", s)
    data[str(value)] = value
    if "data" not in s:
        s["data"] = data
    return s


def set_has(s: dict, value) -> bool:
    data = s.get("data", s)
    return str(value) in data


def set_contains(s: dict, value) -> bool:
    return set_has(s, value)


def set_remove(s: dict, value) -> dict:
    data = s.get("data", s)
    data.pop(str(value), None)
    return s


def set_size(s: dict) -> int:
    data = s.get("data", s)
    return len(data)


def set_to_list(s: dict) -> list:
    data = s.get("data", s)
    return list(data.values())


def set_union(a: dict, b: dict) -> dict:
    data_a = a.get("data", a)
    data_b = b.get("data", b)
    result_data = dict(data_a)
    result_data.update(data_b)
    return {"data": result_data}


def set_intersection(a: dict, b: dict) -> dict:
    data_a = a.get("data", a)
    data_b = b.get("data", b)
    return {"data": {k: v for k, v in data_a.items() if k in data_b}}


def set_difference(a: dict, b: dict) -> dict:
    data_a = a.get("data", a)
    data_b = b.get("data", b)
    return {"data": {k: v for k, v in data_a.items() if k not in data_b}}


# --- Counter ---------------------------------------------------------

def counter_new() -> dict:
    return {"counts": {}}


def counter_add(c: dict, value, n: int = 1) -> dict:
    counts = c.get("counts", c)
    key = str(value)
    counts[key] = counts.get(key, 0) + n
    if "counts" not in c:
        c["counts"] = counts
    return c


def counter_from_list(lst: list) -> dict:
    c = counter_new()
    for item in lst:
        counter_add(c, item, 1)
    return c


def counter_get(c: dict, value) -> int:
    counts = c.get("counts", c)
    return counts.get(str(value), 0)


def counter_most_common(c: dict, k: int = 1) -> list:
    counts = c.get("counts", c)
    sorted_items = sorted(counts.items(), key=lambda item: item[1], reverse=True)
    result = []
    for key, count in sorted_items[:k]:
        # Try to find original value or fallback to key
        # In map representation, we store items as keys or we can store original values if we track them.
        # Wait, counter in stdlib/data.ltl might store counts as map. Let's support both or match stdlib/data.ltl.
        result.append([key, count])
    return result


# --- Result Helpers --------------------------------------------------

def ok(value) -> dict:
    return {"tag": "ok", "value": value}


def err(error) -> dict:
    return {"tag": "err", "error": error}


def is_ok(res: dict) -> bool:
    return res.get("tag") == "ok"


def is_err(res: dict) -> bool:
    return res.get("tag") == "err"


def unwrap(res: dict):
    if res.get("tag") == "ok":
        return res.get("value")
    raise RuntimeError(f"Unwrapped an err result: {res.get('error')}")


def unwrap_or(res: dict, default_value):
    if res.get("tag") == "ok":
        return res.get("value")
    return default_value


def map_result(res: dict, fn) -> dict:
    if res.get("tag") == "ok":
        return ok(fn(res.get("value")))
    return res


# --- Priority Queue (min-heap) ---------------------------------------

def pq_new() -> dict:
    return {"items": [], "size": 0}


def pq_push(pq: dict, value, priority: float) -> dict:
    import heapq
    items = list(pq["items"])
    heapq.heappush(items, (priority, value))
    pq["items"] = items
    pq["size"] += 1
    return pq


def pq_pop(pq: dict) -> dict:
    import heapq
    if pq["size"] == 0:
        raise RuntimeError("Priority queue is empty")
    items = list(pq["items"])
    priority, value = heapq.heappop(items)
    pq["items"] = items
    pq["size"] -= 1
    return {"pq": pq, "value": value, "priority": priority}


def pq_peek(pq: dict):
    if pq["size"] == 0:
        raise RuntimeError("Priority queue is empty")
    return pq["items"][0][1]


def pq_is_empty(pq: dict) -> bool:
    return pq["size"] == 0


__all__ = [
    'stack_new', 'stack_push', 'stack_pop', 'stack_peek', 'stack_is_empty',
    'queue_new', 'queue_enqueue', 'queue_dequeue', 'queue_peek', 'queue_is_empty',
    'set_new', 'set_add', 'set_has', 'set_contains', 'set_remove', 'set_size', 'set_to_list',
    'set_union', 'set_intersection', 'set_difference',
    'counter_new', 'counter_add', 'counter_from_list', 'counter_get', 'counter_most_common',
    'ok', 'err', 'is_ok', 'is_err', 'unwrap', 'unwrap_or', 'map_result',
    'pq_new', 'pq_push', 'pq_pop', 'pq_peek', 'pq_is_empty',
]

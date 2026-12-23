from math import hypot

def mat_norm(m):
    return hypot(*(v for r in m.data for v in r)) if m.data and m.data[0] else 0.0
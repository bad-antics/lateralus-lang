import data
import pytest

def test_pq_ordering():
    q = data.pq_new()
    data.pq_push(q, "first", 1)
    data.pq_push(q, "second", 1)
    assert data.pq_pop(q) == "first"
    assert data.pq_pop(q) == "second"

def test_pq_type_safety():
    q = data.pq_new()
    data.pq_push(q, "string", 1)
    data.pq_push(q, 42, 1)
    assert data.pq_pop(q) == "string"
    assert data.pq_pop(q) == 42
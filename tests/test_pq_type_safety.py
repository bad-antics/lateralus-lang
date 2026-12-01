import pytest
from lateralus_lang import data

def test_pq_tie_breaker_preserves_insertion_order():
    q = data.pq_new()
    data.pq_push(q, "first", 1)
    data.pq_push(q, 42, 1)
    # The first inserted element should be popped first despite equal priority
    assert data.pq_pop(q)["value"] == "first"
    assert data.pq_pop(q)["value"] == 42

def test_pq_peek_returns_correct_value():
    q = data.pq_new()
    data.pq_push(q, "payload", 5)
    assert data.pq_peek(q) == "payload"
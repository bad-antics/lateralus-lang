from lateralus_lang.algorithms import find_max_index, find_min_index


def test_extreme_indices_match_stdlib():
    assert find_min_index([]) == find_max_index([]) == 0
    assert find_min_index([4, 1, 1, 4]) == 1
    assert find_max_index([4, 1, 1, 4]) == 0

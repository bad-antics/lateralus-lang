from lateralus_lang.algorithms import find_max_index, find_min_index
def test_empty_index_helpers_match_stdlib():
    assert find_min_index([]) == 0
    assert find_max_index([]) == 0
def test_index_helpers_keep_first_matching_index():
    values = [3, 1, 1, 4]
    assert find_min_index(values) == 1
    assert find_max_index(values) == 3

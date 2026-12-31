from lateralus_lang.algorithms import sliding_window, unique

def test_unique_accepts_list_windows():
    windows = sliding_window([1, 2, 1, 2], 2)
    result = unique(windows)
    assert result == [[1, 2], [2, 1]]
    assert result[0] is windows[0]

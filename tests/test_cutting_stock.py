from lateralus_lang.cutting_stock import solve_cutting_stock

def test_cutting_stock_basic():
    parts = [600, 600, 396, 396]
    bar_length = 1000
    # Reserving 2 mm per part takes two bars.
    assert solve_cutting_stock(bar_length, parts, 2) == 2
    # Reserving 3 mm per part takes three bars.
    assert solve_cutting_stock(bar_length, parts, 3) == 3

def test_cutting_stock_edge_cases():
    assert solve_cutting_stock(1000, [1000], 0) == 1
    assert solve_cutting_stock(1000, [500, 500], 0) == 1
    assert solve_cutting_stock(1000, [501, 500], 0) == 2

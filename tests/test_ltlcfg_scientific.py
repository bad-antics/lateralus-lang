from lateralus_lang.ltlcfg import dump_config, parse_config


def test_scientific_notation_float_round_trips_in_lists():
    before = parse_config("[plot]\nticks = [0.0001, 0.00001]")

    after = parse_config(dump_config(before))

    assert after.plot.ticks == before.plot.ticks
    assert all(isinstance(value, float) for value in after.plot.ticks)


def test_quoted_and_malformed_exponents_remain_strings():
    parsed = parse_config('[values]\nitems = ["1e-05", 1e+, 1e3, -2E+4]')

    assert parsed.values.items == ["1e-05", "1e+", 1000.0, -20000.0]

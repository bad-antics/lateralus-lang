from lateralus_lang.ltlcfg import dump_config, parse_config


def test_dump_parse_preserves_scientific_notation_in_float_lists():
    before = parse_config("[plot]\nticks = [0.0001, 0.00001]")

    after = parse_config(dump_config(before))

    assert after.plot.ticks == before.plot.ticks
    assert all(isinstance(value, float) for value in after.plot.ticks)

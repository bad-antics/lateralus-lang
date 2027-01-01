from lateralus_lang.ltlcfg import dump_config, parse_config
def test_list_strings_preserve_edge_punctuation_after_round_trip():
    config = {
        "copy": {
            "labels": ["'Sale'", "dogs'", "'90s", '"OK"', ""],
        }
    }
    source = dump_config(config)
    assert parse_config(source).to_dict() == config

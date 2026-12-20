#!/usr/bin/env python3
"""
Minimal reproducer for ltlcfg.py bug:
String fields with values like "on", "off", "yes", "no" are incorrectly
parsed as booleans instead of strings.

Expected: mode = "on" (str)
Actual: mode = True (bool)
"""

from lateralus_lang.ltlcfg import parse_config

def test_string_field_with_boolean_like_values():
    """Test that string-typed fields preserve string values."""
    config_str = '''
[settings]
mode: str = on
status: str = off
answer: str = yes
denial: str = no
'''
    
    config = parse_config(config_str)
    
    # All these should be strings, not booleans
    assert config["settings"]["mode"] == "on", \
        f"Expected 'on' (str), got {config['settings']['mode']!r} ({type(config['settings']['mode']).__name__})"
    assert config["settings"]["status"] == "off", \
        f"Expected 'off' (str), got {config['settings']['status']!r} ({type(config['settings']['status']).__name__})"
    assert config["settings"]["answer"] == "yes", \
        f"Expected 'yes' (str), got {config['settings']['answer']!r} ({type(config['settings']['answer']).__name__})"
    assert config["settings"]["denial"] == "no", \
        f"Expected 'no' (str), got {config['settings']['denial']!r} ({type(config['settings']['denial']).__name__})"
    
    print("✓ All string fields correctly parsed as strings")

if __name__ == "__main__":
    test_string_field_with_boolean_like_values()

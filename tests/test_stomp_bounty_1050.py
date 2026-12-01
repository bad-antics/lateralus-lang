"""Regression tests for stdlib/stomp.ltl bounty #1050."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


def _load_stomp():
    from lateralus_lang.compiler import Compiler, Target

    result = Compiler().compile_file(str(ROOT / "stdlib" / "stomp.ltl"),
                                     target=Target.PYTHON)
    assert result.ok, [e.message for e in result.errors]
    scope = {
        "__builtins__": __builtins__,
        "bytes_of": lambda s: list(s.encode("utf-8")),
        "char_at": lambda s, i: s[i],
        "index_of": lambda s, sub: s.find(sub),
    }
    exec(result.python_src, scope)
    return scope


def test_send_uses_utf8_byte_length():
    stomp = _load_stomp()
    frame = stomp["send"]("/queue/test", "text/plain", "café")
    assert "content-length:5\n" in frame
    assert "content-length:4\n" not in frame


def test_send_keeps_ascii_byte_length():
    stomp = _load_stomp()
    frame = stomp["send"]("/queue/test", "text/plain", "ping")
    assert "content-length:4\n" in frame
    assert frame.endswith("ping\x00")


def test_parse_frame_accepts_crlf_eols():
    stomp = _load_stomp()
    frame = "MESSAGE\r\ndestination:/queue/test\r\n\r\nhello\x00"
    parsed = stomp["parse_frame"](frame)
    assert parsed is not None
    assert parsed["command"] == "MESSAGE"
    assert parsed["headers"] == [["destination", "/queue/test"]]
    assert parsed["body"] == "hello"
    assert parsed["consumed"] == len(frame)


def test_parse_frame_content_length_keeps_nul_in_body():
    stomp = _load_stomp()
    frame = "MESSAGE\ncontent-length:5\n\nab\x00cd\x00"
    parsed = stomp["parse_frame"](frame)
    assert parsed is not None
    assert parsed["body"] == "ab\x00cd"
    assert parsed["consumed"] == len(frame)


def test_parse_frame_content_length_counts_utf8_bytes():
    stomp = _load_stomp()
    frame = "MESSAGE\ncontent-length:5\n\ncafé\x00"
    parsed = stomp["parse_frame"](frame)
    assert parsed is not None
    assert parsed["body"] == "café"
    assert parsed["consumed"] == len(frame)


def test_parse_frame_without_content_length_uses_nul_terminator():
    stomp = _load_stomp()
    frame = "MESSAGE\n\nx\x00y"
    parsed = stomp["parse_frame"](frame)
    assert parsed is not None
    assert parsed["body"] == "x"
    assert parsed["consumed"] == len("MESSAGE\n\nx\x00")


def test_parse_frame_rejects_short_content_length_body():
    stomp = _load_stomp()
    assert stomp["parse_frame"]("MESSAGE\ncontent-length:9\n\nab\x00") is None

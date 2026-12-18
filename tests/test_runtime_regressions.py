"""Deterministic regressions for Windows runtime and FFI fixes."""

from types import SimpleNamespace

import pytest

from lateralus_lang import async_runtime, ffi, notebook


@pytest.fixture
def clock(monkeypatch):
    state = SimpleNamespace(now=0.0, sleeps=0)

    def sleep(seconds):
        state.sleeps += 1
        assert state.sleeps <= 100, "blocking acquire failed to advance its clock"
        state.now += seconds

    # Model a coarse Windows monotonic clock that has not ticked yet.
    monkeypatch.setattr(async_runtime, "time", SimpleNamespace(
        monotonic=lambda: 0.0, perf_counter=lambda: state.now, sleep=sleep,
    ))
    return state


def test_refill_uses_high_resolution_clock_and_enforces_token_boundary(clock):
    limiter = async_runtime.RateLimiter(rate=1000, burst=1)
    assert limiter.try_acquire()
    assert not limiter.try_acquire()
    clock.now = 0.0009999995
    assert not limiter.try_acquire()  # An epsilon must not allow an early token.
    clock.now = 0.001
    assert limiter.try_acquire()
    assert not limiter.try_acquire()
    clock.now = 0.011
    assert limiter.try_acquire()  # Refill is capped at the burst size.
    assert not limiter.try_acquire()


def test_blocking_acquire_uses_same_clock_for_refill_and_timeout(clock):
    limiter = async_runtime.RateLimiter(rate=1000, burst=1)
    assert limiter.try_acquire()
    assert limiter.acquire(timeout=0.01)
    assert clock.now == pytest.approx(0.001)
    assert not limiter.acquire(timeout=0.0005)
    assert clock.now == pytest.approx(0.0015)


def test_cell_ids_are_unique_with_frozen_wall_time_and_survive_roundtrip(monkeypatch):
    monkeypatch.setattr(notebook, "time", SimpleNamespace(time=lambda: 1234.0))
    cells = [notebook.NotebookCell(notebook.CellType.CODE, "let x = 1") for _ in range(20)]
    assert len({cell.cell_id for cell in cells}) == len(cells)
    for cell in cells:
        assert notebook.NotebookCell.from_dict(cell.to_dict()).cell_id == cell.cell_id
    explicit = notebook.NotebookCell(notebook.CellType.CODE, "", cell_id="existing-cell")
    assert notebook.NotebookCell.from_dict(explicit.to_dict()).cell_id == "existing-cell"


@pytest.mark.parametrize("pointer", [0, None])
def test_null_c_string_is_rejected_before_memory_access(monkeypatch, pointer):
    def forbidden(*args):
        pytest.fail("NULL pointer reached a native memory reader")

    monkeypatch.setattr(ffi.ctypes, "c_ubyte", SimpleNamespace(from_address=forbidden))
    monkeypatch.setattr(ffi.ctypes, "string_at", forbidden)
    with pytest.raises(ValueError, match="null pointer"):
        ffi.ffi_read_string(pointer)


@pytest.mark.parametrize(("data", "limit", "expected", "reads"), [
    (b"hello\0", 4096, "hello", 6),
    (b"\0", 4096, "", 1),
    (b"abc", 2, "ab", 2),
    ("Việt\0".encode(), 4096, "Việt", 7),
    (b"abc", 0, "", 0),
])
def test_c_string_reader_stops_at_nul_or_limit(monkeypatch, data, limit, expected, reads):
    accessed = []

    def read(address):
        offset = address - 1000
        assert 0 <= offset < len(data), "read past the supplied allocation"
        accessed.append(offset)
        return SimpleNamespace(value=data[offset])

    def forbidden_bulk_read(*args):
        pytest.fail("A bulk read could read beyond the string terminator")

    monkeypatch.setattr(ffi.ctypes, "c_ubyte", SimpleNamespace(from_address=read))
    monkeypatch.setattr(ffi.ctypes, "string_at", forbidden_bulk_read)
    assert ffi.ffi_read_string(1000, limit) == expected
    assert accessed == list(range(reads))


def test_windows_runtime_fallback_and_cache(monkeypatch):
    loaded = []
    runtime = object()

    def load(name):
        loaded.append(name)
        if name == "ucrtbase.dll":
            raise OSError("not available")
        assert name == "msvcrt.dll"
        return runtime

    monkeypatch.setattr(ffi, "_libc", None)
    monkeypatch.setattr(ffi, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(ffi.ctypes.util, "find_library", lambda name: None)
    monkeypatch.setattr(ffi.ctypes, "CDLL", load)
    assert ffi._get_libc() is runtime
    assert ffi._get_libc() is runtime
    assert loaded == ["ucrtbase.dll", "msvcrt.dll"]

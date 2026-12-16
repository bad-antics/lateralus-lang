from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lateralus_lang.watch import FileWatcher


@pytest.mark.parametrize("single", [True, False])
def test_native_watch_scope(tmp_path, monkeypatch, single):
    observers = pytest.importorskip("watchdog.observers")
    observer = Mock()
    monkeypatch.setattr(observers, "Observer", lambda: observer)
    target = tmp_path / "main.ltl"
    target.touch()
    watcher = FileWatcher(target if single else tmp_path)
    seen = []
    watcher.on_change(lambda event: seen.append(event.path))
    # Exercise the actual handler without starting a background thread.
    watcher._start_watchdog(block=True)
    handler = observer.schedule.call_args.args[0]
    sibling = tmp_path / "other.ltl"
    nested = tmp_path / "sub" / "other.ltl"
    for notify in (handler.on_created, handler.on_modified, handler.on_deleted):
        seen.clear()
        for path in (target, sibling, nested, tmp_path / "notes.txt"):
            notify(SimpleNamespace(is_directory=False, src_path=str(path)))
        notify(SimpleNamespace(is_directory=True, src_path=str(target)))
        assert seen == ([target] if single else [target, sibling, nested])
    assert observer.schedule.call_args.kwargs["recursive"] is (not single)

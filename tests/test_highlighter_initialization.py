"""Force overlapping first renders without depending on import speed."""

import builtins
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace

from patitas import highlighting


def test_first_render_cannot_publish_an_incomplete_import(monkeypatch):
    original = builtins.__import__
    started, release = Event(), Event()
    provider = SimpleNamespace(highlight=lambda code, **kw: "highlighted " + code)

    def delayed(name, *args, **kwargs):
        if name != "rosettes":
            return original(name, *args, **kwargs)
        if not started.is_set():
            started.set()
            assert release.wait(10)
        return provider

    monkeypatch.setattr(highlighting, "_highlighter", None)
    monkeypatch.setattr(highlighting, "_highlighter_kind", None)
    monkeypatch.setattr(highlighting, "_tried_rosettes", False)
    monkeypatch.setattr(builtins, "__import__", delayed)
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(highlighting.highlight, "first", "python")
        assert started.wait(10)
        try:
            assert highlighting.highlight("second", "python") == "highlighted second"
        finally:
            release.set()
        assert first.result() == "highlighted first"

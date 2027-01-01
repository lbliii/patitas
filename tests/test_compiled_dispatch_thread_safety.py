"""Cold-start dispatcher construction must publish a single shared instance."""

import sys
import threading

from patitas.parsing import compiled_dispatch


def test_concurrent_cold_start_builds_one_dispatcher(monkeypatch) -> None:
    """24 threads behind a barrier must share one PatternDispatcher."""
    builds: list[compiled_dispatch.PatternDispatcher] = []
    original = compiled_dispatch.build_dispatcher

    def counting_build() -> compiled_dispatch.PatternDispatcher:
        dispatcher = original()
        builds.append(dispatcher)
        return dispatcher

    monkeypatch.setattr(compiled_dispatch, "build_dispatcher", counting_build)
    monkeypatch.setattr(compiled_dispatch, "_DISPATCHER", None)

    workers = 24
    barrier = threading.Barrier(workers)
    results: list[compiled_dispatch.PatternDispatcher | None] = [None] * workers
    errors: list[BaseException] = []

    def worker(index: int) -> None:
        try:
            barrier.wait()
            results[index] = compiled_dispatch.get_dispatcher()
        except BaseException as exc:  # pragma: no cover - surfaced below
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert not errors
    assert all(result is not None for result in results)
    unique_ids = {id(result) for result in results}
    # The unlocked check-then-set reliably races on free-threaded 3.14t.
    # GIL builds may serialize the race, but the published singleton must
    # still be unique after the lock is in place.
    assert len(builds) == 1, (
        f"expected one dispatcher build, got {len(builds)} (gil_enabled={sys._is_gil_enabled()})"
    )
    assert len(unique_ids) == 1
    assert results[0] is compiled_dispatch.get_dispatcher()

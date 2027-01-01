"""SourceLocation.unknown() must publish one shared placeholder."""

import threading

from patitas import location
from patitas.location import SourceLocation


def test_concurrent_unknown_location_is_one_singleton(monkeypatch) -> None:
    monkeypatch.setattr(location, "_UNKNOWN_LOCATION", None)

    workers = 24
    barrier = threading.Barrier(workers)
    results: list[SourceLocation | None] = [None] * workers

    def worker(index: int) -> None:
        barrier.wait()
        results[index] = SourceLocation.unknown()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    unique_ids = {id(result) for result in results}
    assert len(unique_ids) == 1
    first = results[0]
    assert first is not None
    assert first is SourceLocation.unknown()
    assert first.lineno == 0
    assert first.col_offset == 0

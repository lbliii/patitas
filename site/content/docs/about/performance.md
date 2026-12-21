---
title: "Measure and improve Patitas Markdown performance"
description: "Use the benchmark workload to decide which parsing and rendering costs matter for your documents."
draft: false
weight: 20
lang: en
type: doc
tags:
- performance
- benchmarks
keywords:
- performance
- benchmarks
- speed
- optimization
category: explanation
icon: zap
nav_title: "Performance"
---

# Measure and improve Patitas Markdown performance

Measure parsing and rendering separately. A static site build can reuse
unchanged documents, while an editor often needs to update a single paragraph.

## Why State Machine?

The lexer tracks its position explicitly and avoids regex backtracking.
Other stages have different costs. A long run of unmatched opening brackets
can take quadratic time to scan. Deep nesting can exhaust the stack.
Limit input size and processing time for untrusted documents. See the
[known limitations](https://github.com/lbliii/patitas/blob/main/docs/security.md#known-limitations).

## Benchmarks

From a development checkout, run the benchmarks that match your workload.

```bash
uv run pytest benchmarks/benchmark_vs_mistune.py benchmarks/benchmark_incremental.py -v --benchmark-only
uv run python benchmarks/benchmark_parallel.py
```

For large documents, use `benchmarks/benchmark_scaling.py`. Record the
Python build, input size and enabled extensions alongside the timings.

## Optimization Strategies

**Unchanged documents.** Reuse a `DictParseCache` across calls to `parse()`
to skip parsing identical content with the same configuration.

```python
from patitas import DictParseCache, parse

cache = DictParseCache()
source = "# Release notes"
first = parse(source, cache=cache)
second = parse(source, cache=cache)
assert first is second
```

`DictParseCache` has no internal locking. For parallel work, give each worker
its own cache or use a synchronized [cache implementation](/docs/reference/api/#parse-cache).

**Local edits.** Incremental parsing can reuse unaffected blocks after an
isolated paragraph, heading or simple quote changes. Switching profiles,
editing across blocks or using custom directive handlers can require a full
parse. The [edit simulation](https://github.com/lbliii/patitas/blob/main/examples/incremental/edit_simulation.py)
checks the updated tree against a fresh parse.

## Memory Usage

Tree nodes use frozen dataclasses with slots and tuples of children. A cache
keeps documents alive. Measure peak memory on a representative build with and
without caching to decide how many documents to retain.

## Free-Threading Performance

Run `benchmarks/benchmark_parallel.py` with the GIL disabled on Python 3.14t.
Compare a single worker with several workers on the same documents. Document
size, scheduling overhead and the number of available cores all affect the
result.

## Profiling Your Workload

The following examples use the same Python session.

### profiled_parse()

Wrap any code that calls `parse()` in a `profiled_parse()` context manager:

```python
from patitas import parse
from patitas.profiling import profiled_parse

source = "# Release notes"
with profiled_parse() as metrics:
    doc = parse(source)

summary = metrics.summary()
print(summary)
assert summary["parse_calls"] == 1
```

The accumulator tracks total time, source length, top-level node count, and
number of `parse()` calls. Use it to profile batch operations:

```python
sources = ["# Release notes", "## Install", "## Upgrade"]
with profiled_parse() as metrics:
    for source in sources:
        parse(source)

summary = metrics.summary()
print(f"{summary['parse_calls']} documents in {summary['total_ms']:.1f} ms")
```

### Thread safety

Start a separate `profiled_parse()` context inside each worker to isolate
the measurements for each document.

```python
from concurrent.futures import ThreadPoolExecutor

def parse_with_profiling(source: str) -> dict:
    with profiled_parse() as metrics:
        parse(source)
    return metrics.summary()

with ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(parse_with_profiling, sources))
# Each result has independent metrics
```

### When to use it

- **Site builds** — identify which pages are slow
- **Live preview** — measure parse latency per keystroke
- **CI pipelines** — track parse time regressions across commits
- **Framework integration** — expose timing to build orchestrators

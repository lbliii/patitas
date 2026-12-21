---
title: "Parse Markdown concurrently with Patitas"
description: "Learn how Patitas handles parser state across calls and what to consider on free-threaded Python."
draft: false
weight: 30
lang: en
type: doc
tags:
- thread-safety
- concurrency
keywords:
- threads
- concurrency
- free-threading
- gil
category: explanation
icon: lock
nav_title: "Thread Safety"
---

# Parse Markdown concurrently with Patitas

Parse documents independently, then share the resulting immutable trees
with readers. The examples below run in order on standard Python 3.14
and on a free-threaded build.

## Design Principles

- Each call to `parse()` or `render()` owns its working state.
- Frozen nodes and immutable source strings can be read by multiple workers.
- Configure global hooks such as `set_highlighter()` before starting workers.
  Keep shared handlers stateless and avoid mutating registries during parsing.

## Concurrent Parsing

Give each worker a source string. `map()` preserves input order, so each
tree stays paired with the source that produced it.

```python
from concurrent.futures import ThreadPoolExecutor

from patitas import parse, render

sources = ["# Release notes", "## Install", "## Upgrade"]
with ThreadPoolExecutor(max_workers=3) as pool:
    docs = list(pool.map(parse, sources))
```

## Concurrent Rendering

Pass the corresponding source to each render call. Retrieve the results
in submission order so the pages keep their original order.

```python
with ThreadPoolExecutor(max_workers=3) as pool:
    jobs = [
        pool.submit(render, doc, source=source)
        for doc, source in zip(docs, sources, strict=True)
    ]
    pages = [job.result() for job in jobs]

assert pages[1] == '<h2 id="install">Install</h2>\n'
```

## ContextVar Configuration

`Markdown` manages configuration for you. When working directly with
`Parser`, set the configuration inside the worker. The context manager
restores the previous value on exit, including when parsing raises an
exception.

```python
from patitas import ParseConfig, Parser, Table, parse_config_context

def parse_table(source: str):
    with parse_config_context(ParseConfig(tables_enabled=True)):
        return Parser(source).parse()

blocks = parse_table("| Name | Version |\n| --- | --- |\n| Python | 3.14 |")
assert isinstance(blocks[0], Table)
```

## Best Practices

- Use a separate `DictParseCache` per worker or a cache with internal locking.
- Scope configuration to the operation. Worker threads can handle many tasks.
- Measure [parallel performance](/docs/about/performance/) with documents
  representative of your workload.

## Python 3.14t

A free-threaded build can run Python code in parallel with the GIL disabled.
Verify the interpreter after importing Patitas.

```bash
PYTHON_GIL=0 python -c "import sys, patitas; print(sys._is_gil_enabled())"
```

A result of `False` means the GIL is disabled.

## Code References

| Pattern | File |
|---------|------|
| Immutable AST nodes | [src/patitas/nodes.py](https://github.com/lbliii/patitas/blob/main/src/patitas/nodes.py) |
| ParseConfig (ContextVar) | [src/patitas/config.py](https://github.com/lbliii/patitas/blob/main/src/patitas/config.py) |
| Markdown facade | [src/patitas/__init__.py](https://github.com/lbliii/patitas/blob/main/src/patitas/__init__.py) |

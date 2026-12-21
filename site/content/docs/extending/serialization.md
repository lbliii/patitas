---
title: "Save a Patitas Markdown AST as JSON"
description: "Convert a parsed document to a dictionary or JSON for caching or transfer between processes."
draft: false
weight: 25
lang: en
type: doc
tags:
- extending
- serialization
- caching
keywords:
- serialization
- to_dict
- from_dict
- to_json
- from_json
- cache
- ast
category: how-to
icon: database
nav_title: "Serialization"
---

# Save a Patitas Markdown AST as JSON

Save a parsed document as a dictionary or JSON. Keep the original Markdown
with it for fenced code. After loading a tree, supply the profile and plugins
again. JSON stores syntax nodes only.

## Quick Start

```python
from patitas import parse, to_dict, from_dict, to_json, from_json

doc = parse("# Hello **World**")

# Dict format (in-memory, for caching)
data = to_dict(doc)
restored = from_dict(data)
assert doc == restored

# JSON format (persistence, wire transfer)
json_str = to_json(doc)
restored = from_json(json_str)
assert doc == restored
```

## Dict vs JSON

| Format | Use case |
|--------|----------|
| **to_dict / from_dict** | In-memory caching, inspect/modify before JSON, framework integration |
| **to_json / from_json** | Persistence to disk, wire transfer (SSE, HTTP), human inspection |

Dict is the canonical format — `to_json` serializes the dict, `from_json`
deserializes and passes to `from_dict`. Use dict when you need to store in a
cache backend (Redis, memcached) or pass through Python without a string round-trip.

## Caching Parsed ASTs

Two approaches:

### Parse Cache (content-addressed)

The cache uses `(content_hash, config_hash)` to reuse a parse when you undo
an edit. Keep `DictParseCache` local to one worker or use a synchronized cache.

```python
from patitas import parse, DictParseCache

source = "# Release notes"
cache = DictParseCache()
doc = parse(source, cache=cache)
# Same source hits cache; different config produces different entry
```

See [API Reference](/docs/reference/api/#parse-cache) for `ParseCache` protocol
and `hash_content` / `hash_config` helpers.

### Path-based (to_dict / from_dict)

Cache by path when you need to skip re-parsing when only templates or
downstream config change. Bengal uses this for incremental builds.

```python
from patitas import parse, to_dict, from_dict, render

def get_or_parse(cache: dict, source: str, cache_key: str):
    if cache_key in cache:
        data = cache[cache_key]
        doc = from_dict(data)
        return doc, cache[cache_key + ":html"]

    doc = parse(source)
    cache[cache_key] = to_dict(doc)
    html = render(doc, source=source)
    cache[cache_key + ":html"] = html
    return doc, html
```

Include the source version and parser and renderer settings in `cache_key`.
A path alone can return stale HTML after an edit.

## Wire Transfer

Send AST over HTTP or SSE for live preview, collaborative editing, or
server-side rendering:

```python
import json
from patitas import parse, to_dict, from_dict

# Server: serialize to JSON
doc = parse("# Release notes")
payload = json.dumps(to_dict(doc))

# Client: deserialize
data = json.loads(payload)
doc = from_dict(data)
```

## Format

The dict format includes a `_type` discriminator for each node:

```python
from patitas import parse, to_dict

doc = parse("# Hello")
data = to_dict(doc)
# data == {"_type": "Document", "children": [...], "location": {...}}
```

Nested nodes (Heading, Paragraph, etc.) also have `_type`. Use `from_dict`
to reconstruct — do not rely on the schema for custom parsing.

## Thread Safety

All serialization functions are pure — no shared state. Safe to call from any
thread.

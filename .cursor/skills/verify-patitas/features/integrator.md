# Framework integrator

A framework or tool author who embeds Patitas, caches parses, and parses concurrently.

## Sub-features

- parse, render, Markdown, parse_incremental.
- DictParseCache and ParseCache.
- AST serialization (to_json, from_json).
- Profiles and ParseConfig.
- Thread safety on free-threaded Python.

## How to get to it (user POV)

The integrator installs patitas, parses documents per request or build, and may share parser objects across threads.

## Driving it with persona_checks.py

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py integrator
~~~

Runs an API driver (serialization, cache, 8-thread parsing), then the integrator pytest suites.

## Gotchas

- DictParseCache is not documented as locked for sharing across threads (AGENTS.md); the thread check shares Markdown instances without a cache.

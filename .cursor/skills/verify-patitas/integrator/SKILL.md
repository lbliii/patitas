---
name: verify-patitas-integrator
description: Verify Patitas from the framework integrator persona - the public API, parse cache, incremental parsing, AST serialization, and thread safety with the GIL off.
---

# Verify Patitas - Framework Integrator Persona

A framework integrator embeds Patitas in a site generator or web framework (Furatena, Chirp), parses many documents, caches ASTs, and parses from several threads.

## Deterministic check (pass/fail gate)

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py integrator --run-id <run-id>
~~~

Checks: the interpreter runs free-threaded; parse/render works; AST JSON serialization round-trips; parse_incremental is exposed; DictParseCache stores a parsed document once and returns the same AST; 8 threads x 150 parses on shared Markdown instances give consistent output; integrator suites pass (API, public API, plugin integration, plugin thread safety, parse cache, incremental, config, profile contract).

Evidence: .verify-artifacts/integrator/<run-id>/.

## Advisory critique rubric (report only, not a gate)

- **API stability:** does the change touch names in patitas.__all__ (docs/public-api.md)?
- **Cache correctness:** do cache keys include every config-sensitive option?
- **Free-threading:** is new state per-call, ContextVar-scoped, or immutable (AGENTS.md)?
- **Incremental parsing:** do incremental results match full parses?

See [../features/integrator.md](../features/integrator.md).

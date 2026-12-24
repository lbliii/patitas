# Security reviewer

A reviewer who checks output safety for untrusted Markdown and resistance to pathological inputs.

## Sub-features

- Default raw HTML and URL passthrough.
- sanitize() with web_safe, llm_safe, strict, and composable policies.
- render_llm plain-text output.
- Nesting limits and known super-linear paths.

## How to get to it (user POV)

The reviewer reads docs/security.md, renders hostile Markdown by default and after sanitize(), and times pathological inputs.

## Driving it with persona_checks.py

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py security
~~~

Runs a security driver, then the security pytest suites.

## Gotchas

- Default passthrough of raw HTML is documented behavior, not a bug.
- "[a](" repetitions are slow (about 2.7 s for 4000 repeats locally); budgets are generous to avoid flaky timing failures.

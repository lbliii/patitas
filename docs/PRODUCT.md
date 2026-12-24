# Patitas Product Principles

What "good" means for Patitas, so contributors and coding agents share the same bar. Grounded in README.md, AGENTS.md, docs/public-api.md, docs/security.md, and docs/gfm-compliance.md.

## What Patitas is

Patitas is a pure-Python Markdown parser that "turns Markdown into HTML" and "runs on Python 3.14+ including free-threaded builds" (README.md). Its north star (AGENTS.md) is to prove that a pure-Python Markdown parser can be CommonMark-compliant, ReDoS-safe, typed, immutable, extension-friendly, and ready for Python 3.14 free-threading without coupling itself to Bengal, Purr, Kida, or any other orchestrator. It builds a typed, frozen AST that renderers, linters, differs, serializers, and exporters consume. The syntax extra (patitas[syntax]) adds code highlighting through rosettes. Furatena depends on patitas[syntax]>=0.7.3 and Chirp on patitas[syntax]>=0.7.0 (as of 2026-12-24). The package classifier says Beta.

## Core priorities (in order)

1. **Correctness first, then performance.** Preserve CommonMark 0.31.2 compliance (AGENTS.md). Output must be right before it is fast; benchmark thresholds guard speed afterwards.
2. **Safe handling of untrusted input and output when asked.** The lexer is backtracking-free, but docs/security.md lists known super-linear or recursive paths. The default renderer passes raw HTML and javascript:/data: URLs through, as CommonMark requires; sanitize() and render_llm() are the explicit safe paths.
3. **Thread safety.** AST nodes stay frozen and shareable; parser and renderer state stays per-call or ContextVar-scoped (AGENTS.md).
4. **Stable public API.** Names in patitas.__all__ are downstream contracts (docs/public-api.md).
5. **Honest claims.** README, site, and release notes match actual behavior, and performance claims need benchmark evidence (AGENTS.md).

## Merge bar

- **BLOCKER:** any deterministic check in .cursor/skills/verify-patitas/SKILL.md fails; CommonMark or GFM compliance regressions; sanitizer regressions; thread-safety failures; public API or downstream (Furatena, Chirp) failures caused by the change.
- **FOLLOW-UP:** advisory critique findings and issues already present on origin/main.

## Open product questions

- TODO(lawrence): Confirm whether the default renderer should keep passing raw HTML and javascript: URLs through, or whether a safe-by-default mode should be offered.
- TODO(lawrence): Confirm acceptable time budgets for pathological inputs (for example "[a](" repeated thousands of times) before they gate merges.
- TODO(lawrence): Confirm whether GFM tables should be enabled by default or stay behind the table plugin.

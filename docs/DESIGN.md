# Patitas Design Principles

Patitas is a library, so "design" means the Markdown it accepts, the HTML it produces, the diagnostics it gives, and the Python API integrators use. Grounded in AGENTS.md, docs/public-api.md, docs/security.md, and docs/linting.md.

## Parsing and AST

- The lexer is a hand-written finite state machine with guaranteed forward progress (AGENTS.md). Do not add regex backtracking to lexer hot paths.
- AST nodes are frozen, slotted, and typed, and safe to share across threads.
- Directives (for example :::{note}), roles, and plugins (table, strikethrough, task lists, math, footnotes, autolinks) are extension contracts; handlers are stateless and registry/config driven.

## Output

- Default HTML follows CommonMark, including raw HTML passthrough. Heading ids are generated (for example <h1 id="title">).
- highlight=True wraps highlighted fences in <div class="rosettes" data-language="...">; without highlighting, fences render as <pre><code class="language-...">.
- sanitize(doc, policy=web_safe) strips raw HTML and disallowed URL schemes while keeping safe https links (observed on a98df37).

## Diagnostics

- lint() reports content issues such as skipped heading levels with line:column and a rule name (observed: "3:1: [heading-increment] Heading level skipped").
- Nesting beyond max_nesting_depth (default 100) raises ParseError with guidance to raise the limit.

## API design

- parse() and render() are the core; Markdown() combines them. parse() accepts an optional content-addressed cache.
- Submodules are internal and may change; top-level exports are the supported API (docs/public-api.md).

## Verification requirement

Run the persona checks in .cursor/skills/verify-patitas/SKILL.md for changes to parsing, rendering, plugins, directives, sanitization, caching, concurrency, or the public API.

## Open design questions

- TODO(lawrence): Confirm the intended HTML structure and class names for directives and admonitions that downstream themes rely on.
- TODO(lawrence): Confirm whether lint diagnostics should be stable enough for downstream tooling to depend on rule names.

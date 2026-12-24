---
name: verify-patitas-author
description: Verify Patitas from the document author persona - Markdown to HTML rendering, plugins (tables, strikethrough, task lists), directives, profiles, syntax highlighting through rosettes, frontmatter, and lint diagnostics.
---

# Verify Patitas - Document Author Persona

A document author writes Markdown and expects predictable HTML, working extensions, highlighted code blocks, and useful lint messages.

## Deterministic check (pass/fail gate)

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py author --run-id <run-id>
~~~

Checks: patitas imports from this checkout with the GIL off; headings, emphasis, lists, quotes, and links render; Markdown() matches parse + render; the table, strikethrough, and task list plugins render; the :::{note} admonition renders; the commonmark profile renders; rosettes is installed and highlight=True highlights a python fence while highlight=False keeps a plain language-tagged block; frontmatter parses; lint reports a skipped heading level; reading Markdown from a file renders the same HTML; the fixture directory is cleaned up; author-facing suites pass (CommonMark, GFM, renderer, directives, highlighting, lint, frontmatter).

Evidence: .verify-artifacts/author/<run-id>/.

## Advisory critique rubric (report only, not a gate)

- **Predictability:** does CommonMark input render as CommonMark specifies, and are extension behaviors documented?
- **Extension discovery:** can an author tell which plugins or directives are needed (for example tables)?
- **Highlighting:** are highlighted blocks accessible and styled consistently with docs themes?
- **Lint messages:** do diagnostics name the rule, location, and fix?

See [../features/author.md](../features/author.md).

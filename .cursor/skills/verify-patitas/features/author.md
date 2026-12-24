# Document author

A writer or developer who writes Markdown and expects correct HTML, working extensions, and highlighted code.

## Sub-features

- CommonMark blocks and inlines.
- Plugins: table, strikethrough, task lists, math, footnotes, autolinks.
- Directives such as :::{note}, roles.
- Syntax highlighting through the rosettes extra.
- Frontmatter and lint diagnostics.

## How to get to it (user POV)

The author calls Markdown()(source) or render(parse(source)), enables plugins or highlight=True, and reads the HTML.

## Driving it with persona_checks.py

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py author
~~~

Runs an API driver over Markdown fixtures, then the author-facing pytest suites.

## Gotchas

- Tables need plugins=["table"].
- Admonitions use :::{note}.
- Highlighting needs rosettes installed.

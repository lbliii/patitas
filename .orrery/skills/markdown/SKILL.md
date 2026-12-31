---
name: patitas-markdown
description: Parse, render, inspect, lint, and sanitize Markdown with the Patitas Python library. Use when converting Markdown to HTML, walking a typed AST, extracting headings or text, linting a document, or preparing untrusted Markdown for the web or an LLM.
---

# Patitas Markdown

Patitas is a pure-Python Markdown parser for Python 3.14+. Import public names
from `patitas`. Keep the original source string: fenced code is stored as
offsets, and `render()` needs `source=` to recover it.

## Install

```sh
python -m pip install patitas
```

Optional syntax highlighting:

```sh
python -m pip install 'patitas[syntax]'
```

Then set `Markdown(highlight=True)`. Highlighting stays off unless that flag
is set. If Rosettes is missing, code blocks still render as plain escaped HTML.

## Core API

```python
from patitas import Markdown, parse, render

md = Markdown()
html = md("# Hello **World**")

doc = parse("# Hello **World**")
html = render(doc, source="# Hello **World**")
```

`Markdown.__call__(source)` parses and renders in one step. `Markdown.parse`
and `parse()` return a frozen `Document`. Walk `doc.children` and use
`isinstance` on node types such as `Heading`, `Link`, and `FencedCode`.

Profiles:

- omit `profile` (default): heading IDs, built-in directives and roles
- `profile="commonmark"`: CommonMark 0.31.2, no automatic heading IDs
- `profile="patitas"`: documentation extensions, including compact cards, steps, and tabs

`profile="gfm"` raises `ValueError`. Pass the same `profile` to `parse` and
`render`.

Plugins (string names): `table`, `strikethrough`, `task_lists`, `footnotes`,
`math`, `autolinks`, or `"all"`. Tables and strikethrough stay literal unless
enabled. `profile="patitas"` rejects unknown plugin names. The default profile
can ignore a misspelling such as `tables`. `profile="commonmark"` rejects a
nonempty plugin list.

## Examples

Render HTML:

```python
from patitas import Markdown

md = Markdown()
print(md("# Release notes\n\n## Install"), end="")
```

Extract an outline, then render the same document:

```python
from patitas import Heading, extract_text, parse, render

source = "# Release notes\n\n## Install"
doc = parse(source)
for block in doc.children:
    if isinstance(block, Heading):
        print(block.level, extract_text(block))
print(render(doc, source=source), end="")
```

A `#` line inside a fenced code block stays in the code node.

Sanitize user Markdown before web HTML:

```python
from patitas import parse, render, sanitize
from patitas.sanitize import web_safe

source = "<script>alert(1)</script>\n\n**Welcome**"
clean = sanitize(parse(source), policy=web_safe)
print(render(clean, source=source), end="")
```

Default rendering preserves raw HTML and URLs.

## Pitfalls

- Pass `source=` to `render()`, `render_llm()`, `extract_text()`, and
  `FencedCode.get_code()`. Without it, fenced code HTML is empty.
- Enable `plugins=["table"]` for GFM pipe tables. Otherwise they render as a
  paragraph.
- Enable `plugins=["strikethrough"]` for `~~text~~`.
- Write directives as `:::{note}` … `:::`, not `:::note`.
- `parse_frontmatter(content)` returns `(metadata, body)`. `parse_notebook`
  returns `(markdown_content, metadata)`, not a `Document`.
- `parse_notebook` is exported from `patitas`. Frontmatter helpers are too:
  `parse_frontmatter`, `extract_body`.
- For a pre-parsed `Document`, call `lint(doc, text=source)` so line rules
  such as trailing whitespace still run.
- `DictParseCache` is not thread-safe.
- Task markers `- [ ]` and `- [x]` parse in the default and `patitas`
  profiles even when `plugins=["task_lists"]` is omitted. Rendering a tree
  that contains those items with `profile="commonmark"` raises `ValueError`.
- `python -m patitas.export guide.md --strict` converts directives toward
  CommonMark. There is no `patitas` console script.

## Docs

- [Home](https://lbliii.github.io/patitas/)
- [Quickstart](https://lbliii.github.io/patitas/docs/get-started/quickstart/)
- [API reference](https://lbliii.github.io/patitas/docs/reference/api/)
- [Plugins](https://lbliii.github.io/patitas/docs/extending/plugins/)
- [PyPI](https://pypi.org/project/patitas/)

See [reference.md](reference.md) for signatures.

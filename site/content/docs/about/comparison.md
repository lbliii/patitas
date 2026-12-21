---
title: "Compare Patitas with other Python Markdown parsers"
description: "Compare parsing and rendering workflows in Patitas, markdown-it-py, Python-Markdown and mistune."
draft: false
weight: 40
lang: en
type: doc
tags:
- about
- comparison
keywords:
- comparison
- markdown-it-py
- python-markdown
- mistune
- python markdown parser
- free-threading
- typed ast
category: explanation
icon: table
nav_title: "Parser Comparison"
---

# Compare Patitas with other Python Markdown parsers

Try one real page with [markdown-it-py][mdit], [Python-Markdown][pymd],
[mistune][mistune] or Patitas. Compare the generated heading IDs, HTML
handling and extensions you rely on. If you also build a menu or check links,
compare how each library represents the document.

Start with two lines that look like headings. One belongs to a shell script.

```python
from patitas import Heading, extract_text, parse

source = "# Install\n\n~~~sh\n# a comment\n~~~"
headings = [extract_text(node) for node in parse(source).children if isinstance(node, Heading)]
assert headings == ["Install"]
```

Use the same input with your current parser. If you build a table of
contents, compare the entries it produces. The [heading menu walkthrough](/docs/get-started/quickstart/)
shows how to turn the result into links.

## At a Glance

| Dimension | Patitas | markdown-it-py | Python-Markdown | mistune |
|---|---|---|---|---|
| Implementation | Pure Python, hand-written FSM lexer | Pure Python (port of markdown-it) | Pure Python | Pure Python |
| Python version | 3.14+ only | 3.8+ | 3.8+ | 3.8+ |
| Free-threading (3.14t) | Designed for it: frozen AST, `ContextVar` config | Not designed for it | Not designed for it | Not designed for it |
| CommonMark | Yes — targets 0.31.2 | Yes — CommonMark compliant | No (its own dialect) | Partial / dialect |
| GFM-style features | Opt-in plugins (~97% of GFM 0.29 spec measured) | Via `mdit_py_plugins` | Via extensions | Via plugins |
| AST model | Typed, immutable dataclass tree | Flat `Token` stream | ElementTree | Nested dicts |
| Extensibility | Directives, roles, plugins, custom renderers | Rules + plugins (mutating instance) | Extensions / treeprocessors | Plugins + renderers |
| MyST directives | Native (`:::{name}`) | Via MyST/`mdit_py_plugins` | Limited | RST-style only |
| Output sanitization | AST-level `sanitize()` with policies | `html: False` default | `safe_mode` removed; use bleach | `escape=True` default |
| Incremental re-parse | `parse_incremental()` | No | No | No |

See [GFM compliance tracking](https://github.com/lbliii/patitas/blob/main/docs/gfm-compliance.md?plain=0)
for the fixture version, plugin selection and remaining differences.

## Python Version and Free-Threading

- **Patitas is Python 3.14+ only.** Supporting older versions would compromise
  the free-threading and modern-syntax design, so it is
  [explicitly not planned](#a-note-on-honesty).
- AST nodes are frozen, slotted dataclasses, and parser/renderer configuration
  is held in a `ContextVar` rather than on shared mutable instance state. A
  single `Markdown` instance is safe to reuse across free-threaded (3.14t)
  workers, and `Markdown.parse_many(...)` exists for batch workloads.
- markdown-it-py, Python-Markdown, and mistune all predate free-threading and
  configure a mutable parser instance, so they are not designed to be shared
  across no-GIL threads.

See [Thread Safety](/docs/about/thread-safety/) for the full design.

## Standards Compliance

- **Patitas** targets **CommonMark 0.31.2** and additionally measures **GFM 0.29**
  compliance with the GFM plugins enabled. Both pass rates are tracked as
  ratchets in the test suite so they cannot silently regress.
- **markdown-it-py** is CommonMark compliant by design (it is a port of the
  reference JavaScript `markdown-it`).
- **Python-Markdown** implements its own historical dialect, not CommonMark.
- **mistune** is fast and popular but follows its own dialect rather than the
  full CommonMark spec.

## Typed AST vs Tokens vs Trees

Each parser exposes its parse result differently:

- **Patitas** — a typed, immutable tree of dataclasses (`Document`, `Heading`,
  `Paragraph`, ...). You get `isinstance` narrowing, IDE autocomplete, and
  compile-time type checking, plus `to_dict()` / `to_json()` serialization and
  `BaseVisitor` / `transform` for traversal.
- **markdown-it-py** — a flat list of `Token` objects walked with
  `nesting`/`type` bookkeeping.
- **Python-Markdown** — an `xml.etree.ElementTree`, manipulated with
  treeprocessors.
- **mistune** — nested `dict[str, Any]` structures.

If your pipeline does AST analysis or transformation (linting, link rewriting,
excerpts, LLM preprocessing), the typed tree is the main reason to pick Patitas.

## Extensibility

| | Patitas | markdown-it-py | Python-Markdown | mistune |
|---|---|---|---|---|
| Block extensions | Directives (`:::{name}`) + plugins | Block rules + plugins | Block processors | Plugins |
| Inline extensions | Roles + plugins | Inline rules + plugins | Inline patterns | Plugins |
| Custom output | Subclass `HtmlRenderer` / custom registry | Renderer rules / subclass | Subclass `Treeprocessor` / serializer | Subclass renderer |
| Statefulness | Stateless registries, immutable config | Mutating one instance | Registered on a `Markdown` instance | Plugin functions |

Patitas extension handlers are required to be stateless and registry-driven,
which is what keeps a configured `Markdown` instance safe to share across
threads.

## Security

Patitas preserves raw HTML and URLs by default. When comparing renderers,
check how each handles raw HTML and URL schemes in your configuration.
For user submissions, apply a policy to the tree before rendering.

```python
from patitas import parse, render, sanitize
from patitas.sanitize import web_safe

source = "<script>alert(1)</script>\n\n**Welcome**"
clean = sanitize(parse(source), policy=web_safe)
assert render(clean, source=source) == "<p><strong>Welcome</strong></p>\n"
```

The lexer avoids regex backtracking. Limit input size and processing time
to cover the [known limitations](https://github.com/lbliii/patitas/blob/main/docs/security.md#known-limitations)
of other stages.

## Migration Effort

| From | Effort | Guide |
|---|---|---|
| markdown-it-py | Low for rendering; medium if you walk tokens (move to the typed AST) | [Migrate from markdown-it-py](https://github.com/lbliii/patitas/blob/main/docs/migrate-from-markdown-it.md?plain=0) |
| mistune | Low — `md(source)` is nearly identical | [Migrate from mistune](https://github.com/lbliii/patitas/blob/main/docs/migrate-from-mistune.md?plain=0) |
| Python-Markdown | Higher — different dialect and API; no compatibility layer is planned | — |

## Move an outline from markdown-it-py

A handbook has two headings and a shell comment that looks like a third.
Before changing the parser behind your menu, run this with `markdown-it-py`
and `patitas` installed.

```python
from markdown_it import MarkdownIt
from patitas import Heading, extract_text, parse

source = "# Handbook\n\n## Install\n\n```sh\n# Run once\n```\n"
tokens = MarkdownIt().parse(source)
before = [
    (int(token.tag[1:]), tokens[i + 1].content)
    for i, token in enumerate(tokens) if token.type == "heading_open"
]
after = [
    (node.level, extract_text(node))
    for node in parse(source).children if isinstance(node, Heading)
]
assert before == after == [(1, "Handbook"), (2, "Install")]
```

With [markdown-it-py’s token stream](https://markdown-it-py.readthedocs.io/en/latest/using.html),
the label follows the opening token. Patitas keeps the level and children
on one node. Both leave the comment out. This check assumes plain labels
at the document root. Try `## *Install*` next. The inline token keeps
the asterisks and `extract_text` gives you the visible label. Decide which
your menu needs before [copying the section between headings](https://lbliii.github.io/patitas/use-cases/outline/#extract-a-markdown-section-between-headings).
If the menu is right but the published example is wrong,
[follow the page through the docs build](https://lbliii.github.io/lbliii/python-docs-troubleshooting/).

## When to Choose Which

- **Choose Patitas** if you are on Python 3.14+, want a typed/immutable AST,
  care about free-threading or incremental re-parsing, or want MyST directives
  without extra packages.
- **Choose markdown-it-py** if you need CommonMark on older Python versions or
  already live in the MyST/Sphinx ecosystem.
- **Choose Python-Markdown** if you depend on its long-standing extension
  ecosystem and its specific dialect.
- **Choose mistune** if raw single-thread throughput on a known-trusted dialect
  is your top priority.

## A Note on Honesty

Patitas's [ROADMAP](https://github.com/lbliii/patitas/blob/main/ROADMAP.md?plain=0)
explicitly lists what it will **not** do:

- **Beating mistune on raw single-thread speed** — the FSM architecture has a
  floor; on the full CommonMark spec the gap is small and imperceptible for
  typical documents. Effort goes to safety, threading, typed AST, and
  incremental parsing instead.
- **A Python-Markdown compatibility layer** — different spec, API, and audience.
- **Python < 3.14 support** — free-threading and modern syntax are core to the
  design.

For current numbers, run the bundled benchmarks yourself rather than trusting a
static table:

```bash
uv pip install mistune markdown-it-py
python benchmarks/benchmark_vs_mistune.py
```

[mdit]: https://github.com/executablebooks/markdown-it-py
[pymd]: https://python-markdown.github.io/
[mistune]: https://github.com/lepture/mistune

# [![Patitas — Markdown, unfolded.](https://raw.githubusercontent.com/lbliii/patitas/main/docs/assets/patitas.jpg)](https://lbliii.github.io/patitas/)

**Parse Markdown once. Build a menu, check links and render the page.**

Patitas is a pure-Python Markdown parser for Python 3.14+. It gives you a
typed, immutable tree of headings, paragraphs, links and code blocks.
It runs on standard and free-threaded Python.

[Furatena’s documentation renderer](https://github.com/lbliii/furatena/blob/main/src/furatena/catalog/render.py)
uses that tree to collect headings and links for its catalog and render HTML.
Install `patitas[syntax]` to add [Rosettes](https://github.com/lbliii/rosettes)
highlighting for fenced code blocks.

[Quickstart](https://lbliii.github.io/patitas/docs/get-started/quickstart/) ·
[API reference](https://lbliii.github.io/patitas/docs/reference/api/) ·
[Examples](https://github.com/lbliii/patitas/tree/main/examples) ·
[PyPI](https://pypi.org/project/patitas/)

```sh
python -m pip install patitas
```

## One document, two views

Build a menu for a release page. Read the level and text of each heading,
then render the page from the same tree.

```python
from patitas import Heading, extract_text, parse, render

source = "# Release notes\n\n## Install"
doc = parse(source)

for block in doc.children:
    if isinstance(block, Heading):
        print(block.level, extract_text(block))

print(render(doc, source=source), end="")
```

```text
1 Release notes
2 Install
<h1 id="release-notes">Release notes</h1>
<h2 id="install">Install</h2>
```

A line beginning with `#` inside a code fence stays in the code block. Try it
in the [quickstart](https://lbliii.github.io/patitas/docs/get-started/quickstart/).

## When to choose Patitas

Choose Patitas when the same document feeds several tools. A link checker,
menu builder and HTML renderer can all read the same immutable tree.

| Coming from | What changes in Patitas |
| --- | --- |
| [markdown-it-py](https://github.com/lbliii/patitas/blob/main/docs/migrate-from-markdown-it.md) | `parse()` returns a nested `Document`. Visit a heading and its children directly without pairing opening and closing tokens. |
| [Mistune](https://github.com/lbliii/patitas/blob/main/docs/migrate-from-mistune.md) | Keep the familiar `md(source)` call for HTML. For analysis, check node types with `isinstance(block, Heading)` as in the example above. |

Try one real guide first. Compare heading IDs, raw HTML handling and any
plugins your documents rely on.

## Choose a Markdown profile

For HTML in one call, use `Markdown()`. By default, Patitas adds heading IDs
and recognizes directives and roles.

```python
from patitas import Markdown

md = Markdown()
plain = Markdown(profile="commonmark")
guide = Markdown(profile="patitas", plugins=["strikethrough"])

assert md("# Setup") == '<h1 id="setup">Setup</h1>\n'
assert plain("# Setup") == "<h1>Setup</h1>\n"
assert guide("~~old~~") == "<p><del>old</del></p>\n"
```

Use `commonmark` for [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/).
Use `patitas` to write [compact cards, steps and tabs](https://lbliii.github.io/patitas/docs/directives/compact/).

## Rendering user submissions

**Rendering preserves raw HTML and URLs by default.** For web output, apply
`web_safe` to remove raw HTML and filter URL schemes before rendering.

```python
from patitas import parse, render, sanitize
from patitas.sanitize import web_safe

source = "<script>alert(1)</script>\n\n**Welcome**"
clean = sanitize(parse(source), policy=web_safe)
assert render(clean, source=source) == "<p><strong>Welcome</strong></p>\n"
```

Limit input size and processing time as well. The [security guide](https://github.com/lbliii/patitas/blob/main/docs/security.md#known-limitations)
covers deeply nested input and long runs of unmatched brackets.

## Export a guide

The experimental exporter translates Patitas directives into ordinary Markdown.
Use `--strict` to stop before writing a lossy conversion.

```sh
python -m patitas.export guide.md -o portable.md --strict
```

Experimental [Portable Markdown](https://lbliii.github.io/patitas/docs/directives/export/#portable-markdown)
output is available in Patitas 0.6.0 and later. Add `--font PATH` to embed
a TrueType font for the reference viewer.

```sh
python -m patitas.export guide.md --format pmd -o guide.pmd
```

## Where to go next

- [Walk and transform the tree](https://lbliii.github.io/patitas/docs/extending/ast-processing/) to collect links or change headings.
- [Refresh an HTML preview](https://github.com/lbliii/patitas/blob/main/examples/incremental/preview.py) after editing a paragraph or fenced code with `Markdown.preview()` and `Preview.edit()`.
- [Update a document after an edit](https://github.com/lbliii/patitas/blob/main/examples/incremental/edit_simulation.py) and compare the result with a full parse.
- [Prepare Markdown for an LLM](https://lbliii.github.io/patitas/docs/extending/llm-safety/) with a separate output policy.

[Contributing](https://github.com/lbliii/patitas/blob/main/CONTRIBUTING.md) ·
[Changelog](https://github.com/lbliii/patitas/blob/main/CHANGELOG.md) ·
[MIT license](https://github.com/lbliii/patitas/blob/main/LICENSE)

## Verify Markdown changes with a coding agent

[Patitas Verify](plugins/patitas-verify/) adds opt-in content and CommonMark
fixture checks to Claude Code and Codex. It uses the Patitas you installed
and doesn't edit your files.

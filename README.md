# [![Patitas — Markdown, unfolded.](https://raw.githubusercontent.com/lbliii/patitas/main/docs/assets/patitas.jpg)](https://lbliii.github.io/patitas/)

Patitas turns Markdown into HTML in pure Python. It runs on Python 3.14+
including free-threaded builds.

[Quickstart](https://lbliii.github.io/patitas/docs/get-started/quickstart/) ·
[API reference](https://lbliii.github.io/patitas/docs/reference/api/) ·
[Examples](https://github.com/lbliii/patitas/tree/main/examples) ·
[PyPI](https://pypi.org/project/patitas/)

```sh
python -m pip install patitas
```

```python
from patitas import Markdown

md = Markdown()
source = "# Release notes\n\nInstall"
print(md(source), end="")
```

```html
<h1 id="release-notes">Release notes</h1>
<p>Install</p>
```

Add `##` and a space before `Install` and run it again.

```python
source = "# Release notes\n\n## Install"
print(md(source), end="")
```

```html
<h1 id="release-notes">Release notes</h1>
<h2 id="install">Install</h2>
```

The paragraph becomes a heading. Readers can now link straight to `#install`.

The default renderer preserves raw HTML and URLs. For comments or other
user submissions, [sanitize the document](#rendering-user-submissions) before rendering.

[Extract an outline from a Markdown file](https://lbliii.github.io/patitas/use-cases/outline/)

## One document, two views

Which lines belong in a menu? `parse()` returns a typed, immutable tree.
Pick out the headings, then render the same document.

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

A single parse can serve a menu builder, a link checker and an HTML renderer.
[Furatena’s documentation renderer](https://github.com/lbliii/furatena/blob/main/src/furatena/catalog/render.py)
uses the tree to collect headings and links for its catalog and render HTML.

| Coming from | What changes in Patitas |
| --- | --- |
| [markdown-it-py](https://github.com/lbliii/patitas/blob/main/docs/migrate-from-markdown-it.md) | `parse()` returns a nested `Document`. Visit a heading and its children directly without pairing opening and closing tokens. |
| [Mistune](https://github.com/lbliii/patitas/blob/main/docs/migrate-from-mistune.md) | Keep the familiar `md(source)` call for HTML. For analysis, check node types with `isinstance(block, Heading)` as in the example above. |

Try one real guide first. Compare heading IDs, raw HTML handling and any
plugins your documents rely on.

[Compare an outline with markdown-it-py](https://lbliii.github.io/patitas/docs/about/comparison/#move-an-outline-from-markdown-it-py), then
[extract a section without stopping at a hash inside code](https://lbliii.github.io/patitas/use-cases/outline/#extract-a-markdown-section-between-headings).
[Trace formatting problems in published docs](https://lbliii.github.io/lbliii/python-docs-troubleshooting/).

[Explore the Markdown syntax tree](https://lbliii.github.io/lbliii/markdown-ast-explorer/) · [Download the Python example](https://lbliii.github.io/lbliii/assets/labs/patitas.zip) · [Python 3.14 free-threading benchmark](https://lbliii.github.io/lbliii/python-free-threading/)

## Choose a Markdown profile

By default, Patitas adds heading IDs and recognizes directives and roles.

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

- Install `patitas[syntax]` and set `Markdown(highlight=True)` for [syntax highlighting](https://lbliii.github.io/patitas/docs/syntax/code/#syntax-highlighting).
- [Walk and transform the tree](https://lbliii.github.io/patitas/docs/extending/ast-processing/) to collect links or change headings.
- **0.7.0** · [Refresh an HTML preview](https://github.com/lbliii/patitas/blob/main/examples/incremental/preview.py) after editing a paragraph or fenced code with `Markdown.preview()` and `Preview.edit()`.
- [Update a document after an edit](https://github.com/lbliii/patitas/blob/main/examples/incremental/edit_simulation.py) and compare the result with a full parse.
- [Prepare Markdown for an LLM](https://lbliii.github.io/patitas/docs/extending/llm-safety/) with a separate output policy.

[Contributing](https://github.com/lbliii/patitas/blob/main/CONTRIBUTING.md) ·
[Changelog](https://github.com/lbliii/patitas/blob/main/CHANGELOG.md) ·
[MIT license](https://github.com/lbliii/patitas/blob/main/LICENSE)

## Verify Markdown changes with a coding agent

[Patitas Verify](https://github.com/lbliii/patitas/tree/main/plugins/patitas-verify/) adds opt-in content and CommonMark
fixture checks to Claude Code and Codex. It uses the Patitas you installed
and doesn't edit your files.

## Preview the documentation theme

Run `./studio.sh` with uv to build a temporary Pages site and open Plume
Studio. Pass a staged Pages directory to reuse an export. Click an element
to trace its styles, then use **Compare live** to try edits across the home
page and reader at phone or desktop widths. Review can patch local
presentation CSS. Generated theme files stay preview-only.
Stop with Ctrl-C.

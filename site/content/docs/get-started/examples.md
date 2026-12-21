---
title: "Runnable Python examples for Patitas Markdown"
description: "Find a starting point for rendering, heading menus, directives, notebook content or document edits."
draft: false
weight: 30
lang: en
type: doc
tags:
- examples
- quickstart
keywords:
- examples
- tutorial
- runnable
category: onboarding
icon: play
nav_title: "Examples"
---

# Runnable Python examples for Patitas Markdown

[Try the first example without a checkout](/docs/get-started/#parse-markdown).

Use Python 3.14 or later. From the root of a [Patitas checkout](https://github.com/lbliii/patitas),
run the first example with uv.

```bash
uv run python examples/basic/hello_markdown.py
```

Look for `<p>Install</p>` in the first result and `<h2 id="install">Install</h2>`
in the second. Run `uv run python examples/basic/markdown_class.py` to
see which lines make it into the menu.

## Example Index

| Example | What to try |
| --- | --- |
| [basic/hello_markdown.py](https://github.com/lbliii/patitas/blob/main/examples/basic/hello_markdown.py) | Turn a paragraph into a heading and compare the HTML |
| [basic/markdown_class.py](https://github.com/lbliii/patitas/blob/main/examples/basic/markdown_class.py) | Build a menu that skips comments in code |
| [basic/profiles.py](https://github.com/lbliii/patitas/blob/main/examples/basic/profiles.py) | Compare profiles and edit a page |
| [notebooks/parse_notebook.py](https://github.com/lbliii/patitas/blob/main/examples/notebooks/parse_notebook.py) | Read a notebook without running Jupyter |
| [ast/typed_ast_walk.py](https://github.com/lbliii/patitas/blob/main/examples/ast/typed_ast_walk.py) | Collect headings for a table of contents |
| [ast/transform_headings.py](https://github.com/lbliii/patitas/blob/main/examples/ast/transform_headings.py) | Change heading levels in a copy of the tree |
| [linting/lint_markdown.py](https://github.com/lbliii/patitas/blob/main/examples/linting/lint_markdown.py) | Find Markdown issues and add a custom rule |
| [plugins/math_and_tables.py](https://github.com/lbliii/patitas/blob/main/examples/plugins/math_and_tables.py) | Enable tables, math and footnotes |
| [directives/builtin_directives.py](https://github.com/lbliii/patitas/blob/main/examples/directives/builtin_directives.py) | Render callouts, dropdowns and tabs |
| [directives/custom_directive.py](https://github.com/lbliii/patitas/blob/main/examples/directives/custom_directive.py) | Register a custom callout |
| [directives/compact.md](https://github.com/lbliii/patitas/blob/main/examples/directives/compact.md) | Write cards, steps and tabs with `profile="patitas"` |
| [directives/portable.md](https://github.com/lbliii/patitas/blob/main/examples/directives/portable.md) | Try the experimental CommonMark exporter |
| [incremental/preview.py](https://github.com/lbliii/patitas/blob/main/examples/incremental/preview.py) | **0.7.0** · Edit a paragraph and a code fence, then compare the preview with a fresh render |
| [incremental/edit_simulation.py](https://github.com/lbliii/patitas/blob/main/examples/incremental/edit_simulation.py) | Compare paragraph edits with a full parse |
| [differ/ast_diff.py](https://github.com/lbliii/patitas/blob/main/examples/differ/ast_diff.py) | Find changed blocks between two versions |
| [advanced/parallel_parse.py](https://github.com/lbliii/patitas/blob/main/examples/advanced/parallel_parse.py) | Parse documents in parallel |
| [advanced/serialize_ast.py](https://github.com/lbliii/patitas/blob/main/examples/advanced/serialize_ast.py) | Save and restore a tree with JSON |
| [llm_safety/llm_safe_context.py](https://github.com/lbliii/patitas/blob/main/examples/llm_safety/llm_safe_context.py) | Filter Markdown before sending text to a language model |

## Requirements

With Patitas already installed, use `python` in place of `uv run python`.
Examples on `main` follow the development version.
For highlighting, install `'patitas[syntax]'` and use `Markdown(highlight=True)`.

The two `.md` files are sample inputs. To export the portable guide, run

```bash
uv run python -m patitas.export examples/directives/portable.md --strict
```

## See Also

[API reference](../../reference/api/) · [Filter text for a language model](../../extending/llm-safety/)

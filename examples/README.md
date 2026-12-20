# Patitas Examples

Use Python 3.14 or later. From the root of a [Patitas checkout](https://github.com/lbliii/patitas),
run the first example with uv.

```bash
uv run python examples/basic/hello_markdown.py
```

Look for `<p>Install</p>` in the first result and `<h2 id="install">Install</h2>`
in the second. Run `uv run python examples/basic/markdown_class.py` to
see which lines make it into the menu.

## Examples

| Example | What to try |
| --- | --- |
| [basic/hello_markdown.py](basic/hello_markdown.py) | Turn a paragraph into a heading and compare the HTML |
| [basic/markdown_class.py](basic/markdown_class.py) | Build a menu that skips comments in code |
| [basic/profiles.py](basic/profiles.py) | Compare profiles and edit a page |
| [notebooks/parse_notebook.py](notebooks/parse_notebook.py) | Read a notebook without running Jupyter |
| [ast/typed_ast_walk.py](ast/typed_ast_walk.py) | Collect headings for a table of contents |
| [ast/transform_headings.py](ast/transform_headings.py) | Change heading levels in a copy of the tree |
| [linting/lint_markdown.py](linting/lint_markdown.py) | Find Markdown issues and add a custom rule |
| [plugins/math_and_tables.py](plugins/math_and_tables.py) | Enable tables, math and footnotes |
| [directives/builtin_directives.py](directives/builtin_directives.py) | Render callouts, dropdowns and tabs |
| [directives/custom_directive.py](directives/custom_directive.py) | Register a custom callout |
| [directives/compact.md](directives/compact.md) | Write cards, steps and tabs with `profile="patitas"` |
| [directives/portable.md](directives/portable.md) | Try the experimental CommonMark exporter |
| [incremental/preview.py](incremental/preview.py) | **Unreleased** · Edit a paragraph and a code fence, then compare the preview with a fresh render |
| [incremental/edit_simulation.py](incremental/edit_simulation.py) | Compare paragraph edits with a full parse |
| [differ/ast_diff.py](differ/ast_diff.py) | Find changed blocks between two versions |
| [advanced/parallel_parse.py](advanced/parallel_parse.py) | Parse documents in parallel |
| [advanced/serialize_ast.py](advanced/serialize_ast.py) | Save and restore a tree with JSON |
| [llm_safety/llm_safe_context.py](llm_safety/llm_safe_context.py) | Filter Markdown before sending text to a language model |

## Requirements

With Patitas already installed, use `python` in place of `uv run python`.
Examples on `main` follow the development version.
For highlighting, install `'patitas[syntax]'` and use `Markdown(highlight=True)`.

The two `.md` files are sample inputs. To export the portable guide, run

```bash
uv run python -m patitas.export examples/directives/portable.md --strict
```

# Patitas Examples

Runnable examples showcasing Patitas capabilities. Run from repo root:

```bash
python examples/basic/hello_markdown.py
python examples/notebooks/parse_notebook.py
# etc.
```

Or with `uv run`:

```bash
uv run python examples/basic/hello_markdown.py
```

## Examples

| Example | What it shows |
|---------|---------------|
| [basic/hello_markdown.py](basic/hello_markdown.py) | Parse + render in 3 lines |
| [basic/profiles.py](basic/profiles.py) | Compare syntax profiles and edit a page |
| [basic/markdown_class.py](basic/markdown_class.py) | High-level API (mistune-like) |
| [notebooks/parse_notebook.py](notebooks/parse_notebook.py) | Jupyter .ipynb parsing, zero deps |
| [ast/typed_ast_walk.py](ast/typed_ast_walk.py) | Visitor: collect headings for TOC |
| [ast/transform_headings.py](ast/transform_headings.py) | Immutable AST transform |
| [linting/lint_markdown.py](linting/lint_markdown.py) | Lint Markdown + write a custom rule |
| [directives/compact.md](directives/compact.md) | Linked cards, tabs, nested warnings and steps in `profile="patitas"` |
| [directives/portable.md](directives/portable.md) | Export cards, steps and code tabs with `python -m patitas.export examples/directives/portable.md --strict` |
| [directives/builtin_directives.py](directives/builtin_directives.py) | Admonition, dropdown, tabs |
| [directives/custom_directive.py](directives/custom_directive.py) | Add your own directive |
| [incremental/preview.py](incremental/preview.py) | Edit a paragraph and a code fence, then compare the preview with a fresh render |
| [incremental/edit_simulation.py](incremental/edit_simulation.py) | Check paragraph edits against a full parse and reuse unaffected blocks |
| [differ/ast_diff.py](differ/ast_diff.py) | Structural diff between parses |
| [plugins/math_and_tables.py](plugins/math_and_tables.py) | Tables, math, footnotes |
| [advanced/parallel_parse.py](advanced/parallel_parse.py) | Free-threading safe parallel parse |
| [advanced/serialize_ast.py](advanced/serialize_ast.py) | JSON round-trip for caching |
| [llm_safety/llm_safe_context.py](llm_safety/llm_safe_context.py) | Sanitize + render markdown for LLM context |

## Requirements

- `pip install patitas` (or `uv sync` in repo)
- Optional: `pip install patitas[syntax]` for syntax highlighting in code blocks

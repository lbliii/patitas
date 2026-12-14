# ฅᨐฅ Patitas

[![PyPI version](https://img.shields.io/pypi/v/patitas.svg)](https://pypi.org/project/patitas/)
[![Build Status](https://github.com/lbliii/patitas/actions/workflows/tests.yml/badge.svg)](https://github.com/lbliii/patitas/actions/workflows/tests.yml)
[![Python 3.14+](https://img.shields.io/badge/python-3.14+-blue.svg)](https://pypi.org/project/patitas/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![CommonMark](https://img.shields.io/badge/CommonMark-0.31.2-brightgreen.svg)](https://spec.commonmark.org/0.31.2/)
[![ReDoS Safe](https://img.shields.io/badge/ReDoS-Safe-brightgreen.svg)](docs/security.md)

**Read the headings. Render the same document.**

Patitas turns Markdown into a typed tree. Inspect its structure, collect links or build a table of contents before rendering HTML.

[Parse a document](https://lbliii.github.io/patitas/docs/get-started/) · [Explore extensions](https://lbliii.github.io/patitas/docs/extending/) · [Architecture](docs/architecture-guide.md)

**Beta · Python 3.14+**

```bash
pip install patitas
```

```python
from patitas import parse, render

document = parse("# Release notes")
print(document.children[0].level)
print(render(document))
```

The first line is `1`. The HTML contains a heading with the ID `release-notes`.
Default rendering preserves raw HTML and URLs. For user submissions, review the
[output sanitization policy](https://github.com/lbliii/patitas/blob/main/docs/security.md#output-sanitization)
before displaying the result.

## Choose how to read a document

`Markdown()` keeps the existing defaults, including automatic heading IDs,
directives and roles. Choose a profile explicitly for new integrations.

```python
from patitas import Markdown

plain = Markdown(profile="commonmark")
guide = Markdown(profile="patitas", plugins=["strikethrough"])

assert plain("# Setup") == "<h1>Setup</h1>\n"
assert guide("# Setup") == '<h1 id="setup">Setup</h1>\n'
assert guide("~~old~~") == "<p><del>old</del></p>\n"
```

CommonMark reads directive markers as ordinary Markdown. Patitas Markdown
supports [compact cards, steps and tabs](site/content/docs/directives/compact.md)
alongside explicit [MyST-inspired](https://mystmd.org/) forms. It flags unmatched
named closers and preserves unknown directives visibly. Neither profile
sanitizes HTML. See the [profile and editing example](examples/basic/profiles.py).

Applications with native directive handlers can opt in to
[compact groups](docs/public-api.md#profiles-and-editor-state) on their registry.

## Export to CommonMark

Turn a guide into portable Markdown with the experimental exporter. Run
`python -m patitas.export guide.md -o portable.md --strict` to create a new file.
See the [mapping and migration guide](site/content/docs/directives/export.md)
for whole projects and dynamic content.

For experimental Portable Markdown output, run
`python -m patitas.export guide.md --format pmd -o guide.pmd`.
Add `--font PATH` to embed a TrueType font for the reference viewer.

## Security

**Patitas is immune to ReDoS attacks.**

Traditional Markdown parsers use regex patterns vulnerable to catastrophic backtracking:

```python
# Malicious input that can freeze regex-based parsers
evil = "a](" + "\\)" * 10000

# Patitas: completes in milliseconds (no catastrophic backtracking)
```

Patitas uses a hand-written finite state machine lexer:
- **Single character lookahead** — No backtracking, ever
- **Linear time for typical input** — a few non-lexer paths remain super-linear on
  adversarial input; see [Known limitations](docs/security.md#known-limitations)
- **Safe for untrusted input** — pair with input-size limits and timeouts; see
  [Recommendations](docs/security.md#recommendations)

> ⚠️ **`render()` does not sanitize output.** The default renderer is
> CommonMark-compliant and passes raw HTML and `javascript:`/`data:` URLs
> through verbatim. For untrusted content, sanitize the AST before rendering
> (or render to plain text with `render_llm()`):

```python
from patitas import parse, render, sanitize
from patitas.sanitize import web_safe

doc = parse(untrusted_markdown)
# Strip HTML + disallowed URL schemes, then render HTML
html = render(sanitize(doc, policy=web_safe))
```

[Learn more about Patitas security →](docs/security.md)

---

## Performance

- **652 CommonMark examples** — measure on your machine with `benchmarks/benchmark_vs_mistune.py`; recent Python 3.14.2 free-threaded local runs are in the low tens of milliseconds.
- **Incremental parsing** — Reuse unaffected blocks for isolated text edits and reparse the full document for ambiguous boundaries.
- **Parallel scaling** — Free-threaded speedups depend on Python build, hardware, corpus size, and optional comparator packages. Run `python benchmarks/benchmark_parallel.py` to see results on your machine. One recent local run on Python 3.14.2 with 1,000 CommonMark documents:

  ```
    Threads    Time      Speedup
    1          0.07s     1.00x
    2          0.05s     1.42x
    4          0.04s     1.64x
    8          0.04s     1.75x
  ```

```bash
# From repo (after uv sync --group dev):
python benchmarks/benchmark_vs_mistune.py
python benchmarks/benchmark_parallel.py   # Free-threading scaling
pytest benchmarks/benchmark_vs_mistune.py benchmarks/benchmark_incremental.py benchmarks/benchmark_directives.py benchmarks/benchmark_scaling.py benchmarks/benchmark_excerpt.py -v --benchmark-only --benchmark-group-by=group
```

See [benchmarks/README.md](benchmarks/README.md) for the full suite (pipelines, phase-breakdown, CI threshold checks).

---

## Usage

<details>
<summary><strong>Typed AST</strong> — IDE autocomplete, catch errors at dev time</summary>

```python
from patitas import parse
from patitas.nodes import Heading, Paragraph, Strong

doc = parse("# Hello **World**")
heading = doc.children[0]

# Full type safety
assert isinstance(heading, Heading)
assert heading.level == 1

# IDE knows the types!
for child in heading.children:
    if isinstance(child, Strong):
        print(f"Bold text: {child.children}")
```

All nodes are `@dataclass(frozen=True, slots=True)` — immutable and memory-efficient.

</details>

<details>
<summary><strong>Directives</strong> — MyST-style blocks</summary>

```markdown
:::{note}
This is a note admonition.
:::

:::{warning}
This is a warning.
:::

:::{dropdown} Click to expand
Hidden content here.
:::

:::{tab-set}

:::{tab-item} Python
Python code here.
:::

:::{tab-item} JavaScript
JavaScript code here.
:::

:::
```

</details>

<details>
<summary><strong>Custom Directives</strong> — Extend with your own</summary>

```python
from patitas import Markdown, create_registry_with_defaults
from patitas.directives.decorator import directive

# Define a custom directive with the @directive decorator
@directive("alert")
def render_alert(node, children: str, sb) -> None:
    sb.append(f'<div class="alert">{children}</div>')

# Extend defaults with your directive
builder = create_registry_with_defaults()  # Has admonition, dropdown, tabs
builder.register(render_alert())

# Use it
md = Markdown(directive_registry=builder.build())
html = md(":::{alert} This is important!\n:::")
```

</details>

<details>
<summary><strong>Syntax Highlighting</strong></summary>

With `pip install patitas[syntax]`:

```python
from patitas import Markdown

md = Markdown(highlight=True)

html = md("""
```python
def hello():
    print("Highlighted!")
```
""")
```

Uses [Rosettes](https://github.com/lbliii/rosettes) for O(n) highlighting.

</details>

<details>
<summary><strong>Free-Threading</strong> — Python 3.14t</summary>

```python
from concurrent.futures import ThreadPoolExecutor
from patitas import parse

documents = ["# Doc " + str(i) for i in range(1000)]

with ThreadPoolExecutor() as executor:
    # Safe to parse in parallel — no shared mutable state
    results = list(executor.map(parse, documents))
```

Patitas is designed for Python 3.14t's free-threading mode (PEP 703).

</details>

<details>
<summary><strong>LLM Safety</strong> — Sanitize and render for RAG, retrieval</summary>

When sending Markdown to an LLM, sanitize untrusted content and render to plain text:

```python
from patitas import parse, sanitize, render_llm
from patitas.sanitize import llm_safe

doc = parse(user_content)
clean = sanitize(doc, policy=llm_safe)  # Strip HTML, dangerous URLs, zero-width chars
safe_text = render_llm(clean, source=user_content)
```

Pre-built policies: `llm_safe`, `web_safe` (alias), `strict`. Compose with `|`.

</details>

---

## Migrate from mistune

Same API — swap the import:

```python
from patitas import Markdown
md = Markdown()
html = md(source)
```

[Full migration guide →](docs/migrate-from-mistune.md)

---

## Development

```bash
git clone https://github.com/lbliii/patitas.git
cd patitas
uv sync --group dev
make release-gate
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for focused commands, the coverage/type
ratchets, and the dual Python 3.14/3.14t CI contract.

**Run benchmarks** (after `uv sync --group dev`):

```bash
python benchmarks/benchmark_vs_mistune.py
python benchmarks/benchmark_parallel.py   # Free-threading scaling demo
pytest benchmarks/benchmark_*.py -v --benchmark-only --benchmark-group-by=group   # Full suite
```

---

## License

MIT License — see [LICENSE](LICENSE) for details.

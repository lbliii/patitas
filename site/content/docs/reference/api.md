---
title: "Patitas Python functions for parsing and rendering"
description: "Look up signatures for rendering HTML, inspecting Markdown, sanitizing a document and reusing a parse."
draft: false
weight: 10
lang: en
type: doc
tags:
- api
- reference
keywords:
- api
- parse
- parse_notebook
- parse cache
- render
- render_llm
- sanitize
- extract_text
- extract_excerpt
- markdown
- serialization
- to_dict
- from_dict
category: reference
icon: code
nav_title: "API Reference"
---

# Patitas Python functions for parsing and rendering

Use [Markdown](#markdown) for HTML in one call. For a menu or link checker,
[parse](#parse) the source, read the [nodes](../nodes/) and [render](#render)
the same document. Keep the original source for fenced code.

**Raw HTML and URLs pass through by default.** [Sanitize](#sanitize)
untrusted input before rendering it for the web.

## Public API Boundary

Import public names from `patitas`.

```python
from patitas import Markdown, parse, render, Document, Heading
```

The top-level exports cover nodes, source locations, caches, visitors,
diffs, serialization, sanitization, registry builders and renderer protocols.
See the [generated reference](https://lbliii.github.io/patitas/api/) for signatures. Internal parser, lexer,
renderer and extension modules can change before 1.0. If you need an internal
name, [request a public export](https://github.com/lbliii/patitas/issues).

## Syntax profiles

| Selection | Interpretation |
| --- | --- |
| `Markdown()` or `profile=None` | Backward-compatible heading anchors, built-in roles and directives |
| `profile="commonmark"` | CommonMark 0.31.2, with literal directive markers and no automatic heading IDs |
| `profile="patitas"` | [Compact cards, steps and tabs](/docs/directives/compact/), explicit directives, roles and optional plugins |

The parser never guesses a profile. The strict profile rejects nonempty
plugins, highlighting and supplied directive or role registries with
`ValueError`. It also rejects incompatible extension nodes on render.
The Patitas profile rejects unknown plugin names. Explicit registries replace
its built-ins, even if empty. An empty plugin list leaves built-in handlers
enabled outside strict mode. Both profiles preserve raw HTML. Sanitize
untrusted content separately.

See [plugins](../../extending/plugins/) for tables, strikethrough and footnotes.

## High-Level API

### parse()

Parse Markdown into a typed abstract syntax tree (AST).

```text
def parse(
    source: str,
    *,
    profile: str | None = None,
    plugins: list[str] | None = None,
    max_nesting_depth: int = 100,
    source_file: str | None = None,
    directive_registry: DirectiveRegistry | None = None,
    cache: ParseCache | None = None,
) -> Document
```

**Parameters:**
- `source`: Markdown source text
- `source_file`: Optional source file path for error messages
- `directive_registry`: Custom directive registry (uses defaults if None)
- `cache`: Optional content-addressed parse cache (see [Parse Cache](#parse-cache))

**Returns:** Document AST root node

**Example:**

```python
from patitas import parse

doc = parse("# Hello **World**")
print(doc.children[0])  # Heading(level=1, ...)

# With parse cache (faster incremental builds)
from patitas import parse, DictParseCache
cache = DictParseCache()
doc1 = parse("# Hello", cache=cache)
doc2 = parse("# Hello", cache=cache)  # Cache hit, no re-parse
```

### render()

Render a Patitas AST to HTML.

```text
def render(
    doc: Document,
    *,
    profile: str | None = None,
    source: str = "",
    highlight: bool = False,
    directive_registry: DirectiveRegistry | None = None,
    role_registry: RoleRegistry | None = None,
) -> str
```

**Parameters:**
- `doc`: Document AST to render
- `source`: Original Markdown string, needed to recover fenced code
- `highlight`: Enable syntax highlighting for code blocks
- `directive_registry`: Custom directive registry for rendering

**Returns:** Rendered HTML string

**Example:**

```python
from patitas import parse, render

doc = parse("# Hello", profile="commonmark")
html = render(doc, source="# Hello", profile="commonmark")
print(html)  # <h1>Hello</h1>
```

### render_llm()

Render a Patitas AST to structured plain text for LLM consumption. No HTML; explicit
labels for code (`[code:lang]`), math (`[math] ... [/math]`), images (`[image: alt]`).
Skips HtmlBlock and HtmlInline for safety. Useful for RAG retrieval, context windows,
and model input.

```text
def render_llm(doc: Document, *, source: str = "") -> str
```

**Parameters:**
- `doc`: Document AST to render
- `source`: Original Markdown string, needed to recover fenced code

**Returns:** Structured plain text string

**Example:**

```python
from patitas import parse, render_llm

source = "# Hello **World**\n\n- item\n\n```python\nx = 1\n```"
doc = parse(source)
text = render_llm(doc, source=source)
# '# Hello World\n\n- item\n\n[code:python]\nx = 1\n[/code]\n\n'
```

See [LLM Safety](/docs/extending/llm-safety/) for the full parse → sanitize → render_llm pipeline.

### extract_text()

Extract plain text from any AST node. Skips HtmlBlock and HtmlInline. Used for heading
slugs, excerpts, and LLM pipelines.

```text
def extract_text(node: Node, *, source: str = "") -> str
```

**Parameters:**
- `node`: Any AST node (block or inline)
- `source`: Original Markdown string, needed to recover fenced code

**Returns:** Concatenated plain text from the node and its descendants

**Example:**

```python
from patitas import parse, extract_text

doc = parse("# Hello **World**")
extract_text(doc.children[0])  # 'Hello World'
```

### extract_excerpt() / extract_meta_description()

Structurally correct excerpt extraction that stops at block boundaries. Avoids mid-markdown
truncation and properly handles headings, paragraphs, and lists.

```text
def extract_excerpt(
    ast: Document | Sequence[Block],
    source: str = "",
    *,
    max_chars: int = 750,
    skip_leading_h1: bool = True,
    include_headings: bool = True,
    excerpt_as_html: bool = False,
) -> str

def extract_meta_description(
    ast: Document | Sequence[Block],
    source: str = "",
    *,
    max_chars: int = 160,
) -> str
```

**extract_excerpt** — Walks blocks in order, extracting text. Stops at block boundaries when
`max_chars` is reached. Optional HTML output with `<p>`, `<div class="excerpt-heading">`.

**extract_meta_description** — SEO-friendly ~160 chars, truncated at sentence boundary.

**Example:**

```python
from patitas import parse, extract_excerpt, extract_meta_description

source = "# Title\n\nFirst paragraph. Second sentence."
doc = parse(source)
extract_excerpt(doc, source)                        # Plain text
extract_excerpt(doc, source, excerpt_as_html=True) # HTML with structure
extract_meta_description(doc, source)               # ~160 chars for meta tags
```

### sanitize()

Apply a composable sanitization policy to strip unsafe content before LLM consumption or
web rendering. Policies compose via the `|` operator.

```text
def sanitize(doc: Document, *, policy: Policy | Callable[[Document], Document]) -> Document
```

**Parameters:**
- `doc`: Document to sanitize
- `policy`: `Policy` instance or callable `Document -> Document`

**Returns:** Sanitized document (immutable; original unchanged)

**Pre-built policies** (from `patitas.sanitize`):
- `llm_safe` — Remove raw HTML nodes, filter URL schemes and strip selected invisible and bidirectional characters from text.
- `web_safe` — Alias for `llm_safe`. Same policy for web display of untrusted content.
- `strict` — llm_safe + strip images (replace with alt text) + strip raw code blocks

The built-in URL policy allows `https`, `http` and `mailto` as well as
links without a scheme, including `//host/path`. It does not restrict
destinations to your site. Review any HTML produced by custom handlers.

**Composable policies:** `strip_html`, `strip_html_comments`, `strip_dangerous_urls`,
`normalize_unicode`, `strip_images`, `strip_raw_code`. Use `allow_url_schemes(*schemes)` for
custom URL filtering.

**Example:**

```python
from patitas import parse, sanitize
from patitas.sanitize import llm_safe, strip_html, allow_url_schemes

doc = parse("# Title\n\n<script>alert(1)</script>\n\n[link](javascript:void(0))")
clean = sanitize(doc, policy=llm_safe)

# Custom policy
custom = strip_html | allow_url_schemes("https")
clean = sanitize(doc, policy=custom)
```

See [LLM Safety](/docs/extending/llm-safety/) for the full pipeline.

### parse_notebook()

Parse a Jupyter notebook (`.ipynb`) to Markdown content and metadata. The converter uses Python’s `json` module without Jupyter. Supports nbformat 4 and 5.

```text
def parse_notebook(
    content: str,
    source_path: Path | str | None = None,
) -> tuple[str, dict[str, Any]]
```

**Parameters:**
- `content`: Raw JSON content of the `.ipynb` file (caller handles I/O)
- `source_path`: Optional path for title fallback when notebook has no title

**Returns:** Tuple of `(markdown_content, metadata_dict)`

- `markdown_content`: Markdown string — markdown cells as-is, code cells as fenced blocks, outputs as HTML
- `metadata`: Dict with `title`, `type: "notebook"`, `notebook.kernel_name`, `notebook.cell_count`, etc.

**Raises:**
- `json.JSONDecodeError`: If content is not valid JSON
- `ValueError`: If nbformat is 3 or older

Run this from the repository root to read the [sample notebook](https://github.com/lbliii/patitas/blob/main/examples/notebooks/sample-notebook.ipynb).

```python
from patitas import parse_notebook

path = "examples/notebooks/sample-notebook.ipynb"
with open(path, encoding="utf-8") as f:
    content, metadata = parse_notebook(f.read(), path)

# content: Markdown string ready for parse() or render
# metadata: title, type, notebook{kernel_name, cell_count}, etc.
print(metadata["notebook"]["kernel_name"])  # e.g. "python3"
```

Used by [Bengal](https://github.com/lbliii/bengal) for native notebook rendering — drop `.ipynb` into content and build.

### Markdown

High-level processor combining parsing and rendering.

```text
class Markdown:
    def __init__(
        self,
        *,
        profile: str | None = None,
        highlight: bool = False,
        plugins: list[str] | None = None,
        directive_registry: DirectiveRegistry | None = None,
        role_registry: RoleRegistry | None = None,
        max_nesting_depth: int = 100,
    ) -> None: ...

    def __call__(self, source: str) -> str: ...
    def parse(self, source: str, *, source_file: str | None = None, cache: ParseCache | None = None) -> Document: ...
    def parse_many(self, sources: Iterable[str], *, source_file: str | None = None, cache: ParseCache | None = None) -> list[Document]: ...
    def render(self, doc: Document, *, source: str = "") -> str: ...
```

**Example:**

```python
from patitas import Markdown

md = Markdown()
html = md("# Hello **World**")
print(html)  # <h1 id="hello-world">Hello <strong>World</strong></h1>

# With plugins
md = Markdown(plugins=["table", "math", "strikethrough"])
html = md("| a | b |\n|---|---|\n| 1 | 2 |")
```

### Edit a document

Use the same instance for both parses. The old range is half-open. The last
argument gives the replacement length in characters.

```python
from patitas import Markdown

md = Markdown(profile="patitas", plugins=["strikethrough"])
old = md.parse("~~old~~")
edited = md.parse_incremental("~~new~~", old, 2, 5, 3)
assert md.render(edited, source="~~new~~") == "<p><del>new</del></p>\n"
```

The standalone `parse_incremental` inherits profile and plugins from a live
tree unless overridden. Passing an explicit profile starts with its default
plugins. Pass custom directive registries again or use the instance method.
JSON stores syntax nodes only. After restoring a tree, choose the profile
and plugins explicitly. Unknown or changed settings force a full parse.

Use the same `Markdown` instance for successive edits with a custom directive
registry. Patitas can reuse unchanged blocks when a single line of plain
text changes between directives or inside a simple directive. Changes to
fences, raw bodies, references or registry identity use a full parse.
The HTML preview API keeps its existing fallback for custom registries.

### HTML previews

**Added in 0.7.0.** The [preview example](https://github.com/lbliii/patitas/blob/main/examples/incremental/preview.py) requires Patitas 0.7.0 or later.

`Markdown.preview(source, source_file=None)` returns an immutable `Preview`.
Apply edits using Python string offsets in its current source. The end
offset is exclusive. Invalid ranges raise `ValueError`.

```python
from patitas import Markdown

md = Markdown(profile="commonmark")
before = md.preview("~~~python\nprint('cat')\n~~~\n")
start = before.source.index("cat")
after = before.edit(start, start + 1, "b")
assert "bat" in after.html and "cat" in before.html
assert after.html == md.render(after.document, source=after.source)
```

Read the new HTML even if the tree is unchanged. Patitas stores code as
source offsets and can refresh a top-level fence after a single letter
replacement. A correction within a word can also refresh just one
top-level paragraph, including inline formatting and reference links.

```python
from patitas import Markdown

md = Markdown()
draft = md.preview("Read the **guode** [here][docs].\n\n[docs]: /guide")
i = draft.source.index("guode") + 2
corrected = draft.edit(i, i + 1, "i")
assert "<strong>guide</strong>" in corrected.html
assert 'href="/guide"' in corrected.html
```

Paragraph reuse requires a single letter between two letters and no
plugins. Changes to reference definitions, insertions, deletions and
changes in rendered length rebuild the preview. Custom registries,
syntax highlighting or an installed icon resolver disable reuse.
Each snapshot retains its source, document and HTML. Keep the latest
snapshot for the next edit.

## Parse Cache

Content-addressed cache for parsed ASTs. Key is `(content_hash, config_hash)`; value is
`Document`. Enables faster incremental builds (undo/revert, duplicate content) and can
replace path-based snapshot caches in consumers like Bengal.

### ParseCache protocol

```text
class ParseCache(Protocol):
    def get(self, content_hash: str, config_hash: str) -> Document | None: ...
    def put(self, content_hash: str, config_hash: str, doc: Document) -> None: ...
```

### DictParseCache

In-memory implementation. Not thread-safe — for parallel parsing, use a cache with
internal locking.

```python
from patitas import parse, DictParseCache

cache = DictParseCache()
doc = parse("# Hello", cache=cache)
# Second call with same source hits cache
doc2 = parse("# Hello", cache=cache)
```

### hash_content() / hash_config()

Compute cache keys. `hash_content(source)` returns SHA256 of source. `hash_config(config)`
includes the syntax version, profile, parser options and registry behavior.
Custom handlers and text transformers without a stable identity bypass reuse
and return `""`. The parser also separates source files to retain correct locations.

See [Performance](/docs/about/performance/) for optimization details and
[Serialization](/docs/extending/serialization/) for persistence patterns.

## Serialization API

Convert AST nodes to/from JSON-compatible dicts and strings. Deterministic output
for cache-key stability. Useful for caching parsed ASTs (Bengal incremental builds)
and sending ASTs over the wire (Purr SSE).

### to_dict() / from_dict()

In-memory dict format — use for caching or when you need to inspect or modify
the structure before serializing to JSON.

```python
from patitas import parse, to_dict, from_dict

doc = parse("# Hello **World**")
data = to_dict(doc)
restored = from_dict(data)
assert doc == restored
```

**to_dict(node: Node) -> dict[str, Any]**

- `node`: Any AST node (Document, Heading, Paragraph, etc.)
- **Returns:** JSON-compatible dict with `_type` discriminator

**from_dict(data: dict[str, Any]) -> Node**

- `data`: Dict produced by `to_dict`
- **Returns:** Reconstructed typed AST node

### to_json() / from_json()

JSON string format — use for persistence, wire transfer, or human inspection.

```python
from patitas import parse, to_json, from_json

doc = parse("# Hello **World**")
json_str = to_json(doc)
restored = from_json(json_str)
assert doc == restored
```

**to_json(doc: Document, *, indent: int | None = None) -> str**

- `doc`: Document AST root
- `indent`: Optional indent for pretty-printing (None = compact)

**from_json(data: str) -> Document**

- `data`: JSON string from `to_json`
- **Returns:** Reconstructed Document

See [Serialization](/docs/extending/serialization/) for caching and wire-transfer patterns.

## Configuration API

Use a context manager to scope parser settings to the current context.

### ParseConfig

Immutable configuration dataclass.

```python
from patitas import ParseConfig

config = ParseConfig(
    tables_enabled=True,
    math_enabled=True,
    strikethrough_enabled=False,
    task_lists_enabled=False,
    footnotes_enabled=False,
    autolinks_enabled=False,
    directive_registry=None,
    strict_contracts=False,
    text_transformer=None,
)
```

### ParseConfig.from_dict()

Create a `ParseConfig` from a dictionary. Unknown keys are silently ignored,
making this safe for framework integration where config may come from YAML
files or external sources.

```python
from patitas import ParseConfig

config = ParseConfig.from_dict({
    "tables_enabled": True,
    "math_enabled": True,
    "unknown_key": "silently ignored",
})
# config.tables_enabled == True
# config.math_enabled == True
```

### parse_config_context()

Context manager for temporary config changes.

```python
from patitas import parse_config_context, ParseConfig, Parser

with parse_config_context(ParseConfig(tables_enabled=True)):
    parser = Parser("| a | b |")
    result = parser.parse()
# Config automatically reset after context
```

### get/set/reset functions

```python
from patitas import ParseConfig, get_parse_config, set_parse_config, reset_parse_config

# Get current config
config = get_parse_config()

# Set custom config
set_parse_config(ParseConfig(math_enabled=True))

# Reset to defaults
reset_parse_config()
```

## Low-Level API

### Parser

`Parser.parse()` reads the current configuration and returns a tuple of blocks.
Use the top-level [parse](#parse) function for a `Document`.

```python
from patitas import Parser, parse_config_context, ParseConfig

# Simple usage (uses default config)
source = "# Release notes"
parser = Parser(source, source_file="example.md")
blocks = parser.parse()

# With custom config
with parse_config_context(ParseConfig(tables_enabled=True)):
    parser = Parser(source)
    blocks = parser.parse()
```

### Lexer

The state-machine lexer.

```python
from patitas import Lexer

source = "# Release notes"
lexer = Lexer(source)
tokens = list(lexer.tokenize())
```

### HtmlRenderer

The HTML renderer.

```python
from patitas import parse
from patitas.renderers.html import HtmlRenderer

source = "# Release notes"
doc = parse(source)
renderer = HtmlRenderer(source=source)
html = renderer.render(doc)
```

### LlmRenderer

The LLM-optimized renderer. Outputs structured plain text for model consumption.

```python
from patitas import parse
from patitas.renderers.llm import LlmRenderer

source = "# Release notes"
doc = parse(source)
renderer = LlmRenderer(source=source)
text = renderer.render(doc)
```

## Extension Points

### set_highlighter()

Set the global syntax highlighter. Accepts a `Highlighter` protocol implementation or a
simple callable `(code: str, language: str) -> str`.

```python
from html import escape
from patitas.highlighting import set_highlighter

def code_block(code, language):
    return f"<pre><code>{escape(code)}</code></pre>"

set_highlighter(code_block)
# Or pass None to clear
set_highlighter(None)
```

### set_icon_resolver()

Set the global icon resolver. Takes a callable `(name: str) -> str | None`.

```python
from patitas.icons import set_icon_resolver

icons = {"info": '<span class="icon-info"></span>'}
set_icon_resolver(icons.get)
# Or pass None to clear
set_icon_resolver(None)
```

## Changes in 0.7.0

The [changelog](https://github.com/lbliii/patitas/blob/main/CHANGELOG.md)
also covers source locations and reference scanning.

Outside strict CommonMark, the default renderer gives a symbol-only heading
such as `## 🐾` the anchor `section`. If a previous heading already uses that
ID, the renderer picks the next available suffix, such as `section-1`.
Empty headings keep their existing IDs. Explicit IDs and custom slugifiers
still take precedence.

With `Markdown(plugins=["footnotes"])`, each referenced note appears once
in first-reference order. Its backlinks include references from other notes.

A code fence in a list item ends when a nonblank line leaves the item,
even if the closing fence is missing. For example, the final link here
resolves to `/guide` and stays outside the code block.

````markdown
1. Run the command

   ```sh
   echo hello

Read [the guide][guide].

[guide]: /guide
````

Reference labels, destinations and titles can contain pipes. For example,
`[Guide][a|b]` resolves through `[a|b]: /one|two "A | B"`. The AST keeps
`/one|two` as the destination and the HTML renderer emits `/one%7Ctwo`.

A definition in a block quote can resolve links across the document.
Inside a quoted code fence, it remains example text. In this example,
`[Guide]` resolves to `/guide` even though the sample definition comes first.

````markdown
> ```md
> [Guide]: /example
> ```

[Guide]

[Guide]: /guide
````

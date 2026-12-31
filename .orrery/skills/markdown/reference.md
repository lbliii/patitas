# Patitas API reference

Public imports come from `patitas` unless noted. Version in this tree: 0.7.3.
Requires Python `>=3.14`. PyPI package name: `patitas`.

## Parse and render

```text
Markdown(
    *,
    profile: str | None = None,
    highlight: bool = False,
    plugins: list[str] | None = None,
    directive_registry: DirectiveRegistry | None = None,
    role_registry: RoleRegistry | None = None,
    max_nesting_depth: int = 100,
)
Markdown.__call__(source: str) -> str
Markdown.parse(source: str, *, source_file: str | None = None, cache: ParseCache | None = None) -> Document
Markdown.parse_many(sources, *, source_file: str | None = None, cache: ParseCache | None = None) -> list[Document]
Markdown.render(doc: Document, *, source: str = "") -> str
Markdown.parse_incremental(new_source, previous, edit_start, edit_end, new_length, *, source_file=None) -> Document
Markdown.preview(source: str, *, source_file: str | None = None) -> Preview
Preview.edit(start: int, end: int, replacement: str) -> Preview

parse(
    source: str,
    *,
    profile: str | None = None,
    plugins: list[str] | None = None,
    max_nesting_depth: int = 100,
    source_file: str | None = None,
    directive_registry: DirectiveRegistry | None = None,
    cache: ParseCache | None = None,
) -> Document

render(
    doc: Document,
    *,
    profile: str | None = None,
    source: str = "",
    highlight: bool = False,
    directive_registry: DirectiveRegistry | None = None,
    role_registry: RoleRegistry | None = None,
) -> str

render_llm(doc: Document, *, source: str = "") -> str
parse_incremental(new_source, previous, edit_start, edit_end, new_length, *, profile=None, plugins=None, source_file=None, directive_registry=None) -> Document
```

`Preview` fields: `source`, `document`, `html`. `edit` uses half-open Python
string offsets and raises `ValueError` for an invalid range.

## Text, lint, sanitize, frontmatter

```text
extract_text(node: Node, *, source: str = "") -> str
extract_excerpt(ast, source: str = "", *, max_chars: int = 750, skip_leading_h1: bool = True, include_headings: bool = True, excerpt_as_html: bool = False) -> str
extract_meta_description(ast, source: str = "", *, max_chars: int = 160) -> str

lint(source: str | Document, *, text: str = "", source_file: str | None = None, rules=None) -> list[Diagnostic]
# default rules: heading-increment, no-empty-link, trailing-whitespace
# Diagnostic: rule_id, message, location, severity
# str(diag) -> "file:line:col: [rule-id] message"

sanitize(doc: Document, *, policy: Policy | Callable[[Document], Document]) -> Document
# from patitas.sanitize import web_safe, llm_safe
# web_safe is an alias of llm_safe: strip HTML, allow http/https/mailto URLs, normalize Unicode

parse_frontmatter(content: str) -> tuple[dict, str]
extract_body(content: str) -> str
parse_notebook(content: str, source_path: Path | str | None = None) -> tuple[str, dict]
```

## AST nodes used most often

All nodes are frozen and carry `location: SourceLocation`.

| Node | Fields |
| --- | --- |
| `Document` | `children: tuple[Block, ...]` |
| `Heading` | `level`, `children`, `style`, `explicit_id` |
| `Paragraph` | `children` |
| `FencedCode` | `source_start`, `source_end`, `info`, `get_code(source)` |
| `Link` | `url`, `title`, `children` |
| `List` | `items`, `ordered`, `start`, `tight` |
| `ListItem` | `children`, `checked` |
| `Directive` | `name`, `title`, `options`, `children` |

`List` stores items on `items`, not `children`.

## Serialization, visitors, cache

```text
to_dict(node) -> dict
from_dict(data, *, directive_registry=None) -> Node
to_json(doc: Document, *, indent: int | None = None) -> str
from_json(data: str, *, directive_registry=None) -> Document
transform(doc: Document, fn) -> Document
diff_documents(old, new, *, recursive: bool = False) -> tuple[ASTChange, ...]
DictParseCache()  # not thread-safe
```

## CLI

No console script is installed. Export with:

```sh
python -m patitas.export SOURCE [-o OUTPUT] [--strict] [--base-path BASE_PATH]
    [--resolutions RESOLUTIONS] [--format {commonmark,pmd}]
    [--base-url BASE_URL] [--font FONT]
```

`SOURCE` is a UTF-8 Markdown file, a directory, or `-` for stdin. `--format pmd`
is experimental. `--font` and `--base-url` require `--format pmd`. Output paths
must not already exist.

## Profiles and plugins

Valid profiles: omitted/`None`, `"commonmark"`, `"patitas"`.
Plugin names: `table`, `strikethrough`, `task_lists`, `footnotes`, `math`,
`autolinks`, `all`.

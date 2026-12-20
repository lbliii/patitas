# Public API & Stability Contract (1.0)

Patitas follows a clear boundary between its **supported public API** and its
**internal implementation**. The public API is everything exported from the
top-level `patitas` package (i.e. the names in `patitas.__all__`). These symbols
follow semantic-versioning stability guarantees for 1.0: they will not be
removed or changed incompatibly within a major version without a deprecation
period.

Everything else — submodules, helper functions, private attributes — is
**internal** and may change without notice between any two releases, including
patch releases.

## Supported public API

Import these from the top level, e.g. `from patitas import Markdown, parse`.

### Core

- `parse` — parse Markdown source into a `Document` AST.
- `render` — render a `Document` AST to HTML.
- `parse_notebook` — parse a Jupyter notebook into a `Document`.
- `Markdown` — high-level parse + render processor.

### Profiles and editor state

Omit `profile` for backwards compatibility. Choose `"commonmark"` or
`"patitas"` at construction or pass the same selection to `parse` and
`render`. A different renderer cannot restore source consumed by extensions.
Keep the original Markdown when switching profiles.

In the Patitas profile, linked bullets inside `cards` become `card` directives.
Direct peer headings inside `steps` and `tabs` become `step` and `tab-item`
directives. Their locations identify the source bullet or heading. Deeper
headings stay in the body. The registry supplied by an application replaces
these defaults. Opt in on a custom registry with
`builder.build(compact_groups=("cards", "tabs", "tab-set", "steps"))`. Register
the group and its parsed child handler (`card`, `tab-item` or `step`) first.
A selected group accepts compact children even with the compatibility parser.
The registered handler receives typed options, parsed blocks, the source
location and the heading label with inline Markdown. Malformed shorthand
raises `DirectiveContractError` before the parent validates its children.
Use `from_json(payload, directive_registry=registry)` or the equivalent
`from_dict` keyword to recover those option types from trusted stored trees.
See [compact syntax](../site/content/docs/directives/compact.md).

For a live Patitas-profile tree, `render_llm` keeps group boundaries, labels,
card links and badge text. Loading JSON does not restore the profile. Reparse
the source with the configured instance before generating profile-aware text.

Use `md.parse_incremental(new_source, previous, edit_start, edit_end, new_length)`
for editors. The offsets are Python string indices in the old source and the
replacement length is in characters. Both the region and the fallback parse
use the same settings. In-memory documents retain private immutable syntax
settings for the standalone helper. The public JSON shape and structural
equality exclude these settings. Deserialized trees require a full parse on
the next edit. Select the desired profile explicitly when loading saved data.

Use the same `Markdown` instance for successive edits with a custom directive
registry. Patitas can reuse unchanged blocks when a single line of plain
text changes between directives or inside a simple directive. Changes to
fences, raw bodies, references or registry identity use a full parse.
The HTML preview API keeps its existing fallback for custom registries.

For an HTML preview, call `md.preview(source, source_file=...)`. It returns
an immutable `Preview` with `source`, `document` and `html`. Its
`edit(start, end, replacement)` method returns a new preview using the
same processor and file name. The half-open range uses Python string
indices in the previous source. Invalid ranges raise `ValueError`.

Replacing one letter with another inside a top-level fenced code block
can reuse the document and refresh just that block's HTML. The document
stores source offsets, so always read the new preview's HTML even when
the tree is unchanged.

In a top-level paragraph, replacing one letter between two letters can
reparse just the inline content and reuse the other blocks. This works
for multiline paragraphs and reference links when the inline text
matches its source and the definitions remain valid. The optimization
is limited to short paragraphs (up to 4,096 characters) without plugins.
Patitas rebuilds for ambiguous boundaries, changed HTML length, insertions
and deletions. Highlighting, custom registries and an installed icon
resolver disable all reuse.
Snapshots retain their full source and HTML. Keep only the revisions
you need. Start a new preview when changing processor settings.

### Parse cache

- `ParseCache`, `DictParseCache`, `hash_config`, `hash_content`

### AST nodes

- Block nodes: `Block`, `BlockQuote`, `Document`, `FencedCode`, `FootnoteDef`,
  `Heading`, `HtmlBlock`, `IndentedCode`, `List`, `ListItem`, `MathBlock`,
  `Paragraph`, `Table`, `TableCell`, `TableRow`, `ThematicBreak`
- Inline nodes: `Inline`, `CodeSpan`, `Emphasis`, `FootnoteRef`, `HtmlInline`,
  `Image`, `LineBreak`, `Link`, `Math`, `Role`, `SoftBreak`, `Strikethrough`,
  `Strong`, `Text`

### Directive extensibility

- `Directive`, `DirectiveRegistry`, `DirectiveRegistryBuilder`,
  `create_default_registry`, `create_registry_with_defaults`, `directive`

### Roles (inline `{role}` `` `content` `` extensibility)

- `RoleHandler` — protocol to implement a custom inline role.
- `RoleRegistry` — immutable registry of role handlers.
- `RoleRegistryBuilder` — mutable builder for a `RoleRegistry`.
- `create_default_role_registry` — factory returning the built-in roles
  (`ref`, `doc`, `kbd`, `abbr`, `math`, `sub`, `sup`, `icon`).

  The built-in roles render out of the box: `` Markdown()("{kbd}`Ctrl`") ``
  produces `<kbd>Ctrl</kbd>`. Pass a custom `role_registry=` to `Markdown`,
  `render`, to override or extend them.

### Linting

- `lint` — lint Markdown (a string or a pre-parsed `Document`) and return a
  sorted `list[Diagnostic]`.
- `Diagnostic` — a single lint finding (rule id, message, `SourceLocation`,
  `Severity`). Reuses `SourceLocation`; `str(diag)` prints
  `file:line:col: [rule-id] message`.
- `LintRule` — `@runtime_checkable` protocol for custom rules (`rule_id` /
  `default_severity` class vars + a `check(ctx)` method).
- `Severity` — `ERROR` / `WARNING` / `INFO` enum, with `.to_lsp()` for the LSP
  `DiagnosticSeverity` integer.

  The rich surface — `Linter`, `LintContext`, `LintRuleRegistry`,
  `LintRuleRegistryBuilder`, `create_default_lint_registry`, and the built-in
  rule classes — lives in the `patitas.linting` submodule. See `docs/linting.md`.

### Renderers

- `HtmlRenderer`, `LlmRenderer`, `render_llm`, `ASTRenderer`

### Text & content helpers

- `extract_text`, `extract_excerpt`, `extract_meta_description`
- `sanitize`, `Policy`
- `parse_frontmatter`, `extract_body`
- `parse_incremental` reuses blocks for isolated edits to documents created
  with `parse` and falls back to a full parse for uncertain boundaries.
  Use the same source filename and directive registry. For configured
  parsers, prefer `Markdown.parse_incremental` on the same instance.
- `CONTENT_CONTEXT_MAP`, `context_paths_for`

### Visitor & transform

- `BaseVisitor`, `transform`

### Diffing

- `ASTChange`, `diff_documents` compare tree structure. For zero-copy code
  fences, compare the backing source too. Replacing text with the same
  length can leave all stored offsets unchanged.

### Profiling

- `ParseAccumulator`, `profiled_parse`, `get_parse_accumulator`

### Serialization

- `to_dict`, `from_dict`, `to_json`, `from_json`

### Configuration (ContextVar-based)

- `ParseConfig`, `get_parse_config`, `set_parse_config`, `reset_parse_config`,
  `parse_config_context`

### Low-level building blocks

- `Lexer`, `Parser`, `SourceLocation`, `Token`, `TokenType`

### Version

- `__version__`

## Internal modules — NOT part of the stability contract

The following are implementation details. **Do not import from them.** They may
be renamed, restructured, or removed at any time without a deprecation period:

- `patitas.lexer` (use the top-level `Lexer` if you need it)
- `patitas.parser` (use the top-level `Parser`)
- `patitas.parsing.*` (block and inline parsing internals)
- `patitas.renderers.*` internals (helpers, render context, string builder)
- `patitas.tokens` internals beyond `Token` / `TokenType`
- `patitas.nodes` internals beyond the exported node classes
- `patitas.directives.*` and `patitas.roles.*` submodules — use the top-level
  directive/role API instead
- `patitas.stringbuilder`, `patitas.cache` internals, `patitas.profiling`
  internals, and any module or attribute prefixed with `_`

If you find yourself needing something that is only available via an internal
module, please open an issue so it can be considered for promotion to the
public API.

> Note: this boundary is enforced by `tests/test_public_api.py`, which pins the
> exact contents of `patitas.__all__`. Adding or removing a public symbol will
> fail CI until the pin (and this document) are updated deliberately.

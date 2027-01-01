# Changelog

All notable changes to Patitas will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.7.4] - 2027-01-01

### Fixed

- Keep emphasis delimiter matching working when a delimiter character is not
  pre-seeded in the opener index.
- Build the compiled pattern dispatcher and the unknown source-location
  placeholder once when many threads start together.

### Changed

- Classify a configured syntax highlighter when it is set, instead of checking
  the highlighter protocol on every code block.
- Compile the tab-item matcher once per process instead of once per tab-set.

## [0.7.3] - 2026-12-20

### Changed

- Reduce Markdown parsing work by scanning ordinary inline text in runs,
  dispatching directly to block scanners and deferring token locations until read.

## [0.7.2] - 2026-12-20

### Changed

- Parse ordinary prose, simple table rows and source line boundaries faster.
  Extended links and escaped pipes still follow their existing rules.
- Serialize compact document JSON without building a second tree. The wire
  format, source locations and pretty-printed output are unchanged.

## [0.7.1] - 2026-12-20

### Changed

- `Markdown.parse_incremental()` can now reuse unchanged blocks around isolated
  prose edits with custom directive registries. Keep the same parser instance
  across edits. Ambiguous changes still use a full parse.

## [0.7.0] - 2026-12-20

### Added

- `Markdown.preview()` creates an immutable HTML preview. `Preview.edit()`
  can refresh a single top-level code fence after a letter substitution
  or reparse one paragraph after a correction within a word.

### Changed

- The syntax and all extras use Rosettes 0.2.1 or later for highlighting.

### Documentation

- Compare a paragraph with a heading in the homepage preview and basic Python
  examples, then build a menu that skips shell comments.

### Fixed

- Keep reference definitions inside quoted code fences literal so they cannot
  override links elsewhere in the document.
- Preserve pipes in reference labels, destinations and titles for links and images.
- Give nonempty symbol-only headings a default `section` anchor. Empty headings
  retain their existing IDs, and strict CommonMark still omits heading IDs.
- Keep following paragraphs and reference links outside list code fences when
  the item ends. Respect closing marker indentation relative to the list.
- Track HTML blocks from their opening line and count reference-definition
  newlines once. Scan for opening brackets without copying the remaining source.
- Include backlinks from later footnotes and avoid rescanning all references for each note.

## [0.6.0] - 2026-12-14

### Added

- The experimental export command now accepts `--format pmd` for editable
  Portable Markdown documents with optional TrueType font embedding.

- Check Markdown exports against the reviewed documentation corpus across ten repositories in CI.

- Verify local build provenance before using Furatena output. Pass `--app-root`
  with `--public` and regenerate older manifests with `fura export --fresh`.

- Bundle verified generated files with `scripts/export_furatena.py --bundle`.
  Links work offline and a checksum list travels with the copied files.
  Generated links now require SHA-256 fingerprints from a fresh static export.

- A Furatena checkout helper rebuilds snapshots, checks heading links and verifies
  generated endpoints against a local static export before writing Markdown.

### Fixed

- Fall back to a full parse for edits involving uncertain Markdown boundaries,
  removed references or nested source coordinates.

- Restore dotted release tag links, heading anchors, repository references and
  feed discovery on the documentation site. Check rendered links before upload.

- Keep explicit directives working with host registries that predate compact
  groups. Restore the HTML homepage, guide indexes and dated release notes
  on the Patitas documentation site.

### Changed

- Refresh the README and getting-started guides with a runnable outline example,
  profile differences and guidance for rendering user submissions.

- Recursive AST comparisons descend directly into unequal containers to avoid
  repeated subtree hashing. HTML rendering resumes heading suffix numbering
  at the last allocation for each name in a document.

## [0.5.0] - 2026-12-13

### Added

- Git checkout helper for reviewing converted READMEs and internal guides
  while preserving links to tracked examples, source trees and project files.
- Offline checkout helper to generate and verify CommonMark snapshots for
  related pages, child cards and glossaries from a local Furatena mount.
- Custom directive registries can opt into compact groups and restore typed
  options from JSON. Card descriptions stay distinct from Markdown bodies.
  Plain text separates cards and includes their titles and descriptions.
- Choose `profile="commonmark"` for strict syntax or `profile="patitas"` for
  documentation syntax. Omitted profiles retain the existing defaults.
- In the Patitas profile, write cards as linked bullets and split steps or tabs
  with peer headings. Preserve explicit children, nested warnings and titled code tabs.
- Keep quoted card badges and URL query strings with fragments in CommonMark export.
- Use `Markdown.parse_incremental` to edit a document with its configured parser.
- Experimental `python -m patitas.export` command for moving a document or source
  tree to CommonMark, with strict review and snapshots for generated content.

### Fixed

- CommonMark export covers the built-in directive aliases and inline roles,
  preserves disclosure badges and descriptions, keeps short footnote definitions
  visible and rejects duplicate snapshot keys before writing.

- Portable export resolves documentation aliases and inline glossary snapshots.
  The local helpers can stage Python API modules and recover empty related lists
  from authored card links.
- CommonMark export keeps structured changelogs, profiles, author bios and
  button links. Directory exports resolve relative links written for published
  page directories when there is one match and no file-relative target.
- CommonMark export preserves examples in quoted fences and after escaped
  backticks. Directory exports resolve query strings, angle-bracket links,
  reference definitions and destinations with balanced parentheses.
- Concurrent first renders wait for syntax highlighting to become available
  instead of intermittently exporting plain code blocks.
- Retain the first nested list marker after a blank line in a list item.
- Keep plugins and depth limits during incremental edits and full fallback.
  Separate caches by syntax profile and source path, and restore outer parse
  settings after nested calls.
- Recover built-in directive options when reading saved JSON documents.
- Restored a clean `ty` gate with the current checker by typing pre-parsed inline
  tokens as `Inline` and using the current diagnostic code for the optional
  Rosettes import.

### Changed

- CI now tests both standard Python 3.14 (GIL enabled) and free-threaded 3.14t,
  raises the honest coverage floor from 67% to 80%, and runs a dual-interpreter
  lint/type/test/coverage gate before release distributions can reach PyPI.

## [0.4.0] - 2026-06-15

### Fixed

- **Directive rendering was broken end-to-end.** `HtmlRenderer._render_directive`
  called handlers with the wrong arity (`handler.render(directive, self)` instead
  of the documented `render(node, rendered_children, sb)` contract). The resulting
  `TypeError` was swallowed by a bare `except`, so **every** directive — including
  all five builtins (`note`/admonitions, `tab-set`/`tab-item`, `dropdown`,
  `container`) and any custom `@directive` — silently degraded to a generic
  `<div>`. Tabs rendered without tab navigation and dropdowns without
  `<details>`/`<summary>`. Handlers are now invoked correctly, and handler
  exceptions propagate instead of being silently swallowed.

- **Sanitizer URL-scheme bypass (XSS).** `_is_dangerous_url`/`_scheme_allowed`
  compared the raw URL string, so entity-encoded (`&#106;avascript:`), mixed-case
  (`JavaScript:`), and whitespace/control-obfuscated (`java\tscript:`) schemes
  slipped through `strip_dangerous_urls`, `llm_safe`, `web_safe`, and `strict`.
  URLs are now HTML-unescaped and control/whitespace-stripped before the scheme
  check. `allow_url_schemes` no longer drops scheme-less/relative URLs
  (`/path`, `#frag`, `page.html`).

- **Uncaught `RecursionError` on deeply nested input.** Deeply nested block
  quotes / lists / directives crashed the interpreter (a sub-1KB input was
  enough). Nesting is now bounded by `max_nesting_depth` and raises a catchable
  `ParseError`. (Single-line `>`*N lexer recursion, deeply nested inline
  emphasis, and the O(n²) inline bracket scan remain — tracked separately.)

- **`limit_depth()` was a documented no-op.** It now actually prunes block
  content nested beyond the limit.

### Added

- **Content linting** — `lint(source)` and a `LintRule` protocol that inspect the
  typed AST plus raw source, emitting `Diagnostic`s that reuse `node.location`.
  `lint` accepts a Markdown string (parsed internally) or a pre-parsed `Document`
  with its raw source via `text=`. Three starter rules ship: `heading-increment`
  (no skipped heading levels), `no-empty-link`, and `trailing-whitespace` (which
  excludes code-block content). `Diagnostic`, `LintRule`, and `Severity` (with
  `.to_lsp()`) are exported from `patitas.linting` and `patitas` top-level; the rich
  surface (`Linter`, `LintContext`, `LintRuleRegistry`/`Builder`,
  `create_default_lint_registry`, and the rule classes) lives in `patitas.linting`.
  See `docs/linting.md`.
- **`max_nesting_depth`** — new `ParseConfig` field and `Markdown(...)` argument
  (default 100) bounding block-container nesting depth for untrusted input.
- **Pre-built sanitize policies now use a URL allow-list.** `llm_safe`/`web_safe`/
  `strict` permit only `https`/`http`/`mailto` (plus relative URLs) rather than
  blocking a fixed deny-list, closing the novel-scheme gap.
- **`directive` decorator is now a public export** (`from patitas import directive`),
  matching the documented custom-directive workflow.
- **Behavioral test suites** — `tests/test_directive_rendering.py`,
  `tests/test_adversarial_input.py`, `tests/test_autolinks.py`, and new
  `tests/test_sanitize.py` cases assert real rendered output / behavior through
  the public API (the previous tests asserted config flags or called handlers
  directly, which is how the directive and autolinks breakage shipped green).

### Changed

- **Docs corrected to match measured reality** — README ("zero dependencies" →
  one dependency, PyYAML; incremental "~200x" → "~170x, up to ~430x"; ReDoS
  wording), ROADMAP ("6ms gap" → "~17ms / ~2.3x"), `docs/security.md` (default
  `render()` does **not** sanitize HTML/URLs; added nesting limits, known
  limitations, and output-sanitization sections), `docs/migrate-from-mistune.md`
  (plugins are opt-in, not default; HTML is not escaped by default), and
  `docs/gfm-compliance.md` (autolinks is a no-op; table divergences noted).

### Known Issues (tracked)

- The `autolinks` plugin is a no-op: bare-URL/email autolinking is not yet
  implemented (CommonMark angle-bracket autolinks work without it).
- Adversarial-input hardening remains for the O(n²) inline bracket scan,
  deeply nested inline emphasis (render recursion), and single-line `>`*N
  lexer recursion.

## [0.3.5] - 2026-03-09

### Added

- **`_line_start_for_offset()`** — O(log n) line boundary lookup with lazy line index. Replaces
  repeated `rfind("\n", 0, offset)` (O(n) per call) with bisect-based lookup. Used by directive
  `preserves_raw_content`, list parsing, and block core for line extraction.

- **Benchmark suite** — `benchmark_directives`, `benchmark_excerpt`, `benchmark_phase_breakdown`,
  `benchmark_pipelines`, `benchmark_scaling`, `profile_large_doc`, `check_thresholds` for CI.
  New groups: parse-directives, parse-preserves-raw, parse-scaling, phase-breakdown, excerpt,
  render-llm, parse-frontmatter, parse-sanitize-render-llm.

### Changed

- **excerpt.py** — Safer first-line extraction for code blocks: `(code or "").split("\n", 1)[0]`
  instead of `code.split("\n")[0] if code else ""` to avoid IndexError and avoid splitting
  full string when only first line is needed.

- **directive.py** — Edge case when `DIRECTIVE_CLOSE` not found: slice `raw_content` to end of
  source instead of failing.

- **List parsing** — Avoid duplicate `.split()` calls; use `find("\n")` instead of
  `split("\n")[0]` for line extraction (more efficient).

- **thread-safety.md** — Clarified extension points; added Code References table.

### Fixed

- **excerpt.py** — Safer handling for empty code in `FencedCode`/`IndentedCode` blocks.

## [0.3.4] - 2026-03-06

### Fixed

- **`preserves_raw_content` for list-like directives** — `_parse_block()` consumed list tokens
  before `raw_content` could capture them, so directives with `preserves_raw_content=True`
  (e.g. `list-table`) received empty or partial content. Now uses source offsets to extract
  verbatim text when `preserves_raw_content` is True.

## [0.3.3] - 2026-03-01

### Added

- **Frontmatter parsing** — `parse_frontmatter(content)` and `extract_body(content)` for
  YAML frontmatter extraction. `parse_frontmatter` returns `(metadata, body_markdown)`;
  complementary to `parse_notebook(content) -> (markdown_content, metadata)`. Handles
  valid frontmatter, missing/unclosed delimiters, and invalid YAML (graceful degradation).
  Normalizes `weight`, `order`, `priority` to float for SSG cascade/sort. Exported from
  `patitas.frontmatter` and `patitas` top-level.

### Changed

- **Dependencies** — Added `pyyaml>=6.0` as core dependency for frontmatter support.

## [0.3.2] - 2026-03-01

### Added

- **LLM renderer** — `render_llm(doc, source?)` and `LlmRenderer` for structured plain text
  output for model consumption. No HTML; markdown-like labels for code (`[code:lang]`),
  math (`[math] ... [/math]`), images (`[image: alt]`). Skips HtmlBlock and HtmlInline for
  safety. Exported from `patitas.renderers.llm` and `patitas` top-level.

- **Sanitization** — `sanitize(doc, policy)` and composable `Policy` instances. Strip HTML,
  dangerous URLs (javascript:, data:, vbscript:), zero-width/bidi characters (Trojan Source
  mitigation), images, raw code. Pre-built policies: `llm_safe`, `web_safe` (alias for llm_safe), `strict`.
  Compose via `|` operator. Exported from `patitas.sanitize` and `patitas` top-level.

- **`extract_text(node, source?)`** — Extract plain text from any AST node. Skips
  HtmlBlock/HtmlInline. Used for heading slugs, excerpts, LLM-safe rendering. Exported
  from `patitas.text` and `patitas` top-level.

- **LLM safety example** — `examples/llm_safety/llm_safe_context.py` demonstrates
  parse → sanitize → render_llm pipeline for RAG/retrieval contexts.

- **Parallel benchmark** — `benchmarks/benchmark_parallel.py` for free-threading scaling
  demo. Near-linear speedup on multi-core (e.g. 6.6x on 8 threads).

### Changed

- **README** — Updated free-threading wording and parallel benchmark example.
- **Ruff** — Dev dependency bumped to `>=0.15.1` (fixes except-parenthesis bug with PEP 758).

## [0.3.1] - 2026-02-15

### Added

- **Parse cache** — Content-addressed `(content_hash, config_hash) -> Document` cache.
  `parse()`, `Markdown.parse()`, and `Markdown.parse_many()` accept optional `cache:
  ParseCache | None`. `DictParseCache` for in-memory use; `hash_content()` and
  `hash_config()` for key computation. Enables faster incremental builds (undo/revert,
  duplicate content). Exported from `patitas.cache` and `patitas` top-level.

- **`examples/`** — Runnable examples showcasing Patitas: basic (hello, Markdown class),
  notebooks (parse_notebook), AST (visitor, transform), directives (builtin, custom),
  incremental, differ, plugins (math, tables, footnotes), advanced (parallel parse,
  serialize). Run with `python examples/basic/hello_markdown.py` etc.

- **Excerpt support** — `extract_excerpt(ast, source, ...)` and `extract_meta_description(ast,
  source)` for structurally correct excerpt extraction from AST. Stops at block boundaries;
  optional plain text or HTML output. Useful for list previews, meta descriptions, search
  snippets. Exported from `patitas.excerpt` and `patitas` top-level.

### Fixed

- **`@directive` decorator** — `parse()` now accepts `options` kwarg (was `opts`), matching
  parser invocation and fixing custom directive registration.

## [0.3.0] - 2026-02-14

### Added

- **`parse_notebook(content, source_path?)`** — Parse Jupyter notebook (.ipynb) JSON to
  (markdown_content, metadata) in the same shape as Markdown with frontmatter. Zero
  dependencies (stdlib `json` only). Supports nbformat 4.x. Converts cells to Markdown
  (fenced code blocks, output rendering). Extracts metadata (title, kernelspec, Jupytext).
  Exported from `patitas.notebook` and `patitas` top-level.

### Changed

- **MathRole** — Output raw LaTeX (no `\( \)` delimiters) to match plugin format for
  KaTeX `katex.render()` compatibility. Both plugin and role now emit identical structure.

## [0.2.0] - 2026-02-13

### Added

- **Incremental re-parsing** — `parse_incremental(new_source, previous, edit_start,
  edit_end, new_length)` accepts a previous AST and an edit range, identifies which
  top-level blocks overlap the edit, re-parses only that region, and splices new blocks
  back into the existing AST. Unaffected blocks are reused with adjusted offsets. Cost
  is O(change) rather than O(document). Falls back to full re-parse on failure.
  Exported from `patitas.incremental` and `patitas` top-level.

- **AST differ** — `diff_documents(old, new)` returns a tuple of `ASTChange` objects
  describing structural differences between two Document trees. Supports incremental
  builds, change detection, and live preview. Frozen-node equality makes identical
  subtrees O(1). Exported from `patitas.differ` and `patitas` top-level.

- **BaseVisitor and transform()** — `BaseVisitor` for typed AST traversal with
  `visit_*` dispatch; `transform(doc, fn)` for immutable bottom-up rewriting.
  Enables heading extraction, link collection, and structural rewrites without
  mutating the tree. Exported from `patitas.visitor` and `patitas` top-level.

- **Serialization** — `to_dict`, `from_dict`, `to_json`, `from_json` for JSON
  round-trip of AST nodes. Deterministic output for cache-key stability. Useful
  for caching parsed ASTs (Bengal incremental builds) and sending diffs over the
  wire (Purr SSE). Exported from `patitas.serialization` and `patitas` top-level.

- **Profiling** — `profiled_parse()`, `ParseAccumulator`, `get_parse_accumulator()`
  for parse-time profiling and bottleneck analysis.

- **ParserHost protocol** — Protocol for mixin contracts in the parser, enabling
  cleaner extension points.

### Fixed

- **`get_headings` thread-safety** — Rendering now uses `ContextVar` for
  heading context, fixing race conditions under free-threading.

### Changed

- CI type checker switched from mypy to ty.
- Coverage configuration with fail-under threshold.
- Removed dead `_peek` and `_advance` lexer methods.
- Removed unnecessary `from __future__ import annotations` imports.

## [0.1.1] - 2026-01-13

### Added

- **`Parser._reinit()`** — Reinitialize parser for reuse, enabling instance pooling in frameworks like Bengal. Resets all per-parse state while keeping the instance allocated, reducing allocation overhead for high-volume parsing.

- **`ParseConfig.from_dict()`** — Create ParseConfig from dictionary, useful for framework integration where config may come from external sources.

## [0.1.0] - 2026-01-12

### Added

- Initial extraction from Bengal's embedded parser
- Core Markdown parser with CommonMark 0.31.2 compliance (652 examples)
- Zero-copy lexer with O(n) guaranteed parsing
- Typed AST with frozen dataclasses
- StringBuilder for O(n) rendering
- Plugin system: tables, footnotes, math, strikethrough, task lists
- Directive system with MyST-style fenced syntax
- Role system for inline extensions
- Free-threading support (Python 3.14t ready)

### Installation Tiers

- `patitas` — Core parser (zero dependencies)
- `patitas[directives]` — Portable directives (admonition, dropdown, tabs)
- `patitas[syntax]` — Syntax highlighting via Rosettes
- `patitas[bengal]` — Full Bengal directive suite

### Changed

- **`DelimiterToken`** — Renamed `count` attribute to `run_length` for clarity (vs Bengal's embedded version).

[Unreleased]: https://github.com/lbliii/patitas/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/lbliii/patitas/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/lbliii/patitas/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/lbliii/patitas/compare/v0.3.5...v0.4.0
[0.3.5]: https://github.com/lbliii/patitas/compare/v0.3.4...v0.3.5
[0.3.4]: https://github.com/lbliii/patitas/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/lbliii/patitas/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/lbliii/patitas/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/lbliii/patitas/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/lbliii/patitas/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/lbliii/patitas/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/lbliii/patitas/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/lbliii/patitas/releases/tag/v0.1.0

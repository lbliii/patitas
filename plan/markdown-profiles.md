# Choosing a Markdown profile

**Approved contract · 13 December 2026 · Patitas maintainers**

The local implementation includes the three call patterns, configuration
isolation, editor fixes and the approved compact forms. Site adoption remains separate. See [the profile tests](../tests/test_profile_modes.py) and
[the public API](../docs/public-api.md).

Keep existing calls compatible. Give users two deliberate choices for new work.
Use CommonMark for interchange and Patitas Markdown for authored documentation.
Choose once per document or collection. Never guess from punctuation.

## Contract

| Call | What the reader gets |
| --- | --- |
| `Markdown()` | Today's behavior, including generated heading IDs and built-in directives and roles. Preserve existing plugin selection and custom handlers. No new shorthand. |
| `Markdown(profile="commonmark")` | CommonMark 0.31.2. Exact reference HTML for the official fixture. No generated IDs, directives, roles, extended plugins or highlighting. Ordinary Markdown inside unfamiliar punctuation still works. |
| `Markdown(profile="patitas")` | Explicit forms, linked cards and peer headings in steps and tabs. Generated heading IDs, built-in notes and roles. Independent plugins remain opt-in. Every added form needs a portable equivalent. |

Only the first call worked on the baseline. Treat omission and `None` alike.
Reject unknown profile names at construction or entry, before any cache lookup.
Use two named profiles. Omission protects compatibility without introducing a
third dialect that authors must learn. No scheduled default switch.

For a new Furatena collection, set the Patitas profile explicitly after the
adapter passes the adoption checks. Leave existing collections and plain
Markdown consumers on their current settings. Keep MyST import explicit.
Credit MyST as inspiration and document the subset covered by the adapter.

## What the same input means

~~~markdown
# Setup

:::{note}
Use {kbd}`Ctrl`.
:::
~~~

| Path | Logical structure | HTML meaning | Portable Markdown |
| --- | --- | --- | --- |
| Current public defaults | Heading, note, paragraph with keyboard role | An anchored heading and titled callout with a keyboard label | Heading and labeled quote below |
| CommonMark | Heading, paragraph with literal markers and a code span | Plain heading, visible braces and colons, inline code | The original source already has this strict interpretation |
| Patitas | Same as current explicit form | Same as current public rendering | Same labeled quote as defaults |

Proposed portable output from the rich interpretation

~~~markdown
# Setup

> **Note**
>
> Use `Ctrl`.
~~~

Changing the input profile reinterprets the source. Exporting converts the
document's meaning. People leaving Patitas need the second operation.

For compact cards the opt-in recognizes a list of linked titles with
local options inside a cards block. A plain list outside the block stays a list.
Keep explicit rich bodies as the escape hatch. Accept a shortcut only after
paired examples preserve destinations, descriptions, labels, order, source
locations and portable output. Keep queries, includes and visibility decisions
in the publisher. Never execute templates in the parser.

## Parameters and failures

- **Default.** Keep current calls, custom registries and plugin behavior. An
  empty plugin list disables optional plugins while built-in handlers remain.
  Preserve the bare renderer's generic wrappers when registries are absent.
- **CommonMark.** Accept omitted or empty plugins. Reject nonempty plugin
  requests, custom directive or role registries, and highlighting with a
  `ValueError` naming the incompatible option and the profile. Retain ordinary
  CommonMark autolinks and the existing resource limits. Parsing strict syntax
  and sanitizing HTML remain separate responsibilities.
- **Patitas.** Built-in docs syntax has a stable definition. Keep tables,
  strikethrough, task lists, footnotes, math and automatic bare-URL linking
  selectable independently. Pin the effective set for reproducible builds.
  Avoid a moving `all` preset in new publisher configurations. Reject unknown
  plugin names in named profiles. A supplied registry replaces the corresponding
  default handlers as it does today. Resolve each construct once. No implicit
  merge or second registration by Furatena.
- **Author mistakes.** A malformed document is different from invalid API
  configuration. In Patitas mode preserve an unmatched closing marker in full
  and report the actual and expected names at the source span. Preserve unknown
  constructs visibly. Validation can block publication. In CommonMark mode
  those markers are ordinary text. Leave existing behavior in omitted mode
  pending a separate compatibility decision.
- **Literal regions.** Give fenced, indented, inline and escaped examples
  precedence over extension recognition. Never apply a global substitution
  before parsing. A role inside a code example must reach the reader unchanged.

## One decision across the pipeline

1. Prefer a configured `Markdown` instance for calling, parsing, batch parsing,
   incremental editing and rendering. Resolve immutable options once per
   instance. Use the same settings for every reparse and fallback. Keep
   low-level constructors backward compatible.
2. Allow `profile=` on the module functions for symmetry. Document
   `render(parse(source, profile=p), source=source, profile=p)`. Keep the same
   explicit selection on both calls. Bare document trees do not establish the
   original profile. Rendering an extended tree as strict HTML cannot recover
   the literal input. Reject incompatible extension nodes in explicit strict
   rendering and direct callers to reparse the original source or export.
   Avoid changing the public Document shape solely for profile selection.
3. Include profile, syntax version, effective parsing options and parse-affecting
   registry semantics in cache identity. Identical handler names alone cannot
   prove equivalence. Bypass reuse for unidentifiable custom behavior. Separate
   output caching from parse caching. Never reuse across unknown prior settings.
   Reparse fully when the previous editor state lacks a matching configuration.
4. Restore per-call context on success and failure. Keep registries immutable
   during use. Verify mixed profiles concurrently with isolated or locked caches.
   Keep literal text and source spans available for downstream review.

## Evidence and acceptance

The [characterization test](../tests/test_profile_contract.py) on the local
baseline records all 62 generated ID attributes in 40 official examples.
Those are the only observed differences from the vendored 0.31.2 HTML.
Outside the fixture, the current parser also recognizes directives and roles.
Removing heading IDs alone cannot deliver strict parsing.

**Editor regression on the original baseline.** Without a plugin argument,
a full parse struck the word and an edited parse showed the tildes. Both now
produce the same HTML. The pilot Furatena renderer also uses separate full
and incremental entry points. Recheck it end to end before attributing a
published defect to that adapter.

~~~python
from patitas import Markdown, create_default_registry
from patitas.incremental import parse_incremental

registry = create_default_registry()
md = Markdown(plugins=["strikethrough"], directive_registry=registry)
before, after = "~~old~~\n", "~~new~~\n"
edited = parse_incremental(after, md.parse(before), 2, 5, 3, directive_registry=registry)
assert md.render(edited, source=after) == md(after) == "<p><del>new</del></p>\n"
~~~

| Owner | Proof before adoption |
| --- | --- |
| Patitas core and tests | Preserve the omitted-profile test. Run every official example in strict mode against unmodified fixture HTML. Add negative extension examples, conflicting options and malformed closers. |
| Parser and cache | Make the editor example agree across full, cached, batch and incremental paths with the same settings. Verify cold fallback on profile changes, distinct registries, exception recovery and both GIL modes. Compare existing benchmarks before changing any hot path. |
| Portable export | Validate a link with both query and fragment. Resolve the local path while retaining both suffixes, or issue a located warning and write nothing in strict export. Require a second reader for paired extension fixtures. |
| Furatena | Verify literal examples through native and MyST paths, including the [reported adapter issue](https://github.com/lbliii/furatena/issues/701). Test existing and opted-in collections separately. Compare reader HTML, Markdown, search and agent evidence. |

**Implementation boundary.** The approved profile work preserves the public
JSON shape. The in-memory root has a private immutable summary of parser
settings for live edits. It excludes handlers and is ignored in equality.
Editors must supply the configuration for restored documents. A change of
profile, a custom directive registry or unknown previous settings forces a
full parse. Only the approved forms in the [compact syntax guide](../site/content/docs/directives/compact.md) are enabled.

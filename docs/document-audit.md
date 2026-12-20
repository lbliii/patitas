# Markdown document audit

The first batch fixes lost links after list fences, incorrect source lines
and repeated scans of references and footnotes. The large real documents
show no consistent end-to-end speedup.

## Evidence

The read-only sample includes 132 English Datadog and 124 multilingual
Kubernetes documents. See the [sampling and timing method](../benchmarks/README.md#document-audit).
The inputs were already imported. No shortcode expansion, network requests
or downstream anchor rewriting were performed. Site-specific syntax such as
Hugo shortcodes is outside this comparison.

| Observation | Before | After |
| --- | ---: | ---: |
| Top-level blocks whose start line disagrees with their character offset | 3,626 | 0 |
| Missing occurrences of links to reference targets in Datadog | 11 | 0 |
| Headings found by the default renderer | 3,590 | 3,595 |
| Empty or duplicate heading IDs within sampled documents | 0 | 0 |
| Edits disagreeing with a fresh AST or HTML render | 0 | 0 |
| Edits reusing a block at the same index, out of 482 | 35 | 41 |

The two affected Datadog guides were `eks_fargate.md` and the Java tracing
library guide. An unclosed list fence consumed the definitions at the end
of one document. A four-space fence in the other left following prose in
code. Reduced examples cover both fence characters and verify escaping.
The comparison covered 1,385 occurrences of links to reference targets.
No such targets were found in the sampled Kubernetes bodies. The check does
not validate the meaning or existence of each destination.

The source check covers block starts only. Inline locations can still point
to their owning block, and some nested parsers use local coordinates.
The edit comparison uses the default profile and includes full-parse fallbacks.
The link comparison uses the strict CommonMark profile.

A separate synthetic case exposed empty anchors for nonempty symbolic headings.
The follow-up uses `section` with the usual collision handling for these headings.
It preserves empty headings, explicit IDs, custom slugifiers and strict CommonMark.

## Timing and memory

CPython 3.14.8, macOS ARM64, one worker, concurrent machine load. Times are
milliseconds. Peak allocations are MiB from tracemalloc, excluding prior
inputs and pre-parsed trees. The baseline predates the first audit checkpoint.

| Workload | Before ms | After ms | Before peak | After peak |
| --- | ---: | ---: | ---: | ---: |
| Parse 8,000 synthetic reference definitions | 215.42 | 41.31 | 4.387 | 4.383 |
| Render 4,000 distinct synthetic footnotes | 223.72 | 6.10 | 2.503 | 2.773 |
| Datadog MCP tools, 264,913 characters, parse and render | 42.13 | 40.36 | 3.700 | 3.699 |
| Kubernetes metrics, 463,442 characters, parse and render | 1.88 | 2.91 | 1.335 | 1.335 |

The reference scanner now searches only the opening columns. Footnote
rendering groups references in one pass and retains rendered bodies until
all backlinks are known, including links from later notes. This trades
0.27 MiB of peak allocations for the faster synthetic render.

Real-file results varied. To check the apparent Kubernetes slowdown, five
interleaved runs per revision used the median of seven warm pipeline calls
per process with cyclic GC disabled during timing. Median process times
were 2.04 → 1.91 ms for Kubernetes and 39.26 → 39.02 ms for Datadog.
The Kubernetes page consists largely of raw HTML. Document length alone
is a poor predictor of parsing cost.

To reproduce, use the same script on both revisions with the imported
content directories supplied locally. Set `PYTHONPATH` to the corresponding
source tree and use the same Python environment with development dependencies.

```sh
python benchmarks/audit_documents.py --stress "$DD" "$K8S" \
  "$DD/mcp_server/tools.md" "$K8S/docs/reference/instrumentation/metrics.md"
```

## Reference fidelity follow-up

A pipe in a label or destination previously split the wrong fields. For
`[x]: /a|b`, the renderer now receives the entire destination and writes
`/a%7Cb` into the HTML. The lexer retains the existing token format.
When more than two pipe characters appear in a token, the parser recovers
the fields from the original source with a second read of the definition.
This preserves escaped characters and multiline definitions without changing
the AST or URL encoder.

Quoted fences keep definition-like lines literal until a matching closer
or the end of the quote. A shorter fence, a different marker or an extra
quote marker inside the example cannot activate a definition. The lexer
still exposes ordinary quoted definitions for document-wide lookup.

Run `python benchmarks/audit_documents.py --references` on each revision
using the same script. The following measurements compare the first audit
checkpoint with both reference fixes applied. Times and traced allocations
use the methodology above. The synthetic workloads have 4,000 lines of
definitions or quoted code.

| Workload | Before ms | After ms | Before peak MiB | After peak MiB |
| --- | ---: | ---: | ---: | ---: |
| Plain definitions | 24.12 | 23.82 | 2.245 | 2.245 |
| Pipes in every field | 21.05 | 38.90 | 1.354 | 2.291 |
| Definition-like lines in quoted code | 41.66 | 26.22 | 5.258 | 3.932 |

The old parser collapsed distinct labels at the first pipe. Correct parsing
retains all of them and rescans ambiguous definitions. Quoted examples now
avoid building a reference table for code. These cases were reproduced with
synthetic inputs. The same real-document sample retained full and incremental
parity, with no missing target occurrences or incorrect top-level start lines.

## Incremental HTML previews for fenced code

For an editor that already has a preview, replacing a letter in a top-level
code fence can reuse the immutable tree. The renderer records the HTML
boundaries of each eligible fence during the initial render. Only the
edited fence is rendered again, with the new source and normal escaping.
The preview still builds complete source and HTML strings, so the cost
includes copying text proportional to document size. Older snapshots
retain their own strings until released.

### Reproduction

Run from the repository root with the development dependencies installed.
These measurements used CPython 3.14.8 on macOS ARM64 with one benchmark
process under varying machine load.

```bash
python -m benchmarks.preview_edits /tmp/fura-dd-en3/content /tmp/fura-k8s-audit19/content
```

The [sampling method](../benchmarks/README.md#incremental-html-previews) selected
249 English Datadog and 317 multilingual Kubernetes documents. The edits
were synthetic single-letter substitutions in real bodies of at least
20,000 characters. Source, AST including positions, and HTML matched a
fresh parse and render for all 9,056 sampled changes. Of these, 786
qualified for reuse. The other edits included changes to directive names,
which can produce expected diagnostics from both paths.

### Warm edit timings

The baseline uses `Markdown.parse_incremental` and a complete HTML render.
Both paths include building the new source. Times exclude the initial
preview, client updates and browser layout. Ranges cover two runs of the
default profile. Ratios use paired timings, so they can differ from
dividing the two medians.

| Sample | Documents | Baseline median ms | Preview median ms | Median speedup | Aggregate speedup |
| --- | ---: | ---: | ---: | ---: | ---: |
| First eligible fence edit | 223 | 4.77–5.01 | 0.0124–0.0137 | 382–404× | 281–294× |
| First random edit | 566 | 4.69–5.02 | 4.42–4.78 | 1.01× | 1.08× |
| Random edits requiring a rebuild | 518 | 4.68–5.06 | 4.66–5.15 | 1.00× | 1.00× |

The groups overlap. Only 48 of the first random edits qualified for
reuse. The large gain is specific to eligible fences. No typing-frequency
model, insertion speedup or general Markdown speedup is implied.

## Paragraph corrections in HTML previews

A preview records the original inline input range and rendered HTML range
for eligible top-level paragraphs. It retains a read-only reference table.
A one-letter correction between letters reparses the paragraph with the
same settings and reference definitions. If a later nested block added
definitions, the earlier paragraph is ineligible. If the HTML changes
length, rebuilding prevents stale offsets in later edits.

The [benchmark](../benchmarks/README.md#incremental-html-previews) uses
the same command, sample and timing method as the fence study. The two
runs below compare warm edits with incremental parsing plus full rendering
on CPython 3.14.8, macOS ARM64, one process under varying machine load.
Both methods build complete source and HTML strings. The measurements
exclude initial preview construction and browser layout.

Of 9,056 sampled substitutions, 2,629 updated a single paragraph and 786
refreshed a fence. The edited source, tree including positions and HTML
matched fresh parsing and rendering throughout. An additional replay
applied all 16 edits per file in sequence using Unicode letters and
checked the result against a fresh parse after each edit.

| Sample | Documents | Median paired speedup | Aggregate speedup |
| --- | ---: | ---: | ---: |
| First eligible paragraph edit | 449 | 132–139× | 131–135× |
| First eligible fence edit | 223 | 374–390× | 270–283× |
| First random edit | 566 | 1.03–1.07× | 1.58–1.59× |
| Random edits requiring a rebuild | 334 | 0.97× | 0.97× |

The samples overlap. In the first random edit group, 184 edits used
paragraph reuse, 48 used fence reuse and 334 rebuilt. The rebuild group
took roughly 3% more time in aggregate than the baseline. The large gain
for eligible paragraphs is specific to these substitutions. Insertions
and deletions still rebuild the preview.

## Remaining issues in priority order

1. **Container boundaries and reference fidelity.** A definition
   directly following a list marker can also remain literal. The list
   fix tracks a single content indent. Returning from a nested list to
   an unclosed fence in the outer item still needs container-aware handling.
   Some indented quoted examples with leading tabs also differ from
   markdown-it-py in the whitespace rendered inside the code block.
2. **Incremental reuse.** Reference definitions, directives and explicit
   anchors trigger conservative fallbacks. Measure eligible edits separately
   before widening reuse. Keep exact nested locations, rendered HTML and
   definition invalidation as correctness gates.

# Benchmarks

Performance comparison of Patitas against other Python Markdown parsers.

## Document audit

Run in the development environment with a read-only Markdown directory, one
or more large files, or the synthetic stress cases. No network access is needed.

```bash
python benchmarks/audit_documents.py --stress /path/to/content /path/to/large.md
python benchmarks/audit_documents.py --references
```

For each directory the script sorts Markdown files by byte size and path,
takes every 32nd file plus the largest five, and strips leading YAML front
matter. It compares full and incremental ASTs and HTML after two replacements
in the middle eligible paragraph or heading. Reuse counts edits that retain
at least one block at the same index. Start-line checks cover top-level blocks.

The link comparison counts anchors targeting reference destinations known to
markdown-it-py in CommonMark mode. This flags possible omissions for manual
review. Inline links can share those destinations, and site-specific shortcodes
are unexpanded. The check does not establish all link text or URL equivalence.

The `--references` comparison times parse-only workloads with plain
definitions, pipes in all fields, and definition-like lines in quoted
code. Check the printed correctness flags before comparing timing.

File and stress timings use the median of five calls after warmup, with peak
Python allocations measured separately using tracemalloc. Footnote rendering
uses a pre-parsed tree. Definition parsing uses a Unicode document with a
leading emoji. Compare the same script and input on both revisions by setting
`PYTHONPATH` to each revision's `src` directory.

## Incremental HTML previews

From the repository root in the development environment, run

```bash
python -m benchmarks.preview_edits /path/to/content /path/to/other/content
```

Add `--profile commonmark` for strict parsing. Use the same paths for each
run. The script seeds sampling with each file path and takes up to 16
positions surrounded by letters in every Markdown body of at least 20,000
characters. It checks source, AST and full HTML against a fresh parse for
each substitution. It times the first random edit, first eligible fence
edit and first eligible paragraph edit per document. These groups overlap.
The fallback group contains only first random edits that rebuilt the
preview. A paragraph update replaces the paragraph in the immutable tree
and retains the preview's private region index. A fence update reuses the
entire tree.

Both paths construct the new source and return complete HTML. The baseline
uses `parse_incremental` and `render`. The candidate calls `Preview.edit`
with a warm snapshot. Initial parsing, initial rendering and UI work are
excluded. Each pair alternates order over four samples per method. The
median ratio summarizes per-document speedups. The aggregate ratio divides
summed baseline times by summed preview times.

## Quick Comparison

```bash
python benchmarks/benchmark_vs_mistune.py
```

## With pytest-benchmark

```bash
# Install benchmark dependencies
pip install pytest-benchmark mistune markdown-it-py

# Run all benchmarks
pytest benchmarks/benchmark_vs_mistune.py benchmarks/benchmark_incremental.py benchmarks/benchmark_directives.py benchmarks/benchmark_pipelines.py benchmarks/benchmark_scaling.py benchmarks/benchmark_phase_breakdown.py benchmarks/benchmark_excerpt.py -v --benchmark-only --benchmark-group-by=group

# CI: run key benchmarks and check thresholds
pytest benchmarks/benchmark_scaling.py benchmarks/benchmark_phase_breakdown.py benchmarks/benchmark_excerpt.py -v --benchmark-only --benchmark-json=benchmarks/ci_results.json -q && python benchmarks/check_thresholds.py
```

## Benchmark Groups

| Group | What it measures |
|-------|------------------|
| `parse-corpus` | 652 CommonMark examples (parse+render) |
| `parse-large-doc` | ~100KB document with tables |
| `parse-real-world` | Real-world document patterns |
| `parse-plugins` | Plugin-heavy doc (tables, math, footnotes, etc.) |
| `parse-directives` | Directive-heavy doc (admonition, tabs, dropdown) |
| `parse-preserves-raw` | list-table directives (preserves_raw_content path) |
| `parse-scaling` | Parse time vs doc size (10KB, 100KB, 500KB) |
| `phase-breakdown` | Parse-only vs render-only vs full pipeline |
| `parse-scaling-list-table` | Parse time for list-table directives (preserves_raw_content path) |
| `excerpt` | extract_excerpt on code-heavy and CommonMark corpus |
| `parse-only` | Parse to AST only (no render) |
| `render-only` | Render pre-parsed AST to HTML |
| `render-llm` | Render AST to LLM-friendly plain text |
| `parse-frontmatter` | YAML frontmatter parsing |
| `parse-sanitize-render-llm` | Full RAG pipeline (parse → sanitize → render_llm) |
| `parse-incremental` | Incremental re-parse vs full parse |

## Methodology

### Corpus

- **CommonMark Spec**: 652 examples from CommonMark 0.31.2
- **Large Document**: ~100KB generated markdown with varied syntax
- **Real-world**: Collection of common markdown patterns
- **Plugin-heavy**: Document with tables, math, footnotes, strikethrough, task lists
- **Directive-heavy**: Many admonition, tab-set, dropdown directives (~4KB)
- **Preserves-raw**: list-table directives (preserves_raw_content path)
- **Frontmatter**: Documents with YAML frontmatter
- **Scaling**: 10KB, 100KB, 500KB documents for O(n) validation

### Parsers Compared

| Parser | Notes |
|--------|-------|
| Patitas | This library — typed AST, ReDoS-proof |
| mistune | Fast, popular |
| markdown-it-py | CommonMark compliant, crashes under free-threading |

## Results

Run benchmarks to generate current results:

```bash
python benchmarks/benchmark_vs_mistune.py
```

Typical output (results vary by environment):

```
RESULTS: Parse 652 CommonMark examples
============================================================
Patitas                 ~21ms  (1.00x)
markdown-it-py          ~22ms  (1.02x)
mistune              not installed
```

Comparator packages are optional. If `mistune` or `markdown-it-py` is not
installed, the quick runner reports that package as skipped instead of failing.

**Incremental parsing** — the bundled benchmark checks the full tree for a
one-character replacement in a block quote before timing it. Edits that move
later nodes or require a full parse have different costs.

## Why Patitas Prioritizes Safety

1. **Hand-written lexer**: O(n) guaranteed — no regex backtracking
2. **Zero-copy code blocks**: AST stores offsets, not content copies
3. **StringBuilder pattern**: O(n) string building vs concatenation
4. **Immutable AST**: No defensive copying, safe to share
5. **Incremental re-parse**: reuse unaffected blocks for isolated text edits

## Reproducibility

All benchmarks run on:
- Python 3.14+
- 10 iterations minimum, median reported
- Warmup runs excluded

To reproduce:
```bash
git clone https://github.com/lbliii/patitas
cd patitas
uv sync --group dev
uv pip install mistune markdown-it-py
python benchmarks/benchmark_vs_mistune.py
```

---
title: Export to CommonMark
description: Leave Patitas with portable Markdown files and an explicit list of unresolved content.
weight: 60
---

# Export to CommonMark

Use the experimental command from a checkout containing the exporter. The output
is UTF-8 Markdown. It needs no Patitas or Furatena installation to read.

```sh
uv run python -m patitas.export examples/directives/portable.md
uv run python -m patitas.export site/content -o portable --base-path /patitas
```

Pass a single Markdown file or `-` for standard input to write to standard output.
Use `-o path` to create a new file. For a directory, choose a new destination
outside the source. The command refuses to overwrite existing files. Use
`--strict` to stop before writing if there are conversion warnings. Warnings go
to standard error with the document name and source line. Exit status 1 means
strict mode rejected the conversion. Invalid input and I/O errors exit with 2.

## Portable Markdown

The experimental [Portable Markdown](https://portablemarkdown.com/) exporter
requires a version newer than 0.5.0. Try it from a checkout of
[Patitas on GitHub](https://github.com/lbliii/patitas).
The same directive translation and snapshot rules apply. Each Markdown file
becomes a separate PMD 0.1 document with metadata and a normalized body.

```sh
uv run python -m patitas.export examples/directives/portable.md --format pmd -o guide.pmd
```

Use `--font PATH` to embed a TrueType font you can redistribute. The reference
viewer needs a font covering the document text. One face is used for all
styles. The output has no recorded page layout.

Use `--base-url` with an absolute page URL (or a directory URL ending in
`/` for source trees) to resolve relative links. Unresolved links become
text and images become links or alt text. The exporter never reads image
paths. Review warnings before sharing. PMD-specific line numbers refer to
the normalized Markdown. Use `--strict` to reject lossy conversions.

## Export contract

The promise is readable content in source order. Keep the original for editing.
The exporter recognizes Patitas syntax inspired by MyST Markdown. It does not
run plugins or assume that the destination supports any extensions.

### Built-in syntax

| Kind | Names | Portable Markdown | What changes |
| --- | --- | --- | --- |
| Directive | `note`, `tip`, `warning`, `danger`, `error`, `info`, `example`, `success`, `caution`, `seealso` | Block quote with bold type, title and body | No theme colors or icons |
| Directive | `container`, `div` | Opening title as a bold label, then the contents | No wrapper or CSS behavior |
| Directive | `tabs`, `tab-set`, `tab`, `tab-item` | Labels, badges, descriptions and all panels in order | No selection or synchronization |
| Directive | `dropdown`, `details` | Label, badge, description and expanded body | No collapse state |
| Role | `ref`, `doc` | Link with its label and destination | Check destination heading IDs with the new publisher |
| Role | `kbd`, `math`, `abbr` | Inline code including any abbreviation expansion | No keycaps, typesetting or tooltips |
| Role | `sub`, `sup` | Underscore or caret followed by inline code | Baseline text instead of vertical positioning |
| Role | `icon` | The word “icon” followed by its name in inline code | No SVG lookup |
| Plugin | `autolinks` | Bare URLs stay in source | No automatic link creation for bare URLs |
| Plugin | `footnotes` | Markers and definitions remain visible as text | No numbering or backlinks |
| Plugin | `math`, `strikethrough` | Keep the delimiters and content | No math layout or strike styling |
| Plugin | `table`, `task_lists` | Pipe rows and text checkboxes | No table layout or interactive controls |

For example, a CommonMark reader can interpret `[^a]: Paris` as a link
definition and hide “Paris”. The exporter escapes the opening bracket of a
recognized footnote definition so the reader can see it. A caret-prefixed
reference definition with the same spelling is treated as a Patitas footnote.
Use a different reference label for ordinary links.

### Additional documentation syntax

| Source | Portable form | What changes |
| --- | --- | --- |
| Front matter | Title, changelog, bio, profile and button links | Publishing metadata stays in the original |
| `important`, `admonition` and legacy callouts | Labeled block quote | No theme styling |
| `cards`, `card` | Links with descriptions, badges and body text | No grid, icons or column settings |
| `steps`, `step` | Numbered labels and full bodies | No progress tracking |
| `code-tabs` | All code fences, info strings and available title labels | No tab switching |
| `checklist`, `list-table` | Text checkboxes or nested lists of rows and cells | No progress indicator or header styling |
| `since`, `changed`, `deprecated` | Labeled paragraphs with versions | No status styling |
| Fenced Mermaid diagrams and examples | Original source and language | Rendering requires separate tooling |
| Wiki links and `code` roles | Ordinary links and inline code | No wiki navigation |
| Authored `related` lists | Visible list with links | No automatic updates |
| Generated collections, includes, glossary blocks and terms | Trusted static Markdown when supplied | Refresh snapshots after changes |

Unsupported blocks and options stay visible as fenced source. Unresolved
roles keep their spelling. Both produce located warnings and block strict
output. Malformed directive nesting, duplicate options and invalid snapshot
files are fatal in both modes. The command never executes templates or fetches
resources.

## Content in front matter

A page title becomes a heading unless the body already starts with that heading.
An otherwise empty body can use the page description. The exporter also reads
the following YAML fields in source order.

- Lists under `added`, `changed`, `deprecated`, `removed`, `fixed` and `security`
  become sections with bullets. Inline Markdown stays readable.
- `bio` becomes prose. `social` and `resume` mappings become labeled lists with
  related records grouped together. Handles stay as written.
- `cta_buttons` entries with `text` and `url` become links.

Publishing settings such as tags, menus, cascades and search keywords stay in
the source. Other custom lists and mappings trigger a warning without copying
their values into the output. Review those fields in the original before moving.
Use `--strict` to catch unsupported structures before any files are written.

## Moving a whole project

Export the content root together so the command can turn known page paths into
relative links to actual Markdown files. For a site under `/patitas`, the
`--base-path /patitas` option strips that prefix when matching rooted URLs.
The exporter matches the page path and keeps the query string and fragment.
For example, `/patitas/setup/?mode=quick#install` in a root guide becomes
`setup.md?mode=quick#install` when the tree contains `setup.md`.
This also works for angle-bracket destinations, reference definitions and
balanced parentheses in a URL. Quoted code fences and inline code keep their
literal examples, even when they contain link syntax.

File-relative matches take priority. If a relative URL ends in a slash and has
no match, the exporter also tries the published page directory. For example,
`../../concepts/http3/#dynamic-table` in `docs/tutorials/client.md` can resolve
from `docs/tutorials/client/` and become `../concepts/http3.md#dynamic-table`.
This fallback requires one matching file in the tree. An ambiguous route stays
unchanged with a warning. Index files already represent their directory.

A bare wiki link such as `[[examples/demo]]` can match `docs/examples/demo.md`.
A rooted Markdown representation such as `/docs.md` can match `docs/_index.md`.
Exact files take precedence. Ambiguous fallback targets keep a warning.

Check heading anchors, external URLs, template-generated links and paths to
generated pages with your new publisher. Copy images and other assets separately.

This is a source migration. A tree includes all regular `.md` files, **including
drafts and private material**. Keep the output private until you review it.
Raw HTML and existing links are preserved. Use your destination's normal
sanitization policy for untrusted input.

### Convert a README and internal guides in a Git checkout

Contributor docs often point to a license, Makefile, source directory, or
example project. To keep those links working in the same repository layout,
run the checkout helper from Patitas with a trusted local Git repository.

```sh
uv run python scripts/export_repository.py ../project --strict -o ../review
```

The helper reads the current tracked `README.md` and `docs/**/*.md`. It
preserves ordinary relative links to tracked files and directories that still
exist, including queries and fragments. It skips symlinks and untracked paths.
It checks the target path only. Review anchors separately.

The new directory contains only the converted documents. Compare them with
the originals at the same paths in the checkout. Other repository files are
still required to follow those links. Use the directory export above for
a self-contained set of Markdown pages.

## Resolve dynamic content

A generated list of related articles requires information outside the document.
Export without `--strict` first to locate those blocks. Provide trusted, already
resolved CommonMark with `--resolutions snapshots.json` when you know the result.

```json
{
  "guide.md": {
    ":::{related}\n:::": "- [Install](install.md)"
  }
}
```

The outer key is the relative path within the tree, or the input filename for
a single file. The inner key is the exact original block with LF line endings,
excluding the last newline. A changed block no longer matches. Snapshot values
are inserted verbatim without recursive expansion. Identical blocks on the same
page share one value. Duplicate JSON keys at either level are errors, even when
the values agree. Review destinations and refresh snapshots when the catalog
changes. Keep the original sources for editing or re-export.

### Run the cross-repository export check

From a Patitas checkout with Git, uv and network access, run the same check
as the Portable Markdown workflow.

```sh
uv run --python 3.14t --group dev python scripts/check_stack_exports.py
```

The check combines this Patitas checkout with the nine public revisions in
`scripts/export_repositories.json`. To test a Furatena change, append
`--furatena ../furatena`. That option uses the checkout’s committed HEAD.
When updating the publisher pin, also update the provider test checkout in
`.github/workflows/portable-markdown.yml`. Review the revisions before
running them. The job installs Furatena’s locked dependencies, including
the optional legacy assets for an existing logo, and reads the configured
Python documentation inventory.

The job exports tracked READMEs, internal guides and site content in temporary
directories. It checks source coverage, fenced code, snapshot freshness and
hosted Markdown. Chirp, Kida, Pounce and Furatena also exercise fresh static
builds. Furatena’s bundled Chirp content gets its own build. Each pair of builds
must agree on the export manifest and produce byte-identical offline bundles.
The workflow uploads no generated docs. A pin change brings new downstream
content into the check.

### Check a Furatena export in one pass

Use the checkout helper with the Patitas development dependencies and the matching
Furatena checkout on the Python path. Run both tools with the same interpreter,
installed packages and checkout revisions. When the site links to generated
files, provide its trusted local application alongside the original build.
For reproducible checkouts, choose one Unix timestamp for the release and
keep `SOURCE_DATE_EPOCH` set to that value in both commands.

```sh
export PYTHONPATH="$PWD/src:${PYTHONPATH:-}"
export SOURCE_DATE_EPOCH=1700000000
fura --app-root site export --fresh --base-path /manual --base-url https://example.org/manual
python scripts/export_furatena.py site/content --mount manual --edition current \
  --base-path /manual --app-root site --public site/public --snapshots snapshots -o review
```

The helper regenerates snapshots in memory. Omit `--snapshots` to use the fresh
values directly. Supply it to require a byte-for-byte match with a reviewed
bundle, including the mount, edition and source digest. Pass the same
`--glossary` used when preparing the bundle. The helper checks for source
changes again before writing. Any warning blocks the whole export.

A second Markdown reader finds links in the converted pages. The helper checks
heading fragments against Furatena’s Markdown IDs and, with `--public`, the
actual HTML IDs too. Generated files and mounted assets must match the byte
count and SHA-256 fingerprint in the trusted static export manifest. JSON must
parse. If the manifest predates content hashes, rebuild with `fura export --fresh`.
Use the original output for the selected edition, before any hosting rewrites.
Hashes catch changed bytes, including same-size substitutions. With `--public`,
`--app-root` is required. The helper checks the selected mount against the
Markdown source and recomputes Furatena’s fingerprints for local content,
autodoc inputs, configuration, theme, inventory caches, dependency files,
renderer packages and build options. An internally consistent older build
fails when those inputs differ. A missing fingerprint also blocks output.

This check supports standard local filesystem apps built with a fresh,
non-incremental export. Cached, managed and remote builds need a different
source of trust. Keep the application and manifest trusted. An old checkout
paired with its own old build still matches, and the fingerprints do not
authenticate the publisher. The snapshot-only workflow needs neither flag.

### Bundle generated files for offline reading

Pass `--bundle` to copy the verified files that the exported pages link to.
The default keeps the published URLs.

```sh
python scripts/export_furatena.py site/content --mount manual --edition current \
  --base-path /manual --app-root site --public site/public --bundle -o offline
```

Move the whole output directory together. For example, a link from
`docs/setup.md` to `/manual/catalog.json?view=all#pages` now opens
`../_furatena/catalog.json?view=all#pages`. The query and fragment remain in
the link. The file contains the static response, with no server to run a query.

The helper reserves `_furatena/` for generated files. Its `index.md` links to
each local copy, including the mount indexes listed in `llms.txt`. Copied
payloads keep their exact bytes, so URLs inside JSON, inventory and text files
still refer to the publisher. External sites and unrelated assets are outside
the bundle. No network access is needed for the conversion.

When the directory exists, verify the copies after moving them on macOS with
`cd offline/_furatena && shasum -a 256 -c SHA256SUMS`. On Linux use
`sha256sum -c SHA256SUMS` in that directory. Review the output privately.
The tree still includes nonpublic source pages, and generated catalogs can
contain content from other public mounts.

### Generate snapshots from a local Furatena mount

The checkout helper reads one trusted Markdown content root for one edition.
Use a Python environment with Furatena installed and point it at this checkout's
`src`. Supply the matching glossary explicitly when the mount uses one.

```sh
export PYTHONPATH="$PWD/src"
python scripts/export_snapshots.py site/content --mount manual --edition current \
  --glossary site/data/glossary.yaml -o snapshots
python scripts/export_snapshots.py site/content --mount manual --edition current \
  --glossary site/data/glossary.yaml --check snapshots &&
python -m patitas.export site/content --resolutions snapshots/resolutions.json \
  --strict -o portable
```

The helper selects public sources in the mount and edition. Use a separate root
for each edition. Untagged pages belong to the selected root. It generates
related links from Furatena's pre-render backlinks. If the list is empty,
authored cards linking to the page can supply the missing backlinks. Direct
child cards are ordered by weight and title. Glossary blocks filter definitions
by tag. Inline `{gterm}` and `{term}` roles require a unique public definition.
The snapshot keeps the definition inline unless the page already includes it in
a glossary. Unresolved terms remain visible with a warning. Child cards
respect `include` and `fields`. The helper never opens a directive-supplied
path. Includes and custom collections still require trusted manual snapshots.

Inspect `manifest.json` for scope, input digest and empty or unsupported
selections. Use `--strict` on the helper to reject those selections before
writing. Otherwise they stay unresolved for the exporter to flag. Always run
`--check` before reusing a bundle. It recomputes both files, including changes
to linked pages, visibility and glossary data. The standalone exporter checks
only the document path and exact block text. It still exports **all** input
files, including nonpublic ones. Review the destination before sharing.

### Include generated Python reference pages

When a trusted local project has `site/config/autodoc.yaml` and `site/content`,
stage the Markdown tree with its Python API pages before generating snapshots.
Run the helper in the Furatena environment with this checkout on `PYTHONPATH`.
Use a fresh destination and regenerate after source or configuration changes.

```sh
python scripts/stage_autodoc.py site -o staged
python scripts/export_snapshots.py staged --mount manual --edition current -o snapshots
python scripts/export_snapshots.py staged --mount manual --edition current --check snapshots &&
python -m patitas.export staged --strict --resolutions snapshots/resolutions.json -o portable
```

The staging helper keeps an authored API section index, rejects competing module
routes and omits underscore-prefixed module paths. It requires public Python
autodoc settings. Only run it on a trusted checkout. Staging also copies draft
Markdown sources, so keep the intermediate tree private.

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

## What survives

| Source | Portable form |
| --- | --- |
| Front matter | Title, changelog sections, bios, profiles and button links become ordinary Markdown. |
| Notes, warnings and tips | Labeled block quotes |
| Linked cards | Links with descriptions, badges and any extra body text |
| Steps | Numbered labels followed by the full step content |
| Tabs, code tabs and dropdowns | All choices visible in document order, including titles and code |
| Containers and checklists | Contents and ordinary list items with text checkboxes |
| Since, changed and deprecated blocks | Labeled paragraphs with their version |
| List tables | Nested lists retaining each row and its cells |
| Mermaid and code examples | Source fences, including the original language and code |
| Wiki links and doc or ref roles | Markdown links, with fragments retained |
| Keyboard, code and math roles | Inline code |
| Custom blocks, includes and generated collections | Literal fenced source and a warning unless a snapshot is supplied |

The command drops visual options such as column counts, icons, colors, and
synchronized tabs. Pipe tables remain readable source text in CommonMark.
It does not emulate a browser, execute templates, or fetch external resources.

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
are inserted verbatim, so review their destinations and refresh them when the
catalog changes. Keep the original sources for editing or re-export.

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

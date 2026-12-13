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
| Front matter | The title becomes a heading unless already present. Publishing metadata stays in the original file. |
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

## Moving a whole project

Export the content root together so the command can turn known page paths into
relative links to actual Markdown files. For a site under `/patitas`, the
`--base-path /patitas` option strips that prefix when matching rooted URLs.
Check heading anchors, external URLs, complex link destinations and paths to
generated pages with your new publisher. Copy images and other assets separately.

This is a source migration. A tree includes all regular `.md` files, **including
drafts and private material**. Keep the output private until you review it.
Raw HTML and existing links are preserved. Use your destination's normal
sanitization policy for untrusted input.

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

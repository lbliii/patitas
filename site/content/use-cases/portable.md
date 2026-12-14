---
title: Take your guide with you.
description: Turn a document into portable Markdown and review what changed before
  moving it to another host.
layout: page
type: doc
weight: 12
---

## Keep the source intact

With Patitas 0.5 or newer installed, start with an existing `guide.md`. Give the experimental exporter a fresh destination.

```bash
python -m patitas.export guide.md -o portable.md --strict
```

## Review what survived

Strict mode stops on unresolved content. Check the diagnostic before retrying. When the export succeeds, open the copy in a CommonMark reader and compare code fences, links, fragments and warning placement. Generated blocks can require fresh snapshots from the original site.

[Read the export contract](/docs/directives/export/) for the supported conversions.

## Export an editable document

For a `.pmd` file, try the experimental [Portable Markdown exporter](/docs/directives/export/#portable-markdown)
in a checkout of `main`. The 0.5.0 release only exports CommonMark. Embed a TrueType font for the reference viewer.

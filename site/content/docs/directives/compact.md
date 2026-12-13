---
title: Compact cards, steps and tabs
description: Use Markdown links and headings inside Patitas documentation blocks.
draft: false
weight: 25
type: doc
---

# Compact cards, steps and tabs

Choose the Patitas profile once for your guide. Existing callers of
`Markdown()` keep their current syntax. CommonMark treats the markers as ordinary text.

```python
from pathlib import Path
from patitas import Markdown

md = Markdown(profile="patitas")
source = Path("examples/directives/compact.md").read_text(encoding="utf-8")
doc = md.parse(source)
html = md.render(doc, source=source)
```

## Linked cards

```markdown
:::{cards}
:columns: 2

- [Install](./install/) {icon=rocket badge="Start here" description="Start in a new environment"}
  Pick a package manager.

- [API](./reference/?lang=en#parse)
  Explore the parser.
:::
```

Each bullet starts with an inline Markdown link. Its text becomes the title.
A continuation is the body. Nested lists stay inside that body. Use
`icon`, `badge` and `description` once each, in any order. A description
is a subtitle, equivalent to the explicit `:description:` option. Keep it
on the link line when converting a card. Indented prose stays in the body. Quote values containing spaces
and escape a double quote as `\"`. Attributes are local to the card title.
Elsewhere the same braces remain visible.

Use explicit `:::{card}` children for unlinked cards, long bodies or custom
options. Choose one style for each group. Card destinations can be relative,
fragments or links using HTTP, HTTPS, mailto or tel. The HTML uses
`data-icon`, `data-columns` and `data-gap` for a theme to interpret.

## Steps and tabs

~~~~markdown
::::{steps}
### Install

:::{warning}
Use the same environment throughout.
:::

### Check the installation

#### Expected version

```bash
python -c "import patitas; print(patitas.__version__)"
```
::::{/steps}
~~~~

Replace `steps` with `tabs` on both fences for panels. The first direct
ATX heading sets the level. A peer starts the next item. Deeper headings
remain document headings. Examples in code fences and headings inside
nested directives cannot start a new panel. The warning above belongs to
Install. Move it below the closing fence to address the entire procedure.

Group labels are plain text. Put links and anchors in the body. Use explicit
`step`, `tab` or `tab-item` children for per-item options. The `tab-set`
alias works with both styles. Keep synchronized code samples in
`code-tabs` with `title="..."` on every fence. Tab controls use the existing
tab renderer and require a host that supports its interaction model.

An ambiguous group or malformed attribute produces a located warning and
shows the source literally. A supplied directive registry replaces the
profile registry. Ordinary lists and headings outside a group are unchanged.

## Take the content with you

```bash
python -m patitas.export examples/directives/compact.md --strict
```

The exporter retains linked titles, descriptions, badge text, numbered step labels, all
tab bodies and literal code. Icons, layout and interaction are presentation.
Keep the original for editing. See [CommonMark export](../export/).

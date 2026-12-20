---
title: Find the sections in a guide.
description: Use typed heading nodes to check document structure before publishing
  a navigation menu.
layout: page
type: doc
weight: 10
---

## Inspect top-level blocks

```python
from patitas import Heading, extract_text, parse

doc = parse("# Handbook\n\n## Install\n\n## Run")
for block in doc.children:
    if isinstance(block, Heading):
        print("  " * (block.level - 1) + extract_text(block))
```

```text
Handbook
  Install
  Run
```

## Decide what belongs in navigation

This example only examines direct children. A visitor can walk deeper when headings inside containers belong in your outline. Try the [shell comment example](/docs/get-started/quickstart/) to see how a code fence affects the menu.

[Walk the syntax tree](/docs/extending/ast-processing/)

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
from patitas import parse
from patitas.nodes import Heading

doc = parse("# Handbook\n\n## Install\n\n## Run")
levels = [block.level for block in doc.children
          if isinstance(block, Heading)]
assert levels == [1, 2, 2]
```

## Decide what belongs in navigation

This example only examines direct children. A visitor can walk deeper when headings inside containers belong in your outline. Test a fenced code example that begins with `#` to confirm it stays out of the menu.

[Walk the syntax tree →](/docs/extending/ast-processing/)

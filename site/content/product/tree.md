---
title: Read structure before rendering.
description: Inspect a heading and render the same document without parsing it twice.
layout: page
type: doc
weight: 11
---

## Parse a document

```python
from patitas import parse, render

document = parse("# Release notes")
heading = document.children[0]
print(type(heading).__name__, heading.level)
print(render(document))
```

## Use the tree again

The first line reads `Heading 1`. Change the text to `## Release notes` and compare the level with the HTML heading tag. The tree is immutable. To produce a different document, use a [transformation](/docs/extending/ast-processing/).

[Meet the nodes →](/docs/reference/nodes/)

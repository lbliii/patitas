---
title: Read structure before rendering.
description: Read the heading level and label, then render the same document.
layout: page
type: doc
weight: 11
---

## Parse a document

```python
from patitas import Heading, extract_text, parse, render

source = "## **Install**"
document = parse(source)
heading = document.children[0]
if isinstance(heading, Heading):
    print(heading.level, extract_text(heading))
print(render(document, source=source), end="")
```

```text
2 Install
<h2 id="install"><strong>Install</strong></h2>
```

## Use the tree again

A menu gets a plain label. The page keeps the bold text. Remove the two
hash marks and the space, then rerun the example. The paragraph still
renders, but the heading check skips it.

The tree is immutable. [Transform a copy](/docs/extending/ast-processing/)
to change a heading level or [look up node fields](/docs/reference/nodes/).

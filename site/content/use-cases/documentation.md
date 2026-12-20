---
title: Build a set of linked cards.
description: Organize a guide with linked list items that stay legible in a Markdown
  review.
layout: page
type: doc
weight: 11
---

## Write the destinations first

```markdown
:::{cards}
- [Install](/docs/get-started/installation/)
  Choose your environment.
- [Quickstart](/docs/get-started/quickstart/)
  Build a menu from headings.
:::
```

## Check both views

Save the example as `guide.md`. Run this from the same directory to see the HTML.

```python
from pathlib import Path
from patitas import Markdown

source = Path("guide.md").read_text(encoding="utf-8")
print(Markdown(profile="patitas")(source))
```

Preview the guide on a host that supports these directives and serves the linked pages. Follow both links and check that each description appears with the correct card. For readers without directive support, prepare a [portable copy](/use-cases/portable/).

[Explore cards, steps and tabs](/docs/directives/compact/)

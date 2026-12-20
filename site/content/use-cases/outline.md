---
title: "Extract Markdown headings in Python with Patitas"
description: "Turn a Markdown document into a nested outline with typed heading nodes. See how links, inline code and fenced examples affect the result."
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

## Keep examples out of the menu

A line beginning with a hash in a shell example looks like a heading.
Parse the document first, then read only heading nodes. This example also
flags a jump from level one to level three.

```python
from patitas import Heading, extract_text, parse

source = "# [Setup](/setup/)\n\n~~~sh\n# Skip me\n~~~\n\n### Run `app`"
previous = 0
for block in parse(source).children:
    if isinstance(block, Heading):
        if block.level > previous + 1:
            print("Missing level", previous + 1)
        print(block.level, extract_text(block))
        previous = block.level
```

```text
1 Setup
Missing level 2
3 Run app
```

The link and inline code contribute readable text. The comment belongs
to the code block and never becomes a navigation entry.

## Decide what belongs in navigation

This example only examines direct children. A visitor can walk deeper when headings inside containers belong in your outline. Try the [shell comment example](/docs/get-started/quickstart/) to see how a code fence affects the menu.

[Walk the syntax tree](/docs/extending/ast-processing/)

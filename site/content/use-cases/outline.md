---
title: "Extract Markdown headings in Python with Patitas"
description: "Build an outline and extract a Markdown section in Python. Preserve links, code fences and subsections while ignoring headings inside code."
layout: page
type: doc
weight: 10
---

Suppose you publish a handbook and want to reuse its installation
instructions in a README. First build a menu of the real headings. Then
use those same headings to find the lines worth copying.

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

## Is Install a heading or a shell comment?

A line scanner can build a perfectly good menu from a plain list of
headings. Now fence `# Install` as a shell example, leaving the line
itself untouched. Should the menu still take someone there?

| Where the line appears | Scan for a leading hash | Read Patitas heading nodes |
|---|---|---|
| Between two paragraphs | Handbook, Install, Run | Handbook, Install, Run |
| Inside a shell fence | Handbook, Install, Run | Handbook, Run |

[Move Install across the fence](https://lbliii.github.io/lbliii/markdown-ast-explorer/#compare).
In the downloadable example, the only change to the input is a pair of
fence lines. Patitas groups the comment with the code. Your menu code
asks for a `Heading` and never needs its own rules for where a fence ends.

Other Markdown parsers can recognize fences too. The useful part here
is that the same typed blocks you inspect for the menu also give you
the [source section to copy](#extract-a-markdown-section-between-headings).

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

## Extract a Markdown section between headings

You want **Install** and everything under it, down to the line before
**Run**. Splitting on `## ` cuts the example in half because a shell
comment looks like the start of another section.

```
# Handbook
├── ## Install          ← start copying here
│   ├── shell example   ← keep the comment inside the fence
│   └── ### Linux       ← keep the whole subsection
└── ## Run              ← stop before this line
```

Use the parsed headings to find the boundaries. Copy the original lines
so the README keeps the link destination, whitespace and code fence.

```python
from patitas import Heading, extract_text, parse


def section(source: str, title: str) -> str:
    lines = source.splitlines(keepends=True)
    headings = [n for n in parse(source).children if isinstance(n, Heading)]
    for i, heading in enumerate(headings):
        if heading.level == 2 and extract_text(heading) == title:
            start = heading.location.lineno - 1
            for following in headings[i + 1:]:
                if following.level <= heading.level:
                    return "".join(lines[start:following.location.lineno - 1])
            return "".join(lines[start:])
    raise KeyError(title)


source = """# Handbook

## Install

~~~sh
## Use a fresh environment
python -m venv .venv
~~~

### Linux

See [activation steps](/linux/).

## Run
"""
print(section(source, "Install").rstrip())
```

```text
## Install

~~~sh
## Use a fresh environment
python -m venv .venv
~~~

### Linux

See [activation steps](/linux/).
```

The result starts at `## Install` and ends just after the Linux link.
The [fenced code block](https://spec.commonmark.org/0.31.2/#fenced-code-blocks)
stays intact. Heading line numbers start at one, so subtract one for
Python’s list indices.

This function takes the first matching level-two heading, including an
[underlined heading](https://spec.commonmark.org/0.31.2/#setext-headings).
It stops at the next level one or two, or at the end of the file.
A missing title raises `KeyError` so a renamed section can’t silently
leave the README empty.

[Move a hash line in and out of a code fence](https://lbliii.github.io/lbliii/markdown-ast-explorer/) and watch the heading count. Download the Python example to see the corresponding Patitas nodes. If you build many outlines, [compare parsing with one and two threads](https://lbliii.github.io/lbliii/python-free-threading/) on a fixed batch.

## Decide what belongs in navigation

This example only examines direct children. A visitor can walk deeper when headings inside containers belong in your outline. Try the [shell comment example](/docs/get-started/quickstart/) to see how a code fence affects the menu.

[Walk the syntax tree](/docs/extending/ast-processing/)

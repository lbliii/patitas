---
title: AST Nodes
description: Look up fields on headings, links, paragraphs, lists and code blocks.
draft: false
weight: 20
lang: en
type: doc
tags:
- reference
- ast
- nodes
keywords:
- ast
- nodes
- blocks
- inline
category: reference
icon: git-branch
---

# AST Nodes

`parse()` returns a `Document`. Its children form an abstract syntax tree
(AST). Each node is a frozen, slotted dataclass with a `location`.
Use `location.lineno` for the starting line and `location.source_file`
for the filename supplied to `parse()`.

```python
from patitas import Heading, extract_text, parse

doc = parse("## **Install**", source_file="guide.md")
heading = doc.children[0]
if isinstance(heading, Heading):
    print(heading.level, extract_text(heading), heading.location.lineno)
```

```text
2 Install 1
```

## Block Nodes

### Document

`children` is a tuple of top-level blocks. Use a [visitor](../../extending/ast-processing/)
to reach blocks inside lists, quotes and directives.

### Heading

`level` runs from 1 to 6. `style` is `atx` or `setext`. `children` contains
inline nodes. `explicit_id` records a supplied ID. The renderer generates
automatic IDs separately.

### Paragraph

`children` holds inline nodes in reading order.

### List

`items` is a tuple of `ListItem` nodes. `ordered` distinguishes numbered
lists from bullets. `start` gives the starting number and `tight` controls
paragraph wrappers.

### ListItem

`children` holds blocks. `checked` is `True` or `False` for a task and
`None` for an ordinary item.

### BlockQuote

`children` holds the quoted blocks, including any nested quotes.

### CodeBlock

Use `FencedCode` for a fence and `IndentedCode` for an indented block.
Read `IndentedCode.code` directly. For a fence, `info` holds the optional
language hint. Call `get_code(source)` with the original Markdown to account
for offsets, indentation and nested content.

```python
from patitas import FencedCode, parse

source = "```sh\npython -V\n```"
block = parse(source).children[0]
if isinstance(block, FencedCode):
    assert block.info == "sh"
    assert block.get_code(source) == "python -V\n"
```

### ThematicBreak

A horizontal rule has a location and no children.

### HtmlBlock

`html` contains raw HTML. [Filter untrusted input](../api/#sanitize)
before rendering it for the web.

## Inline Nodes

### Text

`content` is the text of this run. For a label spanning several runs,
use [extract_text](../api/#extract_text) on the parent.

### Emphasis

`children` holds the inline nodes inside emphasis markers.

### Strong

`children` holds the inline nodes inside strong emphasis markers.

### Code

`CodeSpan.code` contains the inline code.

### Link

`url` is the destination. `title` is optional. `children` holds the link label.

### Image

`url` is the image source, `alt` is its text alternative and `title` is optional.

### SoftBreak

A line ending within a paragraph.

### HardBreak

`LineBreak` represents a forced line break, such as two trailing spaces followed by a newline.

### HtmlInline

`html` holds a raw HTML fragment.

## Type Aliases

`Block` and `Inline` are unions in `patitas.nodes`. They also cover extensions
such as `Directive`, `Table`, `MathBlock` and `FootnoteDef` for blocks, and
`Role`, `Strikethrough`, `Math` and `FootnoteRef` for inline content.
See the [full node reference](https://lbliii.github.io/patitas/api/patitas/nodes/) for constructors and fields.

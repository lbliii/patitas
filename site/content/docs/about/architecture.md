---
title: "How Patitas turns Markdown into HTML"
description: "Trace Markdown through the lexer, parser and renderer to locate where a document changes structure."
draft: false
weight: 10
lang: en
type: doc
tags:
- architecture
- design
keywords:
- lexer
- parser
- renderer
- ast
category: explanation
icon: cpu
nav_title: "Architecture"
---

# How Patitas turns Markdown into HTML

Follow a heading from the first `#` in the source to the link target in the rendered page.

## Overview

```mermaid
flowchart LR
    A[Source Text] --> B[Lexer]
    B --> C[Tokens]
    C --> D[Parser]
    D --> E[AST]
    E --> F[Renderer]
    F --> G[HTML]
```

## Lexer

The lexer scans the source and emits tokens with source locations. You can
inspect them directly when diagnosing how a line was recognized.

```python
from patitas import Lexer

source = "# Release notes"
for token in Lexer(source).tokenize():
    print(token.type.name, repr(token.value))
```

```text
ATX_HEADING '# Release notes'
EOF ''
```

## Parser

Use `parse()` to run the lexer and parser together. The parser identifies
blocks such as headings, paragraphs and lists, then parses inline content
such as emphasis and links within them.

```python
from patitas import parse

doc = parse(source)
```

## AST

The abstract syntax tree (AST) represents each block as a typed node.
A heading stores its level separately from the inline content of its label.
Nodes are frozen, slotted dataclasses with tuples of children. A
[transformation](/docs/extending/ast-processing/) can build a new tree
while other readers continue to use the original.

```python
from patitas import Heading, extract_text

heading = doc.children[0]
assert isinstance(heading, Heading)
assert heading.level == 1
assert extract_text(heading) == "Release notes"
```

## Renderer

The HTML renderer visits the tree. With the default configuration it
generates an ID from the heading text.

```python
from patitas import render

assert render(doc, source=source) == '<h1 id="release-notes">Release notes</h1>\n'
```

For untrusted input, [sanitize the tree](/docs/get-started/quickstart/)
before rendering. The lexer avoids regex backtracking, but some inputs
still require [resource limits](https://github.com/lbliii/patitas/blob/main/docs/security.md#known-limitations).

## Extension Points

### Highlighter Protocol

A highlighter receives the contents of a code block and its language.
Install `'patitas[syntax]'` to use Rosettes.

### IconResolver Protocol

An icon resolver lets a host application supply the icons for a document
without putting its icon library in the parser.

### DirectiveHandler Protocol

A directive handler gives a named block its own parsing and rendering rules.
The [custom directive guide](/docs/extending/custom-directives/) walks through
registering a handler.

---
title: Get Started
description: Install Patitas and parse your first Markdown document with a Python Markdown parser built for typed AST workflows
draft: false
weight: 10
lang: en
type: doc
tags:
- onboarding
- quickstart
keywords:
- getting started
- installation
- quickstart
- python markdown parser
- commonmark parser
- typed ast
category: onboarding
cascade:
  type: doc
icon: arrow-clockwise
---

# Get Started

## Install

Patitas runs on Python 3.14 and later, including free-threaded builds.

```bash
python -m pip install patitas
```

See [[docs/get-started/installation|installation]] for uv, source installs and syntax highlighting.

## Parse Markdown

Use `parse()` when you want to inspect the document before rendering it.
A heading has a level and inline children. `extract_text()` gives you a plain
label for a menu, while `render()` keeps the emphasis in the HTML.

```python
from patitas import Heading, extract_text, parse, render

source = "# Hello **World**"
doc = parse(source)
heading = doc.children[0]
if isinstance(heading, Heading):
    print(heading.level, extract_text(heading))
print(render(doc, source=source), end="")
```

```text
1 Hello World
<h1 id="hello-world">Hello <strong>World</strong></h1>
```

## All-in-One

If you only need HTML, call `Markdown()`. The default renderer generates
heading IDs. The CommonMark profile leaves them out.

```python
from patitas import Markdown

source = "# Hello **World**"
assert Markdown()(source) == '<h1 id="hello-world">Hello <strong>World</strong></h1>\n'
assert Markdown(profile="commonmark")(source) == "<h1>Hello <strong>World</strong></h1>\n"
```

Both preserve raw HTML. For user submissions, follow the
[sanitization example in the quickstart](/docs/get-started/quickstart/) before displaying the result.

## What's Next?

:::{cards}
:columns: 1-2-3
:gap: medium

:::{card} Quickstart
:icon: zap
:link: ./quickstart
:description: Build an outline from a document
:badge: Start Here
Parse, render, and explore the AST.
:::{/card}

:::{card} Syntax Guide
:icon: code
:link: ../syntax/
:description: Markdown syntax reference
Learn inline, blocks, links, and code.
:::{/card}

:::{card} Directives
:icon: layers
:link: ../directives/
:description: MyST-style extensions
Add admonitions, tabs, and dropdowns.
:::{/card}

:::{card} Examples
:icon: play
:link: ./examples
:description: Runnable examples in the repo
Basic, AST, directives, incremental, LLM safety, and more.
:::{/card}

:::{/cards}

## Quick Links

- [[docs/get-started/examples|Examples]] — Runnable examples in `examples/`
- [[docs/reference/api|API Reference]] — parse, render, Markdown class
- [[docs/syntax/inline|Inline Syntax]] — emphasis, links, code
- [[docs/about/architecture|Architecture]] — lexer, parser, renderer

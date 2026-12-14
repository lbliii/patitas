---
title: Quickstart
description: Parse your first Markdown document in 2 minutes
draft: false
weight: 20
lang: en
type: doc
tags:
- quickstart
- tutorial
keywords:
- quickstart
- getting started
- tutorial
category: onboarding
icon: zap
---

# Quickstart

Build a menu for a release page. The page includes a shell example with a
comment that looks like a Markdown heading. Only the two real headings belong
in the menu.

## Prerequisites

[Install Patitas](../installation/) and run the following examples in order
in the same Python session.

## Step 1: Parse Markdown

```python
from patitas import Heading, extract_text, parse, render

source = (
    "# Release notes\n\n"
    "```sh\n# a comment\n```\n\n"
    "## Install"
)
doc = parse(source)
```

## Step 2: Explore the AST

`doc.children` contains the top-level blocks of the abstract syntax tree
(AST). Choose the `Heading` nodes and read their levels and text.

```python
for block in doc.children:
    if isinstance(block, Heading):
        print(block.level, extract_text(block))
```

```text
1 Release notes
2 Install
```

The shell comment belongs to the code block. To include headings inside
containers such as quotes, [walk the tree](../../extending/ast-processing/).

## Step 3: Render to HTML

Pass the same tree and its original source to the renderer.

```python
print(render(doc, source=source), end="")
```

```html
<h1 id="release-notes">Release notes</h1>
<pre><code class="language-sh"># a comment
</code></pre>
<h2 id="install">Install</h2>
```

The heading IDs give the menu two link targets, `#release-notes` and `#install`.

## Step 4: Sanitize Untrusted Input

By default, rendering preserves raw HTML and URLs. For submissions from readers,
apply the `web_safe` policy to remove raw HTML and filter URL schemes.

```python
from patitas import sanitize
from patitas.sanitize import web_safe

comment = "<script>alert(1)</script>\n\n**Welcome**"
clean = sanitize(parse(comment), policy=web_safe)
assert render(clean, source=comment) == "<p><strong>Welcome</strong></p>\n"
```

Set input size limits and timeouts before parsing. The
[security guide](https://github.com/lbliii/patitas/blob/main/docs/security.md#known-limitations)
explains which inputs can take excessive time or exhaust the stack.

## Step 5: All-in-One

For a page that only needs HTML, `Markdown()` combines parsing and rendering.

```python
from patitas import Markdown

md = Markdown()
assert md(source) == render(doc, source=source)
```

## Next Steps

- [[docs/syntax/|Syntax Guide]] — Learn all Markdown syntax
- [[docs/reference/api|API Reference]] — Full API documentation
- [[docs/about/architecture|Architecture]] — How the parser works

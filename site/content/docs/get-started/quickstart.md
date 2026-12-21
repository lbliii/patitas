---
title: "Build a Markdown heading menu with Patitas"
description: "Parse release notes into a menu that includes real headings and ignores comments inside fenced code."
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
nav_title: "Quickstart"
---

# Build a Markdown heading menu with Patitas

The release notes now include a shell command. How do you keep the comment
`# a comment` out of the menu? Ask Patitas for headings.

## Prerequisites

[Install Patitas](../installation/) and run the following examples in order
in the same Python session.

If you only need HTML, [render a page in one call](/docs/get-started/).

## Step 1: Parse Markdown

Keep the Markdown string alongside the parsed document. The renderer can
read code directly from that string.

```python
from patitas import Heading, extract_text, parse, render

source = (
    "# Release notes\n\n"
    "```sh\n# a comment\npython -V\n```\n\n"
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

Replace `## Install` with `Install` and rerun the first two steps. The menu
now lists only `Release notes`. Restore the heading and rerun step 1 before continuing.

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
python -V
</code></pre>
<h2 id="install">Install</h2>
```

The heading IDs give the menu two link targets, `#release-notes` and `#install`.

## Step 4: Sanitize Untrusted Input

By default, rendering preserves raw HTML and URLs. For submissions from readers,
apply `web_safe` to the tree before rendering. It removes raw HTML nodes and
filters URL schemes. Changing the Markdown profile does neither.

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

- [Collect headings inside quotes](/docs/extending/ast-processing/#collect-all-headings).
- [Look up node fields](/docs/reference/nodes/) or [parser settings](/docs/reference/api/#syntax-profiles).
- [Run an example from the repository](../examples/).

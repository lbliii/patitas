---
title: "Render Markdown as HTML in Python with Patitas"
description: Compare the HTML from Patitas and its CommonMark profile. See why a Markdown heading can lose its linkable ID.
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
nav_title: "Get Started"
---

If you need a link to a heading, the default `Markdown()` renderer adds an ID. The CommonMark profile omits that ID. Compare the two outputs below using the same `## Install` heading.

## Install

Use Python 3.14 or later. In a terminal, run

```bash
python -m pip install patitas
```

For uv, a source checkout or syntax highlighting, see [Installation](./installation/).

## Parse Markdown

Start `python` in the same environment. Paste the Python examples in order.
The two newlines leave a blank line between the title and the paragraph.

```python
from patitas import Markdown

md = Markdown()
source = "# Release notes\n\nInstall"
print(md(source), end="")
```

```html
<h1 id="release-notes">Release notes</h1>
<p>Install</p>
```

Add `##` and a space before `Install` and run it again.

```python
source = "# Release notes\n\n## Install"
print(md(source), end="")
```

```html
<h1 id="release-notes">Release notes</h1>
<h2 id="install">Install</h2>
```

The paragraph becomes a heading. Readers can now link straight to `#install`.

## All-in-One

`Markdown()` parses and renders in one call. For [CommonMark 0.31.2](/product/profiles/)
without automatic heading IDs, change the profile.

```python
plain = Markdown(profile="commonmark")
print(plain("## Install"), end="")
```

```html
<h2>Install</h2>
```

Both preserve raw HTML and URLs. [Sanitize user submissions](./quickstart/#step-4-sanitize-untrusted-input)
before rendering them for the web.

## What's Next?

[Build a menu](./quickstart/) from the same release notes. See why a line
starting with `#` inside a code sample stays out of the menu.

## Quick Links

[Runnable examples](./examples/) · [Markdown syntax](/docs/syntax/) · [Directives](/docs/directives/) · [Python API](/docs/reference/api/) · [Architecture](/docs/about/architecture/)

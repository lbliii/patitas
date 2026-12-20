---
title: Choose a Markdown profile.
description: Compare default heading IDs, strict CommonMark and compact documentation syntax.
layout: page
type: doc
weight: 10
---

## Try the same heading twice

```python
from patitas import Markdown

plain = Markdown(profile="commonmark")
guide = Markdown(profile="patitas")
print(plain("## Install"), end="")
print(guide("## Install"), end="")
```

```html
<h2>Install</h2>
<h2 id="install">Install</h2>
```

## Choose at the boundary

Use `Markdown()` for automatic heading IDs, built-in directives and roles.
Choose `profile="patitas"` for [compact cards, steps and tabs](/docs/directives/compact/).
Both can use [plugins](/docs/extending/plugins/) such as tables.

Choose `profile="commonmark"` for CommonMark 0.31.2. Directive markers stay
literal. Strict mode rejects nonempty plugin lists, highlighting and custom
registries. See [syntax profiles](/docs/reference/api/#syntax-profiles) for the exact rules.

All three preserve raw HTML and URLs. [Filter reader submissions](/docs/get-started/quickstart/#step-4-sanitize-untrusted-input)
before rendering them for the web.

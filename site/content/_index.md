---
title: Patitas | Python Markdown parser
description: Turn Markdown into HTML in Python. Change a paragraph into a heading and use it in a page outline.
layout: home
---

**Python 3.14+ · Beta**

```bash
python -m pip install patitas
```

Start `python` in the same environment and paste this example.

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

Change `Install` to `## Install`. The second line of HTML becomes
`<h2 id="install">Install</h2>`. [Run both versions](/docs/get-started/) or
[build a menu from the headings](/docs/get-started/quickstart/).

Raw HTML and URLs pass through by default.
[Sanitize reader submissions](/docs/get-started/quickstart/#step-4-sanitize-untrusted-input) before rendering.

## Continue

- [Add notes, steps and tabs](/docs/directives/).
- [Enable tables or strikethrough](/docs/extending/plugins/).
- [Look up a Python function](/docs/reference/api/) or [see how the parser works](/docs/about/architecture/).

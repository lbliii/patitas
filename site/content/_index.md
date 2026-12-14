---
title: Patitas | Python Markdown parser
description: Patitas turns Markdown into a typed tree. Inspect its structure, collect links or build a table of contents before rendering HTML.
layout: home
---

**Beta · Python 3.14+**

```bash
pip install patitas
```

```python
from patitas import parse, render

document = parse("# Release notes")
print(document.children[0].level)
print(render(document))
```

The first line is `1`. The HTML contains a heading with the ID `release-notes`.
Default rendering preserves raw HTML and URLs. For user submissions, review the
[output sanitization policy](https://github.com/lbliii/patitas/blob/main/docs/security.md#output-sanitization)
before displaying the result.

## Continue

- [Product overview](/product/)
- [Use cases](/use-cases/)
- [Parse a document](/docs/get-started/)
- [Write compact cards, steps and tabs](/docs/directives/compact/)
- [Export to CommonMark](/docs/directives/export/)
- [Explore extensions](/docs/extending/)
- [Browse the documentation](/docs/)
- [How Patitas works](https://github.com/lbliii/patitas/blob/main/docs/architecture-guide.md)

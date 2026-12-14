---
title: Patitas | Python Markdown parser
description: Patitas turns Markdown into a typed tree. Inspect its structure, collect links or build a table of contents before rendering HTML.
layout: home
---

**Beta · Python 3.14+**

```bash
python -m pip install patitas
```

```python
from patitas import Heading, extract_text, parse, render

source = "# Release notes\n\n## Install"
doc = parse(source)
for block in doc.children:
    if isinstance(block, Heading):
        print(block.level, extract_text(block))
print(render(doc, source=source), end="")
```

The outline lists both headings. The HTML includes the IDs `release-notes` and `install`.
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

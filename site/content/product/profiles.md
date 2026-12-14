---
title: Choose how a document reads.
description: Keep CommonMark output predictable or opt into named directives and generated
  heading IDs.
layout: page
type: doc
weight: 10
---

## Try the same heading twice

```python
from patitas import Markdown

plain = Markdown(profile="commonmark")
guide = Markdown(profile="patitas")
print(plain("# Setup"))
print(guide("# Setup"))
```

The CommonMark result is `<h1>Setup</h1>`. The Patitas result adds `id="setup"`, so readers can link to the heading.

## Choose at the boundary

Select the profile when you create the parser. Existing `Markdown()` calls keep their defaults. Neither profile sanitizes HTML. Review the [output policy](https://github.com/lbliii/patitas/blob/main/docs/security.md#output-sanitization) for user submissions.

[Write compact Markdown →](/docs/directives/compact/)

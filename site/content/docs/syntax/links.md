---
title: "Markdown links and references in Patitas"
description: "Choose an inline link, a reusable link reference or an autolink and check the destination."
draft: false
weight: 30
lang: en
type: doc
tags:
- syntax
- links
keywords:
- links
- urls
- references
- autolinks
category: reference
icon: link
nav_title: "Links"
---

# Markdown links and references in Patitas

Various ways to create links in Markdown.

## Inline Links

```markdown
[Link text](https://example.com)
[Link with title](https://example.com "Title")
```

## Reference Links

Define links once, use multiple times:

```markdown
[Link text][ref]
[Another link][ref]

[ref]: https://example.com
```

Shorthand (link text = reference):

```markdown
[example.com]

[example.com]: https://example.com
```

## Autolinks

Wrap a URL or email address in angle brackets. For bare URLs and email addresses, enable the [`autolinks` plugin](/docs/extending/plugins/).

```markdown
<https://example.com>
<user@example.com>
```

## Relative Links

```markdown
[Local page](./other-page.md)
[Parent directory](../index.md)
```

## Fragment Links

A link to `[Install](#install)` targets the ID Patitas generates for `## Install`.
The [CommonMark profile](/product/profiles/) omits that ID.

```markdown
[Section](#heading-id)
[Other page section](./page.md#section)
```

## Images as Links

```markdown
[![Alt text](image.png)](https://example.com)
```

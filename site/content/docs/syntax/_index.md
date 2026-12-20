---
title: Syntax
description: Write Markdown headings, paragraphs, links, lists and code blocks.
draft: false
weight: 20
lang: en
type: doc
tags:
- syntax
- markdown
keywords:
- syntax
- markdown
- inline
- blocks
- commonmark
- markdown parser
category: reference
cascade:
  type: doc
icon: code
---

# Syntax

Start a line with `##` and a space to make a second-level heading. Put the same
characters between backticks and they appear as code.

## Sections

- [Blocks](./blocks/) group lines into headings, paragraphs, lists and quotes.
- [Inline syntax](./inline/) marks words for emphasis or displays them as code.
- [Links](./links/) point to pages, sections and images.
- [Code](./code/) covers fences, indentation and optional highlighting.

Use `Markdown(profile="commonmark")` for [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/).
The [default profile](/product/profiles/) adds heading IDs, [directives](../directives/)
and roles. For tables and strikethrough, [enable plugins](../extending/plugins/).

---
title: "Patitas parser, renderer and Markdown node reference"
description: "Find the Python API entry point, parser settings or fields on a document node."
draft: false
weight: 50
lang: en
type: doc
tags:
- reference
- api
keywords:
- api
- reference
- nodes
- typed ast
- markdown parser api
category: reference
cascade:
  type: doc
icon: bookmark
nav_title: "Reference"
---

# Patitas parser, renderer and Markdown node reference

| Task | Python API |
| --- | --- |
| Render a string | [Markdown](./api/#markdown) |
| Choose CommonMark or enable extensions | [Syntax profiles](./api/#syntax-profiles) |
| Inspect a document | [parse](./api/#parse), [node fields](./nodes/), [extract_text](./api/#extract_text) |
| Render a tree | [render](./api/#render), [sanitize](./api/#sanitize), [render_llm](./api/#render_llm) |
| Read a notebook | [parse_notebook](./api/#parse_notebook) |
| Reuse work across edits | [Incremental parsing](./api/#edit-a-document), [parse cache](./api/#parse-cache), [serialization](./api/#serialization-api) |

Browse the [API guide](./api/) for examples or the [generated reference](https://lbliii.github.io/patitas/api/) for individual modules and signatures.

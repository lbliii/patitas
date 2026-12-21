---
title: "Patitas documentation for parsing Markdown in Python"
draft: false
weight: 5
lang: en
cascade:
  type: doc
  variant: standard
category: documentation
description: "Render Markdown as HTML, inspect a syntax tree or build a menu from the headings in a guide."
keywords:
- documentation
- markdown
- parser
- python markdown parser
- commonmark parser
- typed ast
- api
menu:
  main:
    weight: 10
tags:
- documentation
variant: overview
icon: book-open
nav_title: "Documentation"
---

# Patitas documentation for parsing Markdown in Python

## Start Here

[Turn Markdown into HTML](./get-started/). Change one line and see how a
paragraph becomes a heading readers can link to. You need Python 3.14 or later.

Already have a page? [Build a menu](./get-started/quickstart/) that skips
comments in code blocks. For reader submissions, [filter HTML and URLs](./get-started/quickstart/#step-4-sanitize-untrusted-input) before rendering.

## Learn Patitas

- **Write a guide.** Look up [Markdown syntax](./syntax/), add a [warning](./directives/admonition/) or arrange [steps and tabs](./directives/compact/).
- **Choose what to render.** Compare [CommonMark and Patitas](/product/profiles/), [enable tables](./extending/plugins/) or [export a portable guide](./directives/export/).
- **Work with a document in Python.** [Collect links](./extending/ast-processing/#extract-all-links), [compare edits](./extending/diffing/) or [write a directive](./extending/custom-directives/).
- **Evaluate Patitas.** Read about [architecture, performance and thread safety](./about/) or [compare parsers](./about/comparison/).

## Look It Up

[Python functions](./reference/api/) · [Node fields](./reference/nodes/) · [Generated API](https://lbliii.github.io/patitas/api/) · [Examples](./get-started/examples/) · [Troubleshooting](./troubleshooting/)

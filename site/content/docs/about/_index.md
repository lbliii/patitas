---
title: About
description: Architecture, performance, security, and design philosophy for the Patitas Python Markdown parser
draft: false
weight: 60
lang: en
type: doc
tags:
- about
- architecture
keywords:
- architecture
- performance
- design
- python markdown parser
- commonmark parser
- security
category: explanation
cascade:
  type: doc
icon: info
---

# About

Compare parsers and review the tradeoffs for your workload. For public input,
read the [security limits and output policies](https://github.com/lbliii/patitas/blob/main/docs/security.md).

:::{cards}
:columns: 2
:gap: medium

:::{card} Architecture
:icon: cpu
:link: ./architecture
:description: Lexer, parser, and renderer design
:::{/card}

:::{card} Performance
:icon: zap
:link: ./performance
:description: Benchmarks and optimization
:::{/card}

:::{card} Thread Safety
:icon: lock
:link: ./thread-safety
:description: Free-threading and concurrency
:::{/card}

:::{card} Parser Comparison
:icon: table
:link: ./comparison
:description: Patitas vs markdown-it-py, Python-Markdown, mistune
:::{/card}

:::{card} Ecosystem
:icon: layers
:link: ./ecosystem
:description: The Bengal stack
:::{/card}

:::{/cards}

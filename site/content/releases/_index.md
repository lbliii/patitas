---
title: Releases
description: Patitas release history
draft: false
weight: 80
lang: en
type: doc
tags:
- releases
- changelog
keywords:
- releases
- changelog
- versions
category: releases
cascade:
  type: doc
icon: tag
menu:
  main:
    weight: 50
---

# Releases

Release history and changelogs.

## Latest Release

- [0.7.4](/releases/0.7.4/) — Fix emphasis matching and concurrent parser startup. (2027-01-01)
- [0.7.3](/releases/0.7.3/) — Faster token and inline text processing (2026-12-20)
- [0.7.2](/releases/0.7.2/) — Faster Markdown parsing and compact AST serialization (2026-12-20)

## Earlier releases

- [0.7.1](/releases/0.7.1/) — Reuse unchanged blocks around edits with custom directives (2026-12-20)
- [0.7.0](/releases/0.7.0/) — Refresh a code fence after an edit and keep references inside fences literal (2026-12-20)
- [0.6.0](/releases/0.6.0/) — Experimental Portable Markdown export, incremental parsing fixes and refreshed guides (2026-12-14)
- [0.5.0](/releases/0.5.0/) — Markdown profiles, compact groups and CommonMark export (2026-12-13)
- [0.4.0](/releases/0.4.0/) — Content linting, sanitizer XSS fix, directive rendering fix, nesting limits (2026-06-15)
- [0.3.5](/releases/0.3.5/) — O(log n) line lookup, benchmark suite, excerpt/directive fixes (2026-03-09)
- [0.3.4](/releases/0.3.4/) — Fix preserves_raw_content for list-table directives (2026-03-06)
- [0.3.3](/releases/0.3.3/) — Frontmatter parsing (parse_frontmatter, extract_body) (2026-03-01)
- [0.3.2](/releases/0.3.2/) — LLM renderer, sanitization, extract_text, parallel benchmark (2026-03-01)
- [0.3.1](/releases/0.3.1/) — Parse cache, excerpt support, examples, directive fix (2026-02-15)
- [0.3.0](/releases/0.3.0/) — Notebook parsing, MathRole KaTeX compatibility (2026-02-14)

## Version Policy

Patitas follows [Semantic Versioning](https://semver.org/):

- **Major** (X.0.0): Breaking API changes
- **Minor** (0.X.0): New features, backwards compatible
- **Patch** (0.0.X): Bug fixes, backwards compatible

## Upgrade Guide

Check release notes for breaking changes before upgrading:

```bash
pip install --upgrade patitas
```

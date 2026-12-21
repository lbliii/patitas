---
title: "Extend the Patitas Markdown parser"
description: "Choose a plugin, define a directive or transform an existing syntax tree before rendering."
draft: false
weight: 40
lang: en
type: doc
tags:
- extending
- plugins
keywords:
- extending
- custom
- plugins
- directives
category: how-to
cascade:
  type: doc
icon: starburst
nav_title: "Extending"
---

# Extend the Patitas Markdown parser

## Add syntax

- [Enable plugins](./plugins/) for tables, strikethrough, math and footnotes.
- [Use a built-in directive](../directives/) for notes and tabs or [write a custom directive](./custom-directives/) for your own HTML.

## Work with the tree

- [Walk and transform the tree](./ast-processing/) to collect links or change heading levels.
- [Compare two versions](./diffing/) to find changed blocks.
- [Save and restore a document](./serialization/) using a dictionary or JSON.
- [Prepare text for a language model](./llm-safety/) with a filtering policy and plain text renderer.

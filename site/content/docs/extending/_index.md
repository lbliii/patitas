---
title: Extending
description: Enable Markdown features, add directives or work with a parsed document.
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
---

# Extending

## Add syntax

- [Enable plugins](./plugins/) for tables, strikethrough, math and footnotes.
- [Use a built-in directive](../directives/) for notes and tabs or [write a custom directive](./custom-directives/) for your own HTML.

## Work with the tree

- [Walk and transform the tree](./ast-processing/) to collect links or change heading levels.
- [Compare two versions](./diffing/) to find changed blocks.
- [Save and restore a document](./serialization/) using a dictionary or JSON.
- [Prepare text for a language model](./llm-safety/) with a filtering policy and plain text renderer.

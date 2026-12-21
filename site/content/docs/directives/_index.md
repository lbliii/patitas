---
title: "Add MyST-style directives to Patitas Markdown"
description: "Choose a warning, collapsible explanation, tab group or container for a Markdown guide."
draft: false
weight: 30
lang: en
type: doc
tags:
- directives
- myst
keywords:
- directives
- admonition
- tabs
- dropdown
- myst directives
- markdown parser
category: reference
cascade:
  type: doc
icon: layers
nav_title: "Directives"
---

# Add MyST-style directives to Patitas Markdown

A directive gives a block of Markdown a job. Here `note` turns a paragraph
into a callout. The default parser recognizes the MyST-style fence.

```python
from patitas import Markdown

md = Markdown()
print(md(":::{note}\nRead **this**.\n:::"), end="")
```

```html
<div class="admonition note">
  <p class="admonition-title">Note</p>
<p>Read <strong>this</strong>.</p>
</div>
```

Choose `Markdown(profile="patitas")` for [compact cards, steps and tabs](./compact).
Strict CommonMark treats directive markers as ordinary text.

## Syntax

Directives use the MyST fence syntax:

````markdown
:::{directive-name}
:option: value

Content goes here.

:::{/directive-name}
````

## Available Directives

:::{cards}
:columns: 2
:gap: medium

:::{card} Admonition
:icon: alert-circle
:link: ./admonition
:description: Callout boxes (note, warning, tip)
:::{/card}

:::{card} Container
:icon: square
:link: ./container
:description: Generic wrapper divs
:::{/card}

:::{card} Dropdown
:icon: chevron-down
:link: ./dropdown
:description: Collapsible content sections
:::{/card}

:::{card} Tabs
:icon: columns
:link: ./tabs
:description: Tabbed content panels
:::{/card}

:::{/cards}

To move a guide to another publisher, [export to CommonMark](./export).

## Custom Directives

See [[docs/extending/custom-directives|Custom Directives]] for creating your own.

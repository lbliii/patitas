---
title: Installation
description: Install Patitas and optional extras
draft: false
weight: 10
lang: en
type: doc
tags:
- installation
- setup
keywords:
- pip
- install
- uv
- requirements
category: onboarding
icon: download
---

# Installation

## Requirements

**Prerequisites**

- [ ] Python 3.14 or later installed
- [x] pip installs PyYAML automatically for front matter.

## Install

:::{tab-set}
:::{tab-item} uv
:badge: Recommended

```bash
uv add patitas
```

:::{/tab-item}

:::{tab-item} pip

```bash
pip install patitas
```

:::{/tab-item}

:::{tab-item} From Source

```bash
git clone https://github.com/lbliii/patitas.git
cd patitas
uv sync --group dev
```

:::{/tab-item}
:::{/tab-set}

## Optional Extras

Built-in directives ship with Patitas. To highlight code blocks with Rosettes, install the syntax extra.

```bash
pip install 'patitas[syntax]'
```

The `all` extra currently includes the same packages as `syntax`.

## Verify Installation

```python
>>> import patitas
>>> patitas.parse("# Hello").children[0].level
1
```

## Next Steps

:::{related}
:limit: 3
:section_title: Next Steps
:::

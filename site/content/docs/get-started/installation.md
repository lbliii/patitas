---
title: "Install Patitas and its optional Markdown extras"
description: "Add the Python parser to a project and choose extra dependencies for features such as code highlighting."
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
nav_title: "Installation"
---

# Install Patitas and its optional Markdown extras

## Requirements

Use Python 3.14 or later. Standard and free-threaded builds both work.
Installing Patitas also installs PyYAML for front matter.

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
python -m pip install patitas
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

Built-in directives ship with Patitas. For [syntax highlighting](/docs/syntax/code/#syntax-highlighting), install Rosettes with the syntax extra and set `Markdown(highlight=True)`.

```bash
python -m pip install 'patitas[syntax]'
```

The `all` extra currently includes the same packages as `syntax`.

## Verify Installation

Run this in the environment where you installed Patitas. From a uv checkout,
use `uv run python` in place of `python`.

```bash
python -c 'from patitas import Markdown; print(Markdown()("# Hello"), end="")'
```

```html
<h1 id="hello">Hello</h1>
```

## Next Steps

:::{related}
:limit: 3
:section_title: Next Steps
:::

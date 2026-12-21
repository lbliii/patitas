---
title: "Troubleshoot Patitas imports and Markdown output"
description: "Identify why a Python import fails, a code block disappears or the rendered HTML differs from the source."
draft: false
weight: 70
lang: en
type: doc
tags:
- troubleshooting
- errors
keywords:
- troubleshooting
- errors
- debugging
category: how-to
cascade:
  type: doc
icon: alert-triangle
nav_title: "Troubleshooting"
---

# Troubleshoot Patitas imports and Markdown output

## Import Errors

### ModuleNotFoundError: No module named 'patitas'

Check that the Python running your script is version 3.14 or later. Install
Patitas in that same environment.

```bash
python --version
python -m pip install patitas
```

In a uv project, run `uv add patitas` and start Python with `uv run python`.

### ImportError: cannot import name 'DirectiveHandler'

Import the protocol from the directives module. It ships with the base package.

```python
from patitas.directives import DirectiveHandler
```

## Parsing Issues

### Unexpected output format

Check the exact input with `print(repr(source))`. A missing space after
`##` turns a heading into a paragraph. For a heading without an ID, check
whether you selected [strict CommonMark](/product/profiles/).

### Directive not recognized

Check the spelling against the [directive list](../directives/).
Strict CommonMark treats the markers as text. If you supplied a custom
registry, [start with the built-ins](../extending/custom-directives/#registering-directives).

```markdown
:::{note}
Save your work.
:::
```

## Rendering Issues

### Empty HTML output

If a code block is empty, pass the original source to `render()`. Fenced
code can store offsets into that string.

```python
from patitas import parse, render

source = "```sh\npython -V\n```"
doc = parse(source)
assert "python -V" in render(doc, source=source)
```

### Code not highlighted

Install the [syntax extra](../syntax/code/#syntax-highlighting), add a language
to the fence and use `Markdown(highlight=True)` outside strict CommonMark.

## Performance Issues

### Slow parsing

Check input size and nesting depth. Limit the size and processing time
of public submissions. See [known limitations](https://github.com/lbliii/patitas/blob/main/docs/security.md#known-limitations).

### High memory usage

Process one document at a time and bound any [parse cache](../reference/api/#parse-cache).

```python
from patitas import Markdown

md = Markdown()
for source in ["# Release notes", "# Handbook"]:
    print(md(source), end="")
```

## Getting Help

Include a short input, your Python and Patitas versions and the profile
in a [bug report](https://github.com/lbliii/patitas/issues).
For security concerns, use the [security guide](https://github.com/lbliii/patitas/blob/main/docs/security.md).

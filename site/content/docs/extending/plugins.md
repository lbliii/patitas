---
title: "Enable tables, task lists and other Patitas plugins"
description: "Choose extensions for strikethrough, footnotes, math and bare links when parsing Markdown."
draft: false
weight: 20
lang: en
type: doc
tags:
- extending
- plugins
keywords:
- plugins
- extensions
- bundle
category: how-to
icon: puzzle
nav_title: "Plugins"
---

# Enable tables, task lists and other Patitas plugins

## Using Plugins

What happens to `~~Friday~~ Monday` when the release date changes?
The default renderer keeps the tildes. Enable `strikethrough` to mark the old date as deleted.

```python
from patitas import Markdown

source = "~~Friday~~ Monday"
md = Markdown(plugins=["strikethrough"])
print(md(source), end="")
```

```html
<p><del>Friday</del> Monday</p>
```

## Built-in Plugins

| Name | Markdown |
| --- | --- |
| `strikethrough` | `~~old~~` |
| `table` | Pipe tables with a header and separator row |
| `task_lists` | `- [x] Published` and `- [ ] Draft` |
| `autolinks` | Bare URLs and email addresses |
| `footnotes` | `[^1]` with a matching `[^1]: Note` definition |
| `math` | `$x$` inline and `$$` for blocks |

Angle-bracket links such as `<https://example.org>` work without plugins.
Patitas 0.6.0 also recognizes task markers in the default profile.
See [GFM 0.29 coverage](https://github.com/lbliii/patitas/blob/main/docs/gfm-compliance.md)
for measured differences, including task list markup and raw HTML handling.

## Plugin Configuration

Pass names as strings. Use `plugins=["all"]` to enable all six or list the
ones your guide uses.

```python
from patitas import Markdown

guide = Markdown(profile="patitas", plugins=["table", "strikethrough"])
assert "<table" in guide("| Day | Date |\n| --- | --- |\n| Mon | ~~14~~ 21 |")
```

## Plugin Dependencies

These features ship with Patitas. Built-in [directives](../../directives/)
and roles work without a plugin. The `syntax` installation extra adds
[code highlighting](../../syntax/code/#syntax-highlighting).

## Plugin Discovery

The names above select built-in features. Patitas does not load Python
packages from entry points. The explicit `patitas` profile raises `ValueError`
for unknown names. The default can ignore a misspelling. Strict
[CommonMark](../../reference/api/#syntax-profiles) rejects a nonempty plugin list.

## Plugin Structure

For a new block such as `:::{callout}`, [register a directive](../custom-directives/).
Keep the handler stateless and pass its registry to `Markdown`.

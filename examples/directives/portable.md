---
title: Take your guide with you
---

:::{note} Before you start
Keep your original Markdown until you have reviewed the export.
:::

:::{cards}
:columns: 2

:::{card} Installation
:link: #install
:description: Pick the package manager you already use.
:badge: Start here
:::{/card}
:::{/cards}

## Install

::::{code-tabs}
:sync: install

```bash title="pip"
pip install patitas
```

```bash title="uv"
uv add patitas
```
::::

::::{steps}
:::{step} Parse a page
```python
from patitas import Markdown

print(Markdown()("# Hello"))
```
:::{/step}

:::{step} Inspect the result
Look for a heading named `Hello`.
:::{/step}
::::{/steps}

:::{dropdown} How do I show a directive in a tutorial?
Keep it in a code block.

```markdown
:::{tip}
This stays an example.
:::
```
:::

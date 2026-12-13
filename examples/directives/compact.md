# Start a project

:::{cards}
:columns: 2

- [Install](#install) {icon=rocket badge="Start here" description="Use a fresh environment"}
  Pick a package manager.

- [Verify](#verify) {icon=check}
  Check the rendered result.
:::

## Install

::::{tabs}
### uv

```bash
uv add patitas
```

### pip

```bash
python -m pip install patitas
```
::::{/tabs}

## Verify

::::{steps}
### Choose the profile

:::{warning}
Keep the original Markdown when changing profiles.
:::

### Parse a document

```python
from patitas import Markdown

md = Markdown(profile="patitas")
print(md("# Hello"))
```

#### Expected output

```html
<h1 id="hello">Hello</h1>
```
::::{/steps}

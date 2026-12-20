---
title: Custom Directives
description: Render a custom callout while keeping the built-in directives.
draft: false
weight: 10
lang: en
type: doc
tags:
- extending
- directives
keywords:
- custom
- directives
- handlers
category: how-to
icon: layers
---

# Custom Directives

Wrap a paragraph in an HTML `aside` and keep the emphasis inside it.
Run the first two examples together.

## DirectiveHandler Protocol

A handler parses a block and renders its node. For a wrapper, the
`directive` decorator supplies the parser. The function receives the node,
its rendered children and an output buffer.

```python
from patitas import Markdown, create_registry_with_defaults
from patitas.directives.decorator import directive

@directive("callout")
def render_callout(node, children, out):
    out.append(f'<aside class="callout">{children}</aside>')
```

Keep handlers stateless. Here the wrapper is fixed and the children already
contain HTML. Escape any plain text you insert yourself, including titles.
For untrusted content, [sanitize the tree](../../reference/api/#sanitize)
and review the HTML your handler emits.

## Registering Directives

Start with the built-ins. Passing your own registry replaces the default set.

```python
builder = create_registry_with_defaults()
builder.register(render_callout())
md = Markdown(profile="patitas", directive_registry=builder.build())
print(md(":::{callout}\nSave **first**.\n:::"))
```

```html
<aside class="callout"><p>Save <strong>first</strong>.</p>
</aside>
```

## Options Parsing

For typed options, pass an options class to `@directive("callout", options=CalloutOptions)`.
Read the parsed values from `node.options` in the handler.

```python
from dataclasses import dataclass
from patitas.directives import DirectiveOptions

@dataclass(frozen=True, slots=True)
class CalloutOptions(DirectiveOptions):
    color: str = "blue"

assert CalloutOptions.from_raw({"color": "red"}).color == "red"
```

## Contracts

Pass `contract=panels` to the decorator on a parent directive to describe
which child directives belong inside it.

```python
from patitas.directives import DirectiveContract

panels = DirectiveContract(
    requires_children=("panel",),
    allows_children=("panel",),
)
```

## Parse-Only and Render-Only

`DirectiveParseOnly` and `DirectiveRenderOnly` describe the separate halves
of a handler. See the [protocol signatures](https://github.com/lbliii/patitas/blob/main/src/patitas/directives/protocol.py)
when writing a full `DirectiveHandler`. The [runnable callout](https://github.com/lbliii/patitas/blob/main/examples/directives/custom_directive.py)
uses the decorator above.

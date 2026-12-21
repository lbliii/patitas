---
title: "Compare two Markdown syntax trees with Patitas"
description: "Inspect structural changes between frozen syntax trees when a document has been edited."
draft: false
weight: 30
lang: en
type: doc
tags:
- extending
- diffing
- ast
keywords:
- diff
- ast
- incremental
- changes
category: how-to
icon: git-compare
nav_title: "AST Diffing"
---

# Compare two Markdown syntax trees with Patitas

Compare two Document trees and get a changeset describing what was added,
removed, or modified. Shared frozen nodes can be skipped by identity.

## Quick Start

```python
from patitas import parse, diff_documents

old_doc = parse("# Hello\nWorld")
new_doc = parse("# Hello\nUpdated world")

changes = diff_documents(old_doc, new_doc)
for change in changes:
    print(f"{change.kind} at {change.path}")
```

## diff_documents()

```python
def diff_documents(old: Document, new: Document, *, recursive: bool = False) -> tuple[ASTChange, ...]
```

**Parameters:**
- `old`: The original Document AST
- `new`: The modified Document AST
- `recursive`: Also report changes within supported containers.

**Returns:** Tuple of `ASTChange` objects describing the differences.

Thread-safe — this is a pure function with no shared state.

## ASTChange

Each change is a frozen dataclass:

```python
@dataclass(frozen=True, slots=True)
class ASTChange:
    kind: Literal["added", "removed", "modified"]
    path: tuple[int, ...]
    old_node: object | None
    new_node: object | None
```

- `kind` — the type of change
- `path` — position in the tree as child indices (e.g., `(2, 0)` means
  third child of root, first child of that node)
- `old_node` — the node before the change (`None` for additions)
- `new_node` — the node after the change (`None` for removals)

## How It Works

The differ walks both trees in parallel by child index:

1. Skip shared nodes immediately and compare distinct nodes by value
2. If nodes are the same type but different content, emit `modified`
3. If nodes are different types, emit `removed` + `added`
4. If one tree has more children, emit `added` or `removed` for the extras

This is a positional diff on ordered tuples, not a generic tree edit distance
algorithm. It's fast because it leverages the known AST schema.

## Use Cases

### Incremental Builds

A fenced code block can store offsets into the source instead of a copy
of its text. Replacing `x = 1` with `x = 2` leaves those offsets unchanged.
Include the source in your comparison when deciding whether to render.

```python
from patitas import parse, render, diff_documents

# Parse new version
new_doc = parse(new_source)

# Compare against cached AST
changes = diff_documents(cached_doc, new_doc)

if changes or cached_source != new_source:
    html = render(new_doc, source=new_source)
    update_cache(new_doc, new_source, html)
else:
    # Identical — skip rendering entirely
    html = cached_html
```

### Change Detection

Find which sections of a document were edited:

```python
from patitas import parse, diff_documents, Heading

old_doc = parse(old_source)
new_doc = parse(new_source)

for change in diff_documents(old_doc, new_doc):
    if change.kind == "modified":
        node = change.new_node
        if isinstance(node, Heading):
            print(f"Heading changed at position {change.path}")
    elif change.kind == "added":
        print(f"New content at position {change.path}")
```

### Live Preview

In an editor with live preview, diff the AST to determine whether a
re-render is needed:

```python
previous_doc = parse(previous_source)
current_doc = parse(current_source)

if diff_documents(previous_doc, current_doc) or previous_source != current_source:
    # Something changed — update the preview
    update_preview(render(current_doc, source=current_source))
```

## Performance

Recursive diffs compare children directly once their parents differ.
A length change near the start of a document can move all later nodes,
so even unchanged text can produce many location changes.

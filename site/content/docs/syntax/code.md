---
title: "Markdown code blocks in numbered lists and syntax highlighting"
nav_title: Code
description: "Keep a fenced code block inside a numbered Markdown list, preserve Python indentation and verify Rosettes highlighting in Patitas."
draft: false
weight: 40
lang: en
type: doc
tags:
- syntax
- code
keywords:
- code
- fenced
- syntax highlighting
- indented
category: reference
icon: terminal
---

# Code

Display code in Markdown documents.

## Inline Code

Use backticks for inline code:

```markdown
Use the `parse()` function.
```

Escape backticks with more backticks:

```markdown
`` `code` with backticks ``
```

## Fenced Code Blocks

Use triple backticks:

````markdown
```python
def hello():
    print("Hello, World!")
```
````

Or triple tildes:

````markdown
~~~python
def hello():
    print("Hello, World!")
~~~
````

## Language Hints

Specify language for syntax highlighting:

````markdown
```python
import patitas
```

```javascript
console.log("Hello");
```

```bash
pip install patitas
```
````

## Indented Code Blocks

Indent with 4 spaces:

```markdown
    def hello():
        print("Hello")
```

## Code in Lists

### Why does a Markdown code block break my numbered list?

A reader copies a two-step installation guide. The code looks right,
but the editor now treats step two as a separate list. Check the
opening fence before changing the step numbers.

````markdown
1. Check the answer.

   ```python
   def answer():
       return 42
   ```

2. Continue.
````

Line up the opening fence with the **C** in “Check”. For `1. ` that
takes three spaces. For `10. ` it takes four. Move the code and the
closing fence together. Keep the four additional spaces inside the
Python function. See the [CommonMark list rules](https://spec.commonmark.org/0.31.2/#list-items).

```text
Fence at column one             Fence under the step text
list → item 1                   list → item 1 → code
code                                 → item 2
list → item 2
```

[Compare the two parser results](https://lbliii.github.io/lbliii/markdown-compatibility-checker/).
Remove the indentation and watch where the fence moves, even if the
step numbers look identical.

## Syntax Highlighting

A language hint such as `python` gives the code a language class.
For highlighted HTML, install the `syntax` extra and turn on highlighting.

```bash
python -m pip install 'patitas[syntax]'
```

```python
from patitas import Markdown

md = Markdown(highlight=True)
print(md("```python\nprint('hello')\n```"))
```

For the guide above, check the list structure and the highlighting
separately. This example runs with `patitas[syntax]` installed.

```python
from patitas import Markdown

guide = """1. Check the answer.

   ~~~python
   def answer():
       return 42
   ~~~

2. Continue."""
html = Markdown(highlight=True)(guide)
assert html.count("<ol") == 1
assert html.index("<code") < html.index("</li>")
assert 'class="rosettes"' in html
print("One list, highlighted code inside step one")
```

If the list check passes but the last assertion fails, check the
installed syntax extra and the language hint. If the spans are present
but the page is monochrome, [match the stylesheet to the token classes](https://lbliii.github.io/rosettes/docs/highlighting/line-highlighting/).

Patitas uses Rosettes when available. The strict CommonMark profile rejects
highlighting. See [custom highlighters](/docs/reference/api/#set_highlighter) for other renderers.

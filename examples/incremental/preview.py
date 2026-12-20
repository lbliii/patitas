"""Edit a live code sample without changing the previous preview."""

from patitas import Markdown

md = Markdown(profile="commonmark")
before = md.preview("# Example\n\n~~~python\nprint('cat')\n~~~\n")
start = before.source.index("cat")
after = before.edit(start, start + 1, "b")

# The syntax tree can stay the same while the source-backed code changes.
assert "bat" in after.html and "cat" in before.html
assert after.html == md(after.source)
print(after.html)

# Insert a paragraph, then correct one letter inside a formatted word.
draft = after.edit(0, 0, "Read the **guode** [here][ref].\n\n[ref]: /guide\n\n")
i = draft.source.index("guode") + 2
corrected = draft.edit(i, i + 1, "i")
assert "<strong>guide</strong>" in corrected.html
assert 'href="/guide"' in corrected.html
assert corrected.html == md(corrected.source)

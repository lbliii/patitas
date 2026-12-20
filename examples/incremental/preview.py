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

# Use the new snapshot's coordinates for subsequent edits.
last = after.edit(0, 0, "Introduction\n\n")
assert last.html == md(last.source)

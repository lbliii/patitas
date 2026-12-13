"""Compare syntax profiles and edit a guide with the same parser."""

from patitas import Markdown, parse, render

source = "# Setup\n\n:::{note}\nUse {kbd}`Ctrl`.\n:::\n"
plain = Markdown(profile="commonmark")
guide = Markdown(profile="patitas", plugins=["strikethrough"])

doc = parse(source, profile="commonmark")
assert render(doc, profile="commonmark", source=source) == plain(source)
assert "{kbd}<code>Ctrl</code>" in plain(source)
assert "<kbd>Ctrl</kbd>" in guide(source)

before = "~~old~~\n"
after = "~~new~~\n"
edited = guide.parse_incremental(after, guide.parse(before), 2, 5, 3)
assert guide.render(edited, source=after) == guide(after) == "<p><del>new</del></p>\n"

print(plain(source))
print(guide(source))
print(guide.render(edited, source=after))

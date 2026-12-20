"""Build a menu and render the same document with one Markdown instance."""

from patitas import Heading, Markdown, extract_text

md = Markdown()
source = "# Release notes\n\n```sh\n# a comment\npython -V\n```\n\n## Install"
doc = md.parse(source)
for block in doc.children:
    if isinstance(block, Heading):
        print(block.level, extract_text(block))

print(md.render(doc, source=source), end="")

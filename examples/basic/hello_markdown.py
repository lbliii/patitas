"""Turn a paragraph into a heading and compare the HTML."""

from patitas import Markdown

md = Markdown()
source = "# Release notes\n\nInstall"
print(md(source), end="")
source = "# Release notes\n\n## Install"
print(md(source), end="")

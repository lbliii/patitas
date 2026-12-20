"""Typed AST — collect headings for a table of contents."""

from patitas import BaseVisitor, Heading, extract_text, parse


class TocCollector(BaseVisitor[None]):
    """Collect headings for a table of contents."""

    def __init__(self) -> None:
        self.headings: list[tuple[int, str]] = []

    def visit_heading(self, node: Heading) -> None:
        text = extract_text(node)
        self.headings.append((node.level, text))


source = """# Introduction

Welcome to the guide.

## Getting **Started**

First steps.

### Installation

How to install.

## Advanced Topics

Deep dive.
"""

doc = parse(source)
collector = TocCollector()
collector.visit(doc)

print("Table of Contents:")
for level, text in collector.headings:
    indent = "  " * (level - 1)
    print(f"{indent}{'#' * level} {text}")

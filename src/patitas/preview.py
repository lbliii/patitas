"""Immutable, source-aware HTML previews for editor buffers."""

from bisect import bisect_right
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import TYPE_CHECKING

from patitas.config import parse_config_context
from patitas.icons import has_icon_resolver
from patitas.location import SourceLocation
from patitas.nodes import Document, FencedCode, Inline, Paragraph
from patitas.parser import Parser
from patitas.renderers.html import RenderContext
from patitas.stringbuilder import StringBuilder

if TYPE_CHECKING:
    from patitas import Markdown


class _PreviewParser(Parser):
    """Remember which inline inputs match their source exactly, only during preview."""

    __slots__ = ("inputs",)

    def __init__(self, source: str, source_file: str | None) -> None:
        super().__init__(source, source_file)
        self.inputs: dict[int, tuple[tuple[Inline, ...], int, int]] = {}

    def _parse_inline(self, text: str, location: SourceLocation) -> tuple[Inline, ...]:
        children = super()._parse_inline(text, location)
        start = location.offset
        # A paragraph's location can cover only its first line. Use the parser's
        # actual input, excluding normalized indentation and hidden definitions.
        if (
            3 <= len(text) <= 4096
            and 0 <= start < len(self._source)
            and (start == 0 or self._source[start - 1] == "\n")
            and self._source.startswith(text, start)
            and not any(mark in text for mark in ("\r", "\t", "<", "]:", ":::", "{#"))
        ):
            self.inputs[start] = children, start + len(text), len(self._link_refs)
        return children

    def paragraph_end(self, block: Paragraph) -> int | None:
        match = self.inputs.get(block.location.offset)
        # Nested parsers can add definitions after this paragraph was parsed.
        # The first definition wins, so the table only ever grows.
        if match and match[0] is block.children and match[2] == len(self._link_refs):
            return match[1]
        return None


@dataclass(frozen=True, slots=True)
class _Region:
    """A reusable top-level block with half-open source and HTML ranges."""

    index: int
    start: int
    end: int
    html_start: int
    html_end: int


@dataclass(frozen=True, slots=True, eq=False)
class Preview:
    """A snapshot of one source buffer, its syntax tree and its HTML.

    Create with ``Markdown.preview()``. Keep the result of each ``edit()`` as the
    starting point for the next change. Older snapshots remain usable.
    """

    source: str = field(repr=False)
    document: Document = field(repr=False)
    html: str = field(repr=False)
    _markdown: Markdown = field(repr=False)
    _regions: tuple[_Region, ...] = field(repr=False)
    _references: MappingProxyType[str, tuple[str, str]] = field(repr=False)

    @classmethod
    def _create(cls, md: Markdown, source: str, source_file: str | None) -> Preview:
        # External callbacks can change output even in untouched blocks.
        reusable = not (
            md._highlight or md._custom_roles or md._settings.custom_registry or has_icon_resolver()
        )
        # Plugins such as footnotes can tie inline edits to other blocks.
        parser = _PreviewParser(source, source_file) if reusable and not md._plugins else None
        if parser is None:
            doc = md.parse(source, source_file=source_file)
        else:
            with parse_config_context(md._config):
                doc = md._parse(source, source_file, None, parser=parser)

        spans: list[tuple[int, int]] = []
        html = md._renderer(source)._render_document(
            doc, RenderContext(), spans if reusable else None
        )
        regions = []
        for index, (left, right) in enumerate(spans):
            block = doc.children[index]
            if isinstance(block, FencedCode) and block.content_override is None:
                if block.source_start < block.source_end:
                    regions.append(
                        _Region(index, block.source_start, block.source_end, left, right)
                    )
            elif parser is not None and isinstance(block, Paragraph):
                end = parser.paragraph_end(block)
                if end is not None:
                    regions.append(_Region(index, block.location.offset, end, left, right))
        refs = MappingProxyType(parser._link_refs if parser is not None else {})
        return cls(source, doc, html, md, tuple(regions), refs)

    def edit(self, start: int, end: int, replacement: str) -> Preview:
        """Replace [start, end) in Python string offsets, returning a new snapshot.

        Raises ValueError for an invalid range. A letter substitution in a
        top-level code fence or within a paragraph word can reuse other blocks.
        Other edits rebuild from the new source.
        """
        if not 0 <= start <= end <= len(self.source):
            raise ValueError("edit range must satisfy 0 <= start <= end <= len(source)")
        source = "".join((self.source[:start], replacement, self.source[end:]))
        if (
            self._regions
            and end == start + 1
            and len(replacement) == 1
            and replacement.isalpha()
            and self.source[start].isalpha()
            and not has_icon_resolver()
        ):
            index = bisect_right(self._regions, start, key=lambda r: r.start) - 1
            if index >= 0 and start < self._regions[index].end:
                updated = self._refresh(source, start, self._regions[index])
                if updated is not None:
                    return updated
        return self._markdown.preview(source, source_file=self.document.location.source_file)

    def _refresh(self, source: str, pos: int, region: _Region) -> Preview | None:
        doc = self.document
        blocks = doc.children
        block = blocks[region.index]
        renderer = self._markdown._renderer(source)
        if isinstance(block, FencedCode):
            # Code is source-backed. Its tree is unchanged even when the HTML differs.
            fragment = renderer._fence_html(block)
        elif isinstance(block, Paragraph):
            if not (region.start < pos < region.end - 1 and source[pos - 1 : pos + 2].isalpha()):
                return None
            text = source[region.start : region.end]
            with parse_config_context(self._markdown._config):
                reader = Parser("", doc.location.source_file)
                if "[" in text:
                    reader._link_refs = self._references.copy()
                changed = Paragraph(block.location, reader._parse_inline(text, block.location))
            sb = StringBuilder()
            renderer._render_paragraph(changed, sb, RenderContext())
            fragment = sb.build()
            doc = replace(
                doc, children=(*blocks[: region.index], changed, *blocks[region.index + 1 :])
            )
        else:
            return None

        # Link resolution and URL encoding can change the rendered length.
        # Rebuild in that case so the next edit never uses stale HTML offsets.
        if len(fragment) != region.html_end - region.html_start:
            return None
        html = "".join((self.html[: region.html_start], fragment, self.html[region.html_end :]))
        return Preview(source, doc, html, self._markdown, self._regions, self._references)

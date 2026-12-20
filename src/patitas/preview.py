"""Immutable, source-aware HTML previews for editor buffers."""

from bisect import bisect_right
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from patitas.icons import has_icon_resolver
from patitas.nodes import Document
from patitas.renderers.html import _RenderedFence

if TYPE_CHECKING:
    from patitas import Markdown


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
    _fences: tuple[_RenderedFence, ...] = field(repr=False)

    def edit(self, start: int, end: int, replacement: str) -> Preview:
        """Replace [start, end) in Python string offsets, returning a new snapshot.

        Raises ValueError for an invalid range. A single letter replaced by
        another inside a top-level code fence can reuse the tree and all other
        HTML. Other edits rebuild from the new source.
        """
        if not 0 <= start <= end <= len(self.source):
            raise ValueError("edit range must satisfy 0 <= start <= end <= len(source)")
        source = "".join((self.source[:start], replacement, self.source[end:]))
        fence = self._edited_fence(start, end, replacement)
        if fence is not None:
            # The tree stores offsets. Its equality alone would incorrectly
            # suggest the old HTML is still valid. Re-render from the new buffer.
            fragment = self._markdown._renderer(source)._fence_html(fence.block)
            if len(fragment) == fence.end - fence.start:
                html = "".join((self.html[: fence.start], fragment, self.html[fence.end :]))
                return Preview(source, self.document, html, self._markdown, self._fences)

        return self._markdown.preview(source, source_file=self.document.location.source_file)

    def _edited_fence(self, start: int, end: int, replacement: str) -> _RenderedFence | None:
        # A letter-for-letter substitution cannot create or remove a closing
        # marker, change indentation, or shift subsequent source coordinates.
        if (
            not self._fences
            or end != start + 1
            or len(replacement) != 1
            or not replacement.isalpha()
            or not self.source[start].isalpha()
            or has_icon_resolver()
        ):
            return None
        index = bisect_right(self._fences, start, key=lambda f: f.block.source_start) - 1
        if index < 0:
            return None
        fence = self._fences[index]
        return fence if start < fence.block.source_end else None

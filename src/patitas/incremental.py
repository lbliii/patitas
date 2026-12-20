"""Incremental re-parsing for Patitas ASTs.

For isolated paragraphs, headings and simple block quotes, reuse unaffected blocks
and shift the edited subtree's offsets and line numbers. Cross-block edits,
unknown or changed settings, and opaque handlers use the same configured
parser on the entire source. Prefer Markdown.parse_incremental for editors.

Custom registries:
    ``parse_incremental`` accepts ``directive_registry`` so the re-parsed
    region honors custom directives exactly like ``parse()``.  Inline
    roles are resolved at *render* time, not parse time, so there is no
    parse-time role registry -- this mirrors ``parse()``'s own signature.

Fallback:
    If the edit cannot be handled incrementally (e.g., the region
    detection fails or the partial re-parse raises), falls back to a
    full re-parse.  This guarantees correctness at all times.  If the
    fallback full re-parse *also* fails, the error is propagated (with
    any original partial-parse error chained as ``__cause__``) rather
    than silently swallowed.

Thread Safety:
    ``parse_incremental`` is a pure function -- safe to call from any thread.

"""

from collections.abc import Callable, Sequence
from dataclasses import fields, replace
from typing import TYPE_CHECKING

from patitas.location import SourceLocation
from patitas.nodes import (
    Block,
    BlockQuote,
    Directive,
    Document,
    FencedCode,
    Heading,
    Node,
    Paragraph,
    Text,
)

if TYPE_CHECKING:
    from patitas.config import _ParseSettings
    from patitas.directives.registry import DirectiveRegistry


def parse_incremental(
    new_source: str,
    previous: Document,
    edit_start: int,
    edit_end: int,
    new_length: int,
    *,
    profile: str | None = None,
    plugins: list[str] | None = None,
    source_file: str | None = None,
    directive_registry: DirectiveRegistry | None = None,
) -> Document:
    """Parse only the edited region and splice into the existing AST.

    Args:
        new_source: The complete new source text (after the edit).
        previous: The Document AST from before the edit.
        edit_start: Offset in the OLD source where the edit begins.
        edit_end: Offset in the OLD source where the edit ends
            (i.e., the old text from edit_start..edit_end was replaced).
        new_length: Length of the replacement text in the new source.
            The replaced region in new_source is
            ``new_source[edit_start : edit_start + new_length]``.
        profile: Explicit syntax. If omitted, reuse a previous in-memory selection.
        plugins: Override previous plugins (an explicit profile starts with none).
        source_file: Optional source file path for location tracking.
        directive_registry: Custom directive registry (uses defaults if
            None), matching :func:`patitas.parse`.  The re-parsed region
            honors it exactly like a full parse.

    Returns:
        A new Document reflecting the edit.  Unaffected blocks are
        reused from ``previous`` (shared references, not copies).  Blocks
        after the edit are shifted by the edit delta, and re-parsed blocks
        have their entire node tree (including inline/nested locations and
        ``FencedCode`` source offsets) shifted to absolute positions, so
        the result is offset-wise equivalent to a full re-parse.

    Raises:
        Exception: If incremental parsing is unsafe and the fallback full
            re-parse also fails, the full-parse error propagates (with any
            partial-parse error chained as ``__cause__``).

    Note:
        Falls back to a full re-parse when incremental parsing is not
        safe (e.g., the region cannot be determined or the partial parse
        raises).  The fallback never hides a *full*-parse failure.

    """
    from patitas import Markdown, parse

    prior = previous._settings
    if prior is not None and profile is None:
        profile = prior.profile
        if plugins is None:
            plugins = list(prior.plugins)
    depth = prior.max_nesting_depth if prior is not None else 100
    md = Markdown(
        profile=profile,
        plugins=plugins,
        directive_registry=directive_registry,
        max_nesting_depth=depth,
    )

    def parse_source(source: str) -> Document:
        return parse(
            source,
            source_file=source_file,
            directive_registry=directive_registry,
            profile=profile,
            plugins=plugins,
            max_nesting_depth=depth,
        )

    return _parse_incremental(
        new_source,
        previous,
        edit_start,
        edit_end,
        new_length,
        source_file,
        md._settings,
        parse_source,
    )


def _parse_incremental(
    new_source: str,
    previous: Document,
    edit_start: int,
    edit_end: int,
    new_length: int,
    source_file: str | None,
    settings: _ParseSettings,
    parse_source: Callable[[str], Document],
) -> Document:
    """Only splice edits whose old and new parsing contexts are known to match."""
    delta = new_length - (edit_end - edit_start)
    if (
        previous._settings != settings
        # Equal flags cannot distinguish two registries with different handlers.
        # Only the same Markdown instance retains this exact settings object.
        or (settings.custom_registry and previous._settings is not settings)
        or previous.location.source_file != source_file
        or not 0 <= edit_start <= edit_end <= previous.location.end_offset
        or new_length < 0
        or previous.location.end_offset + delta != len(new_source)
    ):
        return parse_source(new_source)

    old_blocks = previous.children
    first, _ = _find_affected_range(old_blocks, edit_start, edit_end)
    if first is None:
        return parse_source(new_source)

    # A block location can cover only its opening token, e.g. the first '>'
    # of a quote. Use the next block as the boundary, including blank lines.
    block = old_blocks[first]
    start = block.location.offset
    following = old_blocks[first + 1] if first + 1 < len(old_blocks) else None
    end = following.location.offset + delta if following else len(new_source)
    if (
        not start <= edit_start <= edit_end <= end - delta
        or (start and new_source[start - 2 : start] != "\n\n")
        or (following and new_source[end - 2 : end] != "\n\n")
        or "\n" in new_source[edit_start : edit_start + new_length]
    ):
        return parse_source(new_source)

    if settings.custom_registry:
        if not _isolated_text_edit(block, new_source, edit_start, edit_end, new_length):
            return parse_source(new_source)
    elif not _can_splice(block) or "]:" in new_source or ":::" in new_source or "{#" in new_source:
        return parse_source(new_source)

    # A nested subparser can report locations relative to its own buffer.
    # Never offset those as though they were absolute document positions.
    if delta and any(
        not isinstance(tail, (Paragraph, Heading, FencedCode)) for tail in old_blocks[first + 1 :]
    ):
        return parse_source(new_source)

    region = new_source[start:end]
    # Indented text may join a preceding list or code block. A reference
    # can resolve outside this region even when no definition is visible.
    if not region or region[0].isspace() or "[" in region or "\r" in region:
        return parse_source(new_source)

    # Reusing subsequent lines is safe only when their line numbers are unchanged.
    if following and region.count("\n") != following.location.lineno - block.location.lineno:
        return parse_source(new_source)

    # A continuation edit can remove an invisible reference definition.
    # Keep multiline reuse when no reference can depend on it. For quotes
    # the opening token is only '>', so allow the rest of the first line
    # when the following block confirmed the line count above.
    if edit_end > block.location.end_offset:
        if following is None:
            return parse_source(new_source)
        if "[" in new_source and (
            not isinstance(block, BlockQuote)
            or edit_start + new_length > new_source.find("\n", start, end)
        ):
            return parse_source(new_source)

    try:
        parsed = parse_source(region)
    except Exception as region_error:
        try:
            return parse_source(new_source)
        except Exception as exc:
            if exc.__cause__ is None and exc is not region_error:
                raise exc from region_error
            raise

    if (
        len(parsed.children) != 1
        or type(parsed.children[0]) is not type(block)
        or (not settings.custom_registry and not _can_splice(parsed.children[0]))
    ):
        return parse_source(new_source)

    replacement = _shift_node(parsed.children[0], start, block.location.lineno - 1)
    after = _adjust_offsets(old_blocks[first + 1 :], delta)
    return Document(
        location=SourceLocation(1, 1, 0, len(new_source), source_file=source_file),
        children=(*old_blocks[:first], replacement, *after),
        _settings=settings,
    )


def _isolated_text_edit(block: Block, source: str, start: int, end: int, length: int) -> bool:
    """Allow prose edits without changing a custom directive's boundaries.

    Only a single, literal line can prove the old text and its exact span
    without retaining the previous source. Reparse the enclosing block with
    the registry, never a directive body detached from its handler.
    """
    if isinstance(block, Directive):
        if (
            block.raw_content is not None
            or len(block.children) != 1
            or block.children[0].location.offset != block.location.end_offset
            or not source.startswith(":::{", block.location.offset)
        ):
            return False
        block = block.children[0]
    if not isinstance(block, Paragraph) or len(block.children) != 1:
        return False
    text = block.children[0]
    if not isinstance(text, Text) or text.location != block.location:
        return False
    old = text.content
    offset = block.location.offset
    if not offset <= start <= end <= offset + len(old):
        return False
    new = source[offset : offset + len(old) + length - (end - start)]
    return (
        new == old[: start - offset] + source[start : start + length] + old[end - offset :]
        and old[:1].isalpha()
        and new[:1].isalpha()
        and all(c.isalnum() or c in " ,.!?-'\u2019:" for c in old + new)
    )


def _can_splice(block: Block) -> bool:
    """Exclude containers with nested parser state or relative child coordinates."""
    if isinstance(block, BlockQuote):
        return (
            len(block.children) == 1
            and isinstance(block.children[0], Paragraph)
            and block.children[0].location == block.location
        )
    return isinstance(block, Paragraph) or (isinstance(block, Heading) and block.style == "atx")


def _find_affected_range(
    blocks: Sequence[Block],
    edit_start: int,
    edit_end: int,
) -> tuple[int | None, int | None]:
    """Find the range of block indices affected by an edit.

    A block is affected if its source range overlaps [edit_start, edit_end).
    If no blocks overlap, expands to the surrounding blocks to handle
    boundary changes (e.g., merging two paragraphs).

    Returns (first_affected, last_affected) or (None, None).

    """
    first: int | None = None
    last: int | None = None

    for i, block in enumerate(blocks):
        block_start = block.location.offset
        block_end = block.location.end_offset

        # Block overlaps with edit range
        if block_start < edit_end and block_end > edit_start:
            if first is None:
                first = i
            last = i

    # If no blocks overlap, the edit is between blocks.
    # Expand to the surrounding blocks to catch boundary effects.
    if first is None:
        prev_idx: int | None = None
        next_idx: int | None = None
        for i, block in enumerate(blocks):
            if block.location.end_offset <= edit_start:
                prev_idx = i
            elif block.location.offset >= edit_end:
                next_idx = i
                break

        if prev_idx is not None:
            first = prev_idx
            last = next_idx if next_idx is not None else prev_idx
        elif next_idx is not None:
            first = next_idx
            last = next_idx

    return first, last


def _shift_node[N: Node](node: N, delta: int, lines: int = 0) -> N:
    """Return a copy of ``node`` with its entire subtree shifted by ``delta``.

    Shifts ``location`` (offset/end_offset) on every node, ``FencedCode``
    ``source_start``/``source_end`` (which index into source text), and
    recurses into every child node held in dataclass fields (single nodes
    and tuples of nodes, including tuples-of-tuples such as ``Table`` rows).

    Uses ``dataclasses.replace`` for clean frozen-dataclass copying.

    """
    if delta == 0 and lines == 0:
        return node

    changes: dict[str, object] = {}

    loc = node.location
    changes["location"] = replace(
        loc,
        offset=loc.offset + delta,
        end_offset=loc.end_offset + delta,
        lineno=loc.lineno + lines,
        end_lineno=loc.end_lineno + lines if loc.end_lineno is not None else None,
    )

    if isinstance(node, FencedCode) and node.content_override is None:
        # source_start/source_end index into the original source text;
        # content_override (nested contexts) holds content directly and
        # is intentionally left untouched.
        changes["source_start"] = node.source_start + delta
        changes["source_end"] = node.source_end + delta

    for field in fields(node):
        if field.name == "location":
            continue
        value = getattr(node, field.name)
        shifted = _shift_field_value(value, delta, lines)
        if shifted is not value:
            changes[field.name] = shifted

    return replace(node, **changes)  # type: ignore[arg-type]


def _shift_field_value(value: object, delta: int, lines: int) -> object:
    """Recursively shift any nodes reachable through a dataclass field value.

    Handles single nodes and (possibly nested) tuples of nodes.  Non-node
    values (strings, ints, options objects, ...) are returned unchanged so
    the caller can skip them via identity comparison.

    """
    if isinstance(value, Node):
        return _shift_node(value, delta, lines)
    if isinstance(value, tuple):
        if not value:
            return value
        shifted_items = tuple(_shift_field_value(item, delta, lines) for item in value)
        # Preserve identity when nothing inside changed.
        if all(a is b for a, b in zip(shifted_items, value, strict=True)):
            return value
        return shifted_items
    return value


def _shift_block_offset(block: Block, delta: int) -> Block:
    """Shift a block and its entire subtree by ``delta``.

    Thin wrapper over :func:`_shift_node` kept for the call-site/test
    surface.  Unlike earlier versions, this adjusts *all* descendant
    locations (inline and nested), not just the top-level block location,
    so incremental results match a full parse.

    """
    return _shift_node(block, delta)


def _adjust_offsets(
    blocks: Sequence[Block],
    delta: int,
) -> tuple[Block, ...]:
    """Shift location offsets of all blocks (and their subtrees) by delta."""
    if delta == 0:
        return tuple(blocks)
    return tuple(_shift_node(b, delta) for b in blocks)

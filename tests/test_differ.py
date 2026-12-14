"""Tests for patitas.differ — AST structural diffing."""

import pytest

from patitas.differ import ASTChange, diff_documents
from patitas.location import SourceLocation
from patitas.nodes import (
    Document,
    FencedCode,
    Heading,
    List,
    ListItem,
    Paragraph,
    Text,
    ThematicBreak,
)

_LOC = SourceLocation(lineno=1, col_offset=0)


def _doc(*children) -> Document:  # type: ignore[no-untyped-def]
    return Document(location=_LOC, children=tuple(children))


def _heading(level: int, text: str) -> Heading:
    return Heading(
        location=_LOC,
        level=level,  # type: ignore[arg-type]
        children=(Text(location=_LOC, content=text),),
    )


def _paragraph(text: str) -> Paragraph:
    return Paragraph(
        location=_LOC,
        children=(Text(location=_LOC, content=text),),
    )


def _code(info: str, content: str) -> FencedCode:
    return FencedCode(
        location=_LOC,
        source_start=0,
        source_end=len(content),
        info=info,
        content_override=content,
    )


def _hr() -> ThematicBreak:
    return ThematicBreak(location=_LOC)


class TestDiffDocuments:
    def test_identical_documents_produce_no_changes(self) -> None:
        doc = _doc(_heading(1, "Hello"), _paragraph("World"))
        assert diff_documents(doc, doc) == ()

    def test_identical_content_different_objects(self) -> None:
        old = _doc(_paragraph("Same content"))
        new = _doc(_paragraph("Same content"))
        assert diff_documents(old, new) == ()

    def test_empty_documents(self) -> None:
        assert diff_documents(_doc(), _doc()) == ()

    def test_added_node_at_end(self) -> None:
        old = _doc(_heading(1, "Title"))
        new = _doc(_heading(1, "Title"), _paragraph("New paragraph"))
        changes = diff_documents(old, new)
        assert len(changes) == 1
        assert changes[0].kind == "added"
        assert changes[0].path == (1,)
        assert changes[0].old_node is None
        assert isinstance(changes[0].new_node, Paragraph)

    def test_removed_node_from_end(self) -> None:
        old = _doc(_heading(1, "Title"), _paragraph("Gone"))
        new = _doc(_heading(1, "Title"))
        changes = diff_documents(old, new)
        assert len(changes) == 1
        assert changes[0].kind == "removed"
        assert changes[0].path == (1,)
        assert isinstance(changes[0].old_node, Paragraph)
        assert changes[0].new_node is None

    def test_modified_same_type(self) -> None:
        old = _doc(_paragraph("Before"))
        new = _doc(_paragraph("After"))
        changes = diff_documents(old, new)
        assert len(changes) == 1
        assert changes[0].kind == "modified"
        assert changes[0].path == (0,)

    def test_type_change_produces_remove_and_add(self) -> None:
        old = _doc(_paragraph("Text"))
        new = _doc(_heading(2, "Now a heading"))
        changes = diff_documents(old, new)
        assert len(changes) == 2
        assert changes[0].kind == "removed"
        assert isinstance(changes[0].old_node, Paragraph)
        assert changes[1].kind == "added"
        assert isinstance(changes[1].new_node, Heading)

    def test_multiple_changes(self) -> None:
        old = _doc(
            _heading(1, "Title"),
            _paragraph("First"),
            _paragraph("Second"),
        )
        new = _doc(
            _heading(1, "Title"),
            _paragraph("Modified"),
            _paragraph("Second"),
            _paragraph("Added"),
        )
        changes = diff_documents(old, new)
        assert len(changes) == 2
        assert changes[0].kind == "modified"
        assert changes[0].path == (1,)
        assert changes[1].kind == "added"
        assert changes[1].path == (3,)

    def test_heading_level_change_is_modified(self) -> None:
        old = _doc(_heading(1, "Title"))
        new = _doc(_heading(2, "Title"))
        changes = diff_documents(old, new)
        assert len(changes) == 1
        assert changes[0].kind == "modified"

    def test_code_block_change(self) -> None:
        old = _doc(_code("python", "print('hello')"))
        new = _doc(_code("python", "print('world')"))
        changes = diff_documents(old, new)
        assert len(changes) == 1
        assert changes[0].kind == "modified"

    def test_all_nodes_removed(self) -> None:
        old = _doc(_heading(1, "A"), _paragraph("B"), _paragraph("C"))
        new = _doc()
        changes = diff_documents(old, new)
        assert len(changes) == 3
        assert all(c.kind == "removed" for c in changes)

    def test_all_nodes_added(self) -> None:
        old = _doc()
        new = _doc(_heading(1, "A"), _paragraph("B"))
        changes = diff_documents(old, new)
        assert len(changes) == 2
        assert all(c.kind == "added" for c in changes)

    def test_thematic_break_to_paragraph(self) -> None:
        old = _doc(_hr())
        new = _doc(_paragraph("Replaced"))
        changes = diff_documents(old, new)
        assert len(changes) == 2
        assert changes[0].kind == "removed"
        assert isinstance(changes[0].old_node, ThematicBreak)
        assert changes[1].kind == "added"
        assert isinstance(changes[1].new_node, Paragraph)

    def test_recursive_diff_keeps_exact_paths_and_ignores_unchanged_siblings(self) -> None:
        from patitas import parse

        old = parse("- alpha\n- beta\n")
        new = parse("- alpha\n- zeta\n")
        changes = diff_documents(old, new, recursive=True)
        assert [(change.kind, change.path) for change in changes] == [
            ("modified", (0,)),
            ("modified", (0, 1)),
            ("modified", (0, 1, 0)),
            ("modified", (0, 1, 0, 0)),
        ]

    def test_recursive_diff_reports_parent_only_for_level_change(self) -> None:
        changes = diff_documents(
            _doc(_heading(1, "Same")), _doc(_heading(2, "Same")), recursive=True
        )
        assert [change.path for change in changes] == [(0,)]

    def test_recursive_diff_reports_nested_change(self) -> None:
        old = _doc(
            List(
                location=_LOC,
                items=(ListItem(location=_LOC, children=(_paragraph("old"),)),),
            )
        )
        new = _doc(
            List(
                location=_LOC,
                items=(ListItem(location=_LOC, children=(_paragraph("new"),)),),
            )
        )

        flat = diff_documents(old, new)
        recursive = diff_documents(old, new, recursive=True)
        assert len(flat) == 1
        assert len(recursive) > 1
        assert any(change.path == (0, 0, 0) for change in recursive)


class TestASTChangeDataclass:
    def test_frozen(self) -> None:
        change = ASTChange(kind="added", path=(0,), old_node=None, new_node=None)
        with pytest.raises(AttributeError):
            change.kind = "removed"  # type: ignore[misc]

    def test_hashable(self) -> None:
        a = ASTChange(kind="added", path=(0,), old_node=None, new_node="x")
        b = ASTChange(kind="added", path=(0,), old_node=None, new_node="x")
        assert a == b
        assert hash(a) == hash(b)
        assert len({a, b}) == 1

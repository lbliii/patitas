"""AST differ — structural diff on Patitas frozen ASTs.

Compares two Patitas Document trees and produces a changeset describing
which nodes were added, removed, or modified. Leverages the fact that
all Patitas AST nodes are frozen dataclasses (hashable, comparable via ==).

The differ uses a known-schema structural diff (not generic tree edit distance)
with fast-path skipping of unchanged subtrees.

Example:
    from patitas import parse
    from patitas.differ import diff_documents

    old_doc = parse("# Hello\\nWorld")
    new_doc = parse("# Hello\\nUpdated world")

    changes = diff_documents(old_doc, new_doc)
    for change in changes:
        print(f"{change.kind} at {change.path}")

Thread Safety:
    diff_documents is a pure function — safe to call from any thread.

"""

from dataclasses import dataclass
from typing import Literal, cast

from patitas.nodes import Block, Document


@dataclass(frozen=True, slots=True)
class ASTChange:
    """A single change between two AST trees.

    Attributes:
        kind: Type of change — added, removed, or modified.
        path: Position in the tree as a tuple of child indices.
            Example: (2, 0) means "third child of root, first child of that".
        old_node: The node before the change (None for additions).
        new_node: The node after the change (None for removals).

    """

    kind: Literal["added", "removed", "modified"]
    path: tuple[int, ...]
    old_node: object | None
    new_node: object | None


def diff_documents(
    old: Document,
    new: Document,
    *,
    recursive: bool = False,
) -> tuple[ASTChange, ...]:
    """Structural diff on two Patitas Document trees.

    Returns a tuple of ASTChange objects describing the differences.
    Shared nodes are skipped by identity. Separate nodes use structural
    equality, including their source coordinates. Fenced code may store
    offsets alone. Callers tracking source changes also need to compare
    the backing text when those offsets are unchanged.

    Algorithm:
        1. Walk both trees in parallel by child index (positional comparison).
        2. For each position, compare nodes via ``==``.
        3. If equal, skip the subtree (fast path — frozen nodes).
        4. If different types, emit removed + added.
        5. If same type but different content, emit modified.
        6. Handle length mismatches (trailing adds/removes).

    This is NOT a generic tree edit distance (which is NP-hard).
    It's a positional diff on a known schema where children are
    ordered tuples, not arbitrary sets.

    """
    changes: list[ASTChange] = []
    _diff_children(old.children, new.children, (), changes, recursive=recursive)
    return tuple(changes)


def _diff_children(
    old_children: tuple[Block, ...],
    new_children: tuple[Block, ...],
    parent_path: tuple[int, ...],
    changes: list[ASTChange],
    *,
    recursive: bool,
) -> None:
    """Recursively diff ordered child tuples.

    Walks both tuples by index. For positions beyond one tuple's length,
    emits additions or removals as appropriate.

    """
    max_len = max(len(old_children), len(new_children))

    for i in range(max_len):
        path = (*parent_path, i)

        if i >= len(old_children):
            # New node added at end
            changes.append(
                ASTChange(kind="added", path=path, old_node=None, new_node=new_children[i])
            )
        elif i >= len(new_children):
            # Old node removed from end
            changes.append(
                ASTChange(kind="removed", path=path, old_node=old_children[i], new_node=None)
            )
        elif old_children[i] is new_children[i] or old_children[i] == new_children[i]:
            continue
        elif type(old_children[i]) is type(new_children[i]):
            # Same type, different content — modified
            old_node = old_children[i]
            new_node = new_children[i]
            changes.append(
                ASTChange(
                    kind="modified",
                    path=path,
                    old_node=old_node,
                    new_node=new_node,
                )
            )
            if recursive:
                _diff_nested(old_node, new_node, path, changes)
        else:
            # Different types at same position — remove old, add new
            changes.append(
                ASTChange(kind="removed", path=path, old_node=old_children[i], new_node=None)
            )
            changes.append(
                ASTChange(kind="added", path=path, old_node=None, new_node=new_children[i])
            )


def _child_blocks(node: Block) -> tuple[Block, ...]:
    """Extract direct child blocks for supported container nodes."""
    if hasattr(node, "children"):
        children = node.children
        if isinstance(children, tuple) and all(hasattr(item, "location") for item in children):
            return cast("tuple[Block, ...]", children)
    if hasattr(node, "items"):
        items = node.items
        if isinstance(items, tuple):
            return cast("tuple[Block, ...]", items)
    return ()


def _diff_nested(
    old_node: Block,
    new_node: Block,
    parent_path: tuple[int, ...],
    changes: list[ASTChange],
) -> None:
    """Recursively diff nested block children for finer-grained invalidation."""
    old_children = _child_blocks(old_node)
    new_children = _child_blocks(new_node)
    if not old_children and not new_children:
        return

    # The parents already compared unequal. Compare children directly
    # instead of hashing both entire subtrees again at each depth.
    _diff_children(old_children, new_children, parent_path, changes, recursive=True)

"""AST serialization — JSON round-trip for Patitas AST nodes.

Converts typed AST nodes to/from JSON-compatible dicts. Useful for:
- Caching parsed ASTs to disk (Bengal incremental builds)
- Sending AST diffs over the wire (Purr SSE)
- Debugging and inspection

All output is deterministic (sorted keys) for cache-key stability.

Example:
    from patitas import parse
    from patitas.serialization import to_json, from_json

    doc = parse("# Hello **World**")
    json_str = to_json(doc)
    restored = from_json(json_str)
    assert doc == restored

Thread Safety:
    All functions are pure — safe to call from any thread.

"""

import json
from dataclasses import fields
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from patitas.directives.options import DirectiveOptions
from patitas.location import SourceLocation
from patitas.nodes import (
    BlockQuote,
    CodeSpan,
    Directive,
    Document,
    Emphasis,
    FencedCode,
    FootnoteDef,
    FootnoteRef,
    Heading,
    HtmlBlock,
    HtmlInline,
    Image,
    IndentedCode,
    LineBreak,
    Link,
    List,
    ListItem,
    Math,
    MathBlock,
    Node,
    Paragraph,
    Role,
    SoftBreak,
    Strikethrough,
    Strong,
    Table,
    TableCell,
    TableRow,
    Text,
    ThematicBreak,
)

if TYPE_CHECKING:
    from patitas.directives.registry import DirectiveRegistry

# Registry of node type names to classes for deserialization
_NODE_TYPES: dict[str, type[Node]] = {
    "Document": Document,
    "Heading": Heading,
    "Paragraph": Paragraph,
    "FencedCode": FencedCode,
    "IndentedCode": IndentedCode,
    "BlockQuote": BlockQuote,
    "List": List,
    "ListItem": ListItem,
    "ThematicBreak": ThematicBreak,
    "HtmlBlock": HtmlBlock,
    "Directive": Directive,
    "Table": Table,
    "TableRow": TableRow,
    "TableCell": TableCell,
    "MathBlock": MathBlock,
    "FootnoteDef": FootnoteDef,
    "Text": Text,
    "Emphasis": Emphasis,
    "Strong": Strong,
    "Strikethrough": Strikethrough,
    "Link": Link,
    "Image": Image,
    "CodeSpan": CodeSpan,
    "LineBreak": LineBreak,
    "SoftBreak": SoftBreak,
    "HtmlInline": HtmlInline,
    "Role": Role,
    "Math": Math,
    "FootnoteRef": FootnoteRef,
}


def _wire_fields(cls: type[Node]) -> tuple[str, ...]:
    return tuple(f.name for f in fields(cls) if f.name != "_settings")


# Immutable schema only. Do not retain extension types or documents.
_NODE_FIELDS = MappingProxyType({cls: _wire_fields(cls) for cls in _NODE_TYPES.values()})


def to_dict(node: Node) -> dict[str, Any]:
    """Convert an AST node to a JSON-compatible dict.

    Includes a ``_type`` discriminator field for deserialization.
    Recursively serializes child nodes and SourceLocation objects.

    Args:
        node: Any Patitas AST node.

    Returns:
        Dict with ``_type`` and all node fields.

    """
    result: dict[str, Any] = {"_type": type(node).__name__}

    names = _NODE_FIELDS.get(type(node))
    if names is None:
        names = _wire_fields(type(node))
    for name in names:
        result[name] = _serialize_value(getattr(node, name), name)

    return result


def _serialize_value(value: Any, field_name: str = "") -> Any:
    """Serialize a single field value."""
    if isinstance(value, Node):
        return to_dict(value)
    if isinstance(value, SourceLocation):
        return {
            "_type": "SourceLocation",
            "lineno": value.lineno,
            "col_offset": value.col_offset,
            "offset": value.offset,
            "end_offset": value.end_offset,
            "end_lineno": value.end_lineno,
            "end_col_offset": value.end_col_offset,
            "source_file": value.source_file,
        }
    if isinstance(value, DirectiveOptions):
        return {
            "_type": "DirectiveOptions",
            **{f.name: getattr(value, f.name) for f in fields(value)},
        }
    if isinstance(value, tuple):
        return [_serialize_value(item, field_name) for item in value]
    if isinstance(value, frozenset):
        return sorted(value)
    # Primitives: str, int, float, bool, None
    return value


def from_dict(data: dict[str, Any], *, directive_registry: DirectiveRegistry | None = None) -> Node:
    """Reconstruct a typed AST node from a dict.

    Uses the ``_type`` discriminator to determine the node class.
    Recursively deserializes child nodes and SourceLocation objects.

    Args:
        data: Dict with ``_type`` and node fields (as produced by to_dict).
        directive_registry: Trusted handlers for restoring typed options.

    Returns:
        Typed AST node (frozen dataclass).

    Raises:
        ValueError: If ``_type`` is missing or unknown.

    """
    type_name = data.get("_type")
    if type_name is None:
        msg = "Missing '_type' field in serialized node"
        raise ValueError(msg)

    node_cls = _NODE_TYPES.get(type_name)
    if node_cls is None:
        msg = f"Unknown node type: {type_name!r}"
        raise ValueError(msg)

    kwargs: dict[str, Any] = {}
    for name in _NODE_FIELDS[node_cls]:
        if name not in data:
            continue
        raw = data[name]
        if (
            node_cls is Directive
            and name == "options"
            and isinstance(raw, dict)
            and raw.get("_type") == "DirectiveOptions"
            and (directive_registry is not None or len(raw) > 1)
        ):
            # The existing wire format labels every options subclass DirectiveOptions.
            # Recover built-in types by directive name, never by importing from input.
            from patitas.directives.registry import _registry_for_profile

            registry = (
                directive_registry
                if directive_registry is not None
                else _registry_for_profile("patitas")
            )
            handler = registry.get(data["name"])
            if handler is not None:
                kwargs[name] = handler.options_class(
                    **{key: value for key, value in raw.items() if key != "_type"}
                )
                continue
        kwargs[name] = _deserialize_value(raw, directive_registry)

    return node_cls(**kwargs)


def _deserialize_value(value: Any, registry: DirectiveRegistry | None) -> Any:
    """Deserialize a single field value."""
    if isinstance(value, dict):
        type_name = value.get("_type")
        if type_name == "SourceLocation":
            return SourceLocation(
                lineno=value["lineno"],
                col_offset=value["col_offset"],
                offset=value.get("offset", 0),
                end_offset=value.get("end_offset", 0),
                end_lineno=value.get("end_lineno"),
                end_col_offset=value.get("end_col_offset"),
                source_file=value.get("source_file"),
            )
        if type_name == "DirectiveOptions":
            opts = {k: v for k, v in value.items() if k != "_type"}
            return DirectiveOptions(**opts)
        if type_name is not None:
            return from_dict(value, directive_registry=registry)
        return value
    if isinstance(value, list):
        return tuple(_deserialize_value(item, registry) for item in value)
    return value


# Only built-in field names and type discriminators are static. Encode all
# document content with the same JSON rules as the public dictionary path.
_JSON_LAYOUTS = MappingProxyType(
    {
        cls: (
            '{"_type": ' + json.dumps(name),
            tuple((", " + json.dumps(key) + ": ", key) for key in sorted(_NODE_FIELDS[cls])),
        )
        for name, cls in _NODE_TYPES.items()
    }
)


class _CompactEncoder:
    """Emit the sorted wire format without materializing a parallel AST."""

    __slots__ = ("_encode", "_last_location", "_location_json", "parts")

    def __init__(self) -> None:
        self.parts: list[str] = []
        self._encode = json.JSONEncoder(sort_keys=True).encode
        self._last_location: SourceLocation | None = None
        self._location_json = ""

    def write(self, node: Node) -> None:
        append = self.parts.append
        layout = _JSON_LAYOUTS.get(type(node))
        if layout is None:
            # Extension dataclasses may add arbitrary JSON-compatible fields.
            append(self._encode(to_dict(node)))
            return
        prefix, entries = layout
        append(prefix)
        for label, name in entries:
            append(label)
            value = getattr(node, name)
            if type(value) is str:
                append(self._encode(value))
            elif value is None:
                append("null")
            elif type(value) is SourceLocation:
                # Inline siblings and table cells often share one frozen span.
                if value is not self._last_location:
                    self._location_json = self._encode(_serialize_value(value))
                    self._last_location = value
                append(self._location_json)
            elif type(value) is tuple:
                append("[")
                for index, item in enumerate(value):
                    if index:
                        append(", ")
                    if isinstance(item, Node):
                        self.write(item)
                    else:
                        append(self._encode(_serialize_value(item)))
                append("]")
            elif type(value) is bool:
                append("true" if value else "false")
            elif type(value) is int:
                append(str(value))
            else:
                append(self._encode(_serialize_value(value)))
        append("}")


def to_json(doc: Document, *, indent: int | None = None) -> str:
    """Serialize a Document AST to a JSON string.

    Output is deterministic (sorted keys) for cache-key stability.

    Args:
        doc: Document to serialize.
        indent: JSON indentation level (None for compact).

    Returns:
        JSON string.

    """
    if indent is not None:
        return json.dumps(to_dict(doc), sort_keys=True, indent=indent)
    encoder = _CompactEncoder()
    encoder.write(doc)
    return "".join(encoder.parts)


def from_json(data: str, *, directive_registry: DirectiveRegistry | None = None) -> Document:
    """Deserialize a Document AST from a JSON string.

    Args:
        data: JSON string (as produced by to_json).
        directive_registry: Trusted handlers for restoring typed options.

    Returns:
        Document AST node.

    Raises:
        ValueError: If the JSON doesn't represent a Document.

    """
    raw = json.loads(data)
    node = from_dict(raw, directive_registry=directive_registry)
    if not isinstance(node, Document):
        msg = f"Expected Document, got {type(node).__name__}"
        raise ValueError(msg)
    return node

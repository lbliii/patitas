"""Portable reader content from YAML front matter, independent of site templates."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from patitas._commonmark import _Export

_CHANGES = frozenset({"added", "changed", "deprecated", "removed", "fixed", "security"})
_METADATA = frozenset(
    {"tags", "keywords", "search_keywords", "cascade", "menu", "notebook", "aliases"}
)


def _bullet(text: str) -> str:
    return "- " + text.replace("\n", "\n  ")


def _profile(export: _Export, profile: dict, field: str) -> str:
    """Group named sections and keep each record's labels and lists together."""
    seen: set[int] = set()

    def rows(value: object, key: str = "", depth: int = 0) -> str:
        if isinstance(value, (str, int, float, date)):
            text = str(value).strip()
            if key in {"url", "website"} or text.startswith(("https://", "http://")):
                return export.link(text, text)
            return export.inline(text)
        # YAML may reference a collection repeatedly or even point back to itself.
        if not isinstance(value, (dict, list)) or depth > 8 or id(value) in seen:
            export.warn(f"unsupported or repeated structure in front matter {field!r}")
            return ""
        seen.add(id(value))
        if isinstance(value, list):
            items = []
            for item in value:
                body = rows(item, depth=depth + 1)
                if body:
                    # The first label identifies the record. Nest the other labels under it.
                    items.append(
                        _bullet(body.removeprefix("- ") if isinstance(item, dict) else body)
                    )
            return "\n".join(items)
        parts = []
        for name, item in value.items():
            if not isinstance(name, str):
                export.warn(f"unsupported label in front matter {field!r}")
                continue
            if name == "icon":
                continue
            body = rows(item, name, depth + 1)
            if not body:
                continue
            label = {"github": "GitHub", "url": "URL"}.get(
                name, name.replace("_", " ").capitalize()
            )
            if depth == 0 and isinstance(item, list):
                parts.append(f"\n## {label}\n\n{body}")
            elif isinstance(item, (list, dict)):
                parts.append(_bullet(f"**{label}**\n{body}"))
            else:
                parts.append(_bullet(f"**{label}** — {body}"))
        return "\n".join(parts).strip()

    return rows(profile)


def render_fields(export: _Export, metadata: dict, header: str, *, empty: bool) -> str:
    """Render known fields in source order. Flag other collections without exposing values."""
    lines = {
        line.partition(":")[0].strip("'\""): number
        for number, line in enumerate(header.splitlines(), 2)
        if line and not line[0].isspace() and ":" in line
    }
    blocks = []
    for name, value in metadata.items():
        if name in _METADATA or value is None:
            continue
        export.line = lines.get(name, 1)
        unsupported = f"unsupported front matter {name!r}, review the original"
        if name == "bio" or (name == "description" and empty):
            if isinstance(value, str):
                blocks.append(export.inline(value.strip()))
            else:
                export.warn(unsupported)
        elif name in {"resume", "social"}:
            if isinstance(value, dict):
                blocks.append(_profile(export, value, name))
            else:
                export.warn(unsupported)
        elif name == "cta_buttons" and isinstance(value, list):
            buttons = []
            for button in value:
                if isinstance(button, dict):
                    label, url = button.get("text"), button.get("url")
                    if (
                        isinstance(label, str)
                        and label.strip()
                        and isinstance(url, str)
                        and url.strip()
                    ):
                        buttons.append(_bullet(export.link(label.strip(), url)))
                        continue
                export.warn(unsupported)
            blocks.append("\n".join(buttons))
        elif name in _CHANGES and isinstance(value, list):
            items = []
            for item in value:
                if isinstance(item, str) and item.strip():
                    items.append(_bullet(export.inline(item.strip())))
                else:
                    export.warn(unsupported)
            if items:
                blocks.append(f"## {name.capitalize()}\n\n" + "\n".join(items))
        elif (
            name == "cta_buttons"
            or isinstance(value, (list, dict, set))
            or (name in _CHANGES and isinstance(value, str))
        ):
            export.warn(unsupported)
    return "\n\n".join(block for block in blocks if block)

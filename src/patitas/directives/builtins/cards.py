"""Profile-local card lists. Only the first link and its trailing attributes are special."""

import re
from dataclasses import dataclass, replace
from html import escape
from typing import TYPE_CHECKING

from patitas.directives.contracts import CARDS_CONTRACT
from patitas.directives.decorator import directive
from patitas.directives.options import DirectiveOptions
from patitas.nodes import Directive, LineBreak, Link, List, Paragraph, SoftBreak
from patitas.sanitize import _scheme_allowed
from patitas.text import extract_text

if TYPE_CHECKING:
    from patitas.nodes import Block
    from patitas.stringbuilder import StringBuilder

_SCHEMES = frozenset({"http", "https", "mailto", "tel"})
_KEY = re.compile(r"([a-z][a-z0-9_-]*)=")
_BARE = re.compile(r"[\w-]+")


@dataclass(frozen=True, slots=True)
class CardOptions(DirectiveOptions):
    link: str = ""
    icon: str = ""
    badge: str = ""
    description: str = ""


@dataclass(frozen=True, slots=True)
class CardsOptions(DirectiveOptions):
    columns: str = ""
    gap: str = ""


@directive("cards", options=CardsOptions, contract=CARDS_CONTRACT)
def Cards(node: Directive[CardsOptions], children: str, sb: StringBuilder) -> None:
    attrs = "".join(
        f' data-{key}="{escape(value)}"'
        for key, value in (("columns", node.options.columns), ("gap", node.options.gap))
        if value
    )
    sb.append(f'<div class="cards"{attrs}>\n')
    if node.title:
        sb.append(f'<p class="cards-title">{escape(node.title)}</p>\n')
    sb.append(children).append("</div>\n")


@directive("card", options=CardOptions)
def Card(node: Directive[CardOptions], children: str, sb: StringBuilder) -> None:
    opts = node.options
    icon = f' data-icon="{escape(opts.icon)}"' if opts.icon else ""
    sb.append(f'<article class="card"{icon}>\n')
    label = escape(node.title or opts.link)
    if opts.link and _scheme_allowed(opts.link, _SCHEMES):
        label = f'<a href="{escape(opts.link)}">{label}</a>'
    if opts.badge:
        label += f' <span class="badge">{escape(opts.badge)}</span>'
    if label:
        sb.append(f'<p class="card-title">{label}</p>\n')
    if opts.description:
        sb.append(f"<p>{escape(opts.description)}</p>\n")
    sb.append(children).append("</article>\n")


class InvalidOptions(ValueError):
    def __init__(self, column: int, message: str):
        self.column = column
        super().__init__(message)


def card_header(line: str) -> tuple[str, dict[str, str]]:
    """Read a single bullet header, before Markdown consumes backslash escapes."""
    from patitas.parsing.inline.links import _find_closing_bracket, _parse_inline_link

    header = line.rstrip()

    start = header.find("[")
    end = _find_closing_bracket(header, start + 1) if start >= 0 else -1
    parsed = (
        _parse_inline_link(header, end + 1)
        if end >= 0 and header.startswith("(", end + 1)
        else None
    )
    if (
        not parsed
        or not parsed[0]
        or parsed[1] is not None
        or not header[start + 1 : end].strip()
        or not _scheme_allowed(parsed[0], _SCHEMES)
    ):
        raise InvalidOptions(1, "Expected an inline link with a destination and no tooltip")
    split = parsed[2]
    if split == len(header):
        return header, {}
    if not header.startswith(" {", split):
        raise InvalidOptions(split + 1, "Unexpected text after card link")
    i = split + 2
    fields: dict[str, str] = {}
    while i < len(header):
        key = _KEY.match(header, i)
        if not key or key[1] not in ("icon", "badge", "description") or key[1] in fields:
            raise InvalidOptions(i + 1, "Expected a unique icon, badge or description option")
        i = key.end()
        if header.startswith('"', i):
            opening = i
            i += 1
            chars: list[str] = []
            while i < len(header) and header[i] != '"':
                if header[i] == "\\" and i + 1 < len(header) and header[i + 1] in ('"', "\\"):
                    i += 1
                chars.append(header[i])
                i += 1
            if i == len(header):
                raise InvalidOptions(opening + 1, f"Unclosed {key[1]} value")
            value = "".join(chars)
            i += 1
        else:
            word = _BARE.match(header, i)
            if not word:
                raise InvalidOptions(i + 1, "Expected a value or a double-quoted string")
            value = word[0]
            i = word.end()
        fields[key[1]] = value
        if header[i : i + 1] == "}" and i + 1 == len(header):
            return header[:split], fields
        if not header.startswith(" ", i):
            break
        while i < len(header) and header[i] == " ":
            i += 1
    raise InvalidOptions(i + 1, "Malformed card options")


def lower_cards(children: list[Block], source: str) -> list[Block]:
    """Keep the existing Markdown list parser in charge of nesting and links."""
    from patitas.directives.builtins.grouping import InvalidGroup

    if all(isinstance(c, Directive) and c.name == "card" for c in children):
        return children
    if len(children) != 1 or not isinstance(children[0], List) or children[0].ordered:
        raise InvalidGroup(children[0].location, "Expected linked bullets or explicit cards")
    result: list[Block] = []
    for item in children[0].items:
        loc = item.location
        body = list(item.children)
        if not body or not isinstance(body[0], Paragraph) or item.checked is not None:
            raise InvalidGroup(loc, "Expected a linked card title")
        para = body[0]
        parts = para.children
        if not parts or not isinstance(parts[0], Link) or not parts[0].url:
            raise InvalidGroup(loc, "Expected a linked title with a destination")
        link = parts[0]
        title = extract_text(link)
        if not title.strip() or link.title is not None or not _scheme_allowed(link.url, _SCHEMES):
            raise InvalidGroup(
                loc, "Use a labeled link with a supported destination and no tooltip"
            )
        end = source.find("\n", loc.offset)
        if end < 0:
            end = len(source)
        line = source[loc.offset : end]
        try:
            header, attrs = card_header(line)
        except InvalidOptions as exc:
            raise InvalidGroup(
                replace(
                    loc,
                    col_offset=loc.col_offset + exc.column - 1,
                    offset=loc.offset + exc.column - 1,
                ),
                str(exc),
            ) from exc
        cut = next(
            (i for i, x in enumerate(parts) if isinstance(x, (SoftBreak, LineBreak))), len(parts)
        )
        if (
            (cut > 1 and not attrs)
            or not header.endswith(")")
            or not header.lstrip().startswith(("- [", "* [", "+ ["))
        ):
            raise InvalidGroup(loc, "Use one inline link and optional attributes on the card line")
        if cut < len(parts) - 1:
            body[0] = replace(para, children=parts[cut + 1 :])
        else:
            body.pop(0)
        where = replace(
            loc, end_offset=end, end_lineno=loc.lineno, end_col_offset=loc.col_offset + len(line)
        )
        result.append(
            Directive(
                location=where,
                name="card",
                title=title,
                options=CardOptions(link=link.url, **attrs),
                children=tuple(body),
            )
        )
    return result

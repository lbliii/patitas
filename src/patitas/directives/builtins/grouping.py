"""Group direct peer headings only. Nested containers are already parsed blocks."""

import re
from dataclasses import asdict
from html import escape
from typing import TYPE_CHECKING, ClassVar

from patitas.directives.builtins.tabs import TabItemOptions, TabSetDirective
from patitas.directives.contracts import STEP_CONTRACT, STEPS_CONTRACT
from patitas.directives.decorator import directive
from patitas.directives.options import DirectiveOptions
from patitas.nodes import (
    Directive,
    Emphasis,
    FencedCode,
    Heading,
    HtmlInline,
    Image,
    Inline,
    Link,
    Strikethrough,
    Strong,
)
from patitas.text import extract_text

if TYPE_CHECKING:
    from patitas.directives.registry import DirectiveRegistry
    from patitas.location import SourceLocation
    from patitas.nodes import Block
    from patitas.stringbuilder import StringBuilder


class InvalidGroup(ValueError):
    def __init__(self, location: SourceLocation, message: str):
        self.location = location
        super().__init__(message)


@directive("steps", contract=STEPS_CONTRACT)
def Steps(node: Directive, children: str, sb: StringBuilder) -> None:
    if node.title:
        sb.append(f'<p class="steps-title">{escape(node.title)}</p>\n')
    sb.append('<ol class="steps">\n').append(children).append("</ol>\n")


@directive("step", contract=STEP_CONTRACT)
def Step(node: Directive, children: str, sb: StringBuilder) -> None:
    sb.append('<li class="step">')
    if node.title:
        sb.append(f'<p class="step-title">{escape(node.title)}</p>\n')
    sb.append(children).append("</li>\n")


class CodeTabs(TabSetDirective):
    names: ClassVar[tuple[str, ...]] = ("code-tabs",)
    token_type: ClassVar[str] = "code_tabs"


_TITLE = re.compile(r"""(?:^|\s)title=(?:"([^"]+)"|'([^']+)'|(\S+))""")


def _panel(group: str, title: str, loc: SourceLocation, body: list[Block]) -> Directive:
    step = group == "steps"
    return Directive(
        location=loc,
        name="step" if step else "tab-item",
        title=title,
        options=DirectiveOptions() if step else TabItemOptions(),
        children=tuple(body),
    )


def _has_rich_label(items: tuple[Inline, ...]) -> bool:
    for item in items:
        if isinstance(item, (Link, Image, HtmlInline)):
            return True
        if isinstance(item, (Strong, Emphasis, Strikethrough)) and _has_rich_label(item.children):
            return True
    return False


def plain_label(items: tuple[Inline, ...]) -> str | None:
    """Keep rich explicit labels literal when extracting text would discard a link."""
    if _has_rich_label(items):
        return None
    return "".join(extract_text(item) for item in items).strip()


def lower_group(name: str, children: list[Block], source: str) -> list[Block]:
    """Convert approved shorthand to the same directives used by explicit bodies."""
    if name == "cards":
        from patitas.directives.builtins.cards import lower_cards

        return lower_cards(children, source)
    result: list[Block] = []
    if name == "code-tabs":
        for code in children:
            if not isinstance(code, FencedCode) or not (m := _TITLE.search(code.info or "")):
                raise InvalidGroup(code.location, "Expected a titled code fence")
            result.append(_panel(name, next(v for v in m.groups() if v), code.location, [code]))
        return result

    explicit = ("step",) if name == "steps" else ("tab", "tab-item")
    if all(isinstance(c, Directive) and c.name in explicit for c in children):
        return children
    first = children[0]
    if not isinstance(first, Heading) or first.style != "atx":
        raise InvalidGroup(
            first.location, "Start the group with a heading or use explicit children"
        )
    label = ""
    loc = first.location
    body: list[Block] = []
    for child in children:
        if isinstance(child, Directive) and child.name in explicit:
            raise InvalidGroup(child.location, "Do not mix peer headings and explicit children")
        if not isinstance(child, Heading) or child.level > first.level:
            body.append(child)
            continue
        if child.level < first.level or child.style != "atx":
            raise InvalidGroup(
                child.location, "Expected a peer ATX heading or a deeper body heading"
            )
        text = plain_label(child.children)
        if child.explicit_id or text is None:
            raise InvalidGroup(child.location, "Keep anchors, links and HTML in the body")
        if label:
            result.append(_panel(name, label, loc, body))
            body = []
        label = text
        loc = child.location
        if not label:
            raise InvalidGroup(loc, "Expected a nonempty label")
    result.append(_panel(name, label, loc, body))
    return result


def lower_registered_group(
    name: str,
    children: list[Block],
    source: str,
    registry: DirectiveRegistry,
    labels: dict[int, str] | None,
) -> list[Block]:
    """Use the registry's native child types before validating the group contract."""
    from patitas.errors import DirectiveContractError
    from patitas.nodes import List

    # Explicit directives already ran their handlers. Leave legacy validation intact.
    if not any(isinstance(child, (Heading, List)) for child in children):
        return children
    try:
        lowered = lower_group(name, children, source)
    except InvalidGroup as exc:
        raise DirectiveContractError(name, str(exc), exc.location.lineno) from exc

    result: list[Block] = []
    for item in lowered:
        assert isinstance(item, Directive)
        handler = registry.get(item.name)
        if handler is None:
            raise DirectiveContractError(name, f"Missing {item.name} handler", item.location.lineno)
        raw = {k: v for k, v in asdict(item.options).items() if isinstance(v, str) and v}
        result.append(
            handler.parse(
                name=item.name,
                title=labels.get(item.location.offset, item.title) if labels else item.title,
                location=item.location,
                options=handler.options_class.from_raw(raw),
                content="",
                children=item.children,
            )
        )
    return result

"""Serialize normalized Markdown as a PMD 0.1 document, without a layout engine."""

import base64
import re
from urllib.parse import quote, urljoin, urlsplit

import patitas as p

from ._commonmark import _RUN, _Export
from .sanitize import _scheme_allowed

_STYLE = """%PMD:style
@font-face {
  font-family: "Document"; src: url(asset:regular); font-weight: 400; font-style: normal;
}
body { font-family: "Document"; font-size: 11pt; }
h1, h2, h3, h4, h5, h6, th, strong, em, code, pre {
  font-family: "Document"; font-weight: 400; font-style: normal;
}
%PMD:asset regular font/ttf base64
"""


def _text(value: str) -> str:
    # A literal must never become a PMD directive, attribute or section marker.
    value = value.replace("\r", " ").replace("\n", " ")
    escaped = re.sub(r"([\\*`\[\]{}|])", r"\\\1", value)
    return re.sub(r"^(?=%PMD:|#{1,6} |>|- |\+ |---$|:::? )", r"\\", escaped)


def _ticks(value: str, minimum: int) -> str:
    width = max((len(m[0]) for m in _RUN.finditer(value)), default=0)
    return "`" * max(minimum, width + 1)


class _Writer:
    def __init__(self, export: _Export, source: str, base_url: str) -> None:
        self.export = export
        self.source = source
        self.base_url = base_url
        self.anchors: dict[int, str] = {}
        self.ids: set[str] = set()

    def warn(self, node: p.Block | p.Inline, message: str) -> None:
        self.export.line = node.location.lineno
        self.export.warn("PMD: " + message)

    def link(self, node: p.Image | p.Link) -> str:
        if isinstance(node, p.Image):
            self.warn(node, "image replaced by its description or link")
            label = _text(node.alt or "Image")
        else:
            label = self.inline(node.children)
        url = node.url
        if url.startswith("#") and url[1:] in self.ids:
            return f"[{label}]({url})"
        if not _scheme_allowed(url, frozenset({"http", "https", "mailto"})):
            self.warn(node, "unsafe link reduced to its label")
            return label
        prefix = self.export.base_path.rstrip("/")
        if (
            prefix
            and url.startswith("/")
            and not url.startswith(("//", prefix + "/"))
            and url.partition("#")[0].partition("?")[0] != prefix
        ):
            url = prefix + url
        try:
            target = urljoin(self.base_url, url)
            parts = urlsplit(target)
            if (parts.scheme in {"https", "http"} and parts.hostname) or (
                parts.scheme == "mailto" and parts.path
            ):
                encoded = quote(target, safe=":/?#@!$&'+,;=%~-._")
                return f"[{label}]({encoded})"
        except ValueError:
            self.warn(node, "malformed link reduced to its label")
            return label
        self.warn(node, "unsafe or unresolved link reduced to its label")
        return label

    def inline(self, nodes: tuple[p.Inline, ...]) -> str:
        out = []
        for node in nodes:
            if isinstance(node, p.Text):
                out.append(_text(node.content))
            elif isinstance(node, (p.Link, p.Image)):
                out.append(self.link(node))
            elif isinstance(node, (p.Strong, p.Emphasis)):
                marker = "**" if isinstance(node, p.Strong) else "*"
                out.append(marker + self.inline(node.children) + marker)
            elif isinstance(node, p.CodeSpan):
                ticks = _ticks(node.code, 1)
                pad = " " if node.code.startswith("`") or node.code.endswith("`") else ""
                out.append(ticks + pad + node.code + pad + ticks)
            elif isinstance(node, p.SoftBreak):
                out.append(" ")
            elif isinstance(node, p.LineBreak):
                out.append("\\\n")
            elif isinstance(node, p.Role):
                self.warn(node, f"unresolved {node.name} role kept as text")
                out.append(_text("{" + node.name + "}`" + node.content + "`"))
            elif isinstance(node, p.HtmlInline):
                self.warn(node, "inline HTML kept as literal text")
                out.append(_text(" ".join(node.html.splitlines())))
            else:
                raise ValueError(
                    f"unsupported PMD inline {type(node).__name__} at line {node.location.lineno}"
                )
        return "".join(out)

    def blocks(self, nodes: tuple[p.Block, ...]) -> str:
        return "\n\n".join(self.block(node) for node in nodes)

    def block(self, node: p.Block) -> str:
        if isinstance(node, p.Heading):
            anchor = self.anchors.get(id(node))
            suffix = " {#" + anchor + "}" if anchor else ""
            return "#" * node.level + " " + self.inline(node.children) + suffix
        if isinstance(node, p.Paragraph):
            # Escaped source punctuation can be split across adjacent text nodes.
            paragraph = re.sub(
                r"^(?=#{1,6} |>|- |\+ |---$|::)", r"\\", self.inline(node.children), flags=re.M
            )
            return re.sub(r"^([0-9]{1,9})\. ", r"\1\\. ", paragraph, flags=re.M)
        if isinstance(node, p.ThematicBreak):
            return "---"
        if isinstance(node, p.BlockQuote):
            return "\n".join(
                ("> " + line if line else ">") for line in self.blocks(node.children).split("\n")
            )
        if isinstance(node, p.List):
            items = []
            for index, item in enumerate(node.items):
                marker = f"{min(node.start + index, 999999999)}. " if node.ordered else "- "
                body = self.blocks(item.children)
                items.append(marker + body.replace("\n", "\n" + " " * len(marker)))
            return "\n".join(items)
        if isinstance(node, (p.FencedCode, p.IndentedCode, p.HtmlBlock)):
            info = ""
            if isinstance(node, p.FencedCode):
                code = node.get_code(self.source)
                info = node.info or ""
            elif isinstance(node, p.IndentedCode):
                code = node.code
            else:
                self.warn(node, "HTML block kept as literal code")
                code = node.html
            ticks = _ticks(code, 3)
            code = re.sub(r"^(?=\\*%PMD:)", r"\\", code.removesuffix("\n"), flags=re.M)
            return f"{ticks}{info}\n{code}\n{ticks}"
        if isinstance(node, p.Table):
            align = {None: "---", "left": ":---", "center": ":---:", "right": "---:"}
            rows = []
            for row in (*node.head, *node.body):
                cells = [re.sub(r"(?<!\\)\|", r"\\|", self.inline(c.children)) for c in row.cells]
                rows.append("| " + " | ".join(cells) + " |")
            rows.insert(len(node.head), "| " + " | ".join(align[a] for a in node.alignments) + " |")
            return "\n".join(rows)
        raise ValueError(
            f"unsupported PMD block {type(node).__name__} at line {node.location.lineno}"
        )

    def render(self, title: str, font: bytes | None) -> str:
        doc = p.Markdown(plugins=["table"]).parse(self.source)
        for node in doc.children:
            if isinstance(node, p.Heading):
                text = p.extract_text(node, source=self.source).strip()
                if not title and node.level == 1:
                    title = text
                anchor = node.explicit_id or re.sub(r"[^a-z0-9-]+", "-", text.lower()).strip("-")
                if re.fullmatch("[a-z][a-z0-9-]*", anchor) and anchor not in self.ids:
                    self.anchors[id(node)] = anchor
                    self.ids.add(anchor)
                elif node.explicit_id:
                    self.warn(node, "duplicate or unsupported heading id omitted")
        title = " ".join(title.split())
        meta = f"title: {title}\n" if title else ""
        body = self.blocks(doc.children)
        if title and not any(isinstance(n, p.Heading) and n.level == 1 for n in doc.children):
            body = f"# {_text(title)}\n\n{body}"
        # No body text may open another section, including text decoded from entities.
        body = re.sub("^%PMD:", r"\\%PMD:", body, flags=re.M)
        assets = ""
        if font is not None:
            if not font.startswith(b"\x00\x01\x00\x00"):
                raise ValueError("PMD --font requires a TrueType .ttf file")
            assets = _STYLE + base64.b64encode(font).decode("ascii") + "\n"
        return f"%PMD-0.1\n%PMD:meta\n{meta}%PMD:body\n{body}\n{assets}%PMD:end\n"

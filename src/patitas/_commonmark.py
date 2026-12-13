"""Source-preserving conversion of Patitas documentation blocks to CommonMark."""

import posixpath
import re
from bisect import bisect_right
from dataclasses import dataclass, field
from heapq import merge
from pathlib import PurePosixPath
from urllib.parse import quote, unquote

from patitas.lexer import Lexer
from patitas.sanitize import _scheme_allowed
from patitas.tokens import TokenType as T

_CALLOUTS = frozenset(
    [
        "note",
        "tip",
        "warning",
        "important",
        "danger",
        "caution",
        "error",
        "info",
        "example",
        "success",
        "seealso",
        "admonition",
    ]
)
_GROUPS = frozenset({"tabs", "tab-set", "cards", "steps", "code-tabs", "container"})
_STYLE = frozenset({"icon", "columns", "gap", "class", "sync", "open", "collapsed", "collapsible"})
_LITERAL = frozenset({T.FENCED_CODE_CONTENT, T.FENCED_CODE_END, T.INDENTED_CODE, T.HTML_BLOCK})
_WIKI = re.compile(r"(?<![!\\\[])\[\[([^\[\]\s|]+)(?:\|([^\[\]]+))?\]\](?!\]|:[ \t])")
_LEGACY = re.compile(r":::(note|tip|warning|danger|important)\[([^\n]+)\]")
_CARD_ATTRS = re.compile(r"^(- \[[^\n]+\]\([^\n)]+\)) \{((?:(?:icon|badge)=[\w-]+ ?)+)\}$")
_RUN = re.compile(r"`+")
_ROLE = re.compile(r"\{([a-zA-Z][\w:-]*)\}$")
_LINK = re.compile(r"(\]\()([^\s()<>]+)(?=\s|\))")
_TITLE = re.compile(r"""\btitle=(?:"([^"]*)"|'([^']*)'|(\S+))""")


def _literal(source: str) -> str:
    """Quote unsupported source without interpreting its contents."""
    width = max((len(m[0]) for m in _RUN.finditer(source)), default=0)
    fence = "`" * max(3, width + 1)
    return f"{fence}text\n{source}\n{fence}"


def _label(text: str) -> str:
    return text.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


@dataclass
class _Block:
    name: str
    title: str
    start: int
    options: dict[str, str] = field(default_factory=dict)
    parts: list[str] = field(default_factory=list)
    steps: int = 0


@dataclass
class _Export:
    path: str
    pages: set[str]
    base_path: str = ""
    resolutions: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    line: int = 1

    def warn(self, message: str) -> None:
        self.warnings.append(f"{self.path}:{self.line}: {message}")

    def target(self, url: str, *, wiki: bool = False) -> str:
        """Resolve against the input inventory only. Never fetch or open a target."""
        base, mark, fragment = url.partition("#")
        if not base or base.startswith("//") or ":" in base:
            return url
        directory = posixpath.dirname(self.path)
        rooted = base.startswith("/") or (wiki and not base.startswith("."))
        local = unquote(base.lstrip("/"))
        if rooted and self.base_path:
            local = local.removeprefix(self.base_path.strip("/") + "/")
        key = posixpath.normpath(local if rooted else posixpath.join(directory, local))
        if key == ".":
            key = ""
        if self.pages:
            for candidate in (
                key,
                key + ".md",
                posixpath.join(key, "_index.md"),
                posixpath.join(key, "index.md"),
            ):
                if candidate in self.pages:
                    return quote(posixpath.relpath(candidate, directory or ".")) + mark + fragment
            if wiki or (PurePosixPath(local).suffix in {"", ".md"} and "?" not in base):
                self.warn(f"no exported page for {url!r}")
        if wiki and rooted:
            return (
                "/"
                + base.strip("/")
                + ("" if PurePosixPath(base).suffix else "/")
                + mark
                + fragment
            )
        return url

    def link(self, label: str, target: str, *, wiki: bool = False) -> str:
        target = self.target(target.strip(), wiki=wiki)
        if not target or not _scheme_allowed(target, frozenset({"https", "http", "mailto", "tel"})):
            self.warn(f"unresolved or unsupported link {target!r}")
            return _label(label) + " (" + quote(target, safe="/.:") + ")"
        return f"[{_label(label)}]({quote(target, safe='/:@#?&=+%~;,$!*-._')})"

    def prose(self, text: str) -> str:
        if self.pages:
            text = _LINK.sub(lambda m: m[1] + self.target(m[2]), text)
        return text

    def inline(self, source: str) -> str:
        """Match equal-length code delimiters before converting surrounding prose."""
        runs = list(_RUN.finditer(source))
        spans: dict[int, re.Match[str]] = {}
        next_run: dict[int, int] = {}
        for i in reversed(range(len(runs))):
            width = len(runs[i][0])
            if width in next_run:
                spans[runs[i].start()] = runs[next_run[width]]
            next_run[width] = i
        out = []
        start = 0
        # A link can contain a code label and a code span can contain a literal link.
        for opening in merge(runs, _WIKI.finditer(source), key=lambda m: m.start()):
            if opening.start() < start:
                continue
            if opening.re is _WIKI:
                out.append(self.prose(source[start : opening.start()]))
                out.append(
                    self.link(
                        re.sub(r"\n(?:> ?)*\s*", " ", opening[2] or opening[1]),
                        opening[1],
                        wiki=True,
                    )
                )
                start = opening.end()
                continue
            if opening.start() not in spans:
                continue
            closing = spans[opening.start()]
            prefix = source[start : opening.start()]
            role = _ROLE.search(prefix) if len(opening[0]) == 1 else None
            raw = source[opening.start() : closing.end()]
            if role:
                out.append(self.prose(prefix[: role.start()]))
                value = raw[1:-1]
                if role[1] in {"ref", "doc"}:
                    label, sep, dest = value.rstrip(">").rpartition("<")
                    target = dest if sep else value
                    if role[1] == "ref" and not target.startswith(("#", "/")):
                        target = "#" + target
                    out.append(self.link(label.strip() or value, target, wiki=role[1] == "doc"))
                elif role[1] in {"kbd", "code", "math"}:
                    out.append(raw)
                else:
                    self.warn(f"unresolved role {role[1]!r}")
                    out.append("\\" + role[0] + raw)
            else:
                out.extend((self.prose(prefix), raw))
            start = closing.end()
        out.append(self.prose(source[start:]))
        return "".join(out)

    def block(self, node: _Block, parent: _Block, original: str) -> str:
        name = node.name
        options = node.options
        body = "".join(node.parts).strip("\n")
        title = node.title
        # Snapshots are keyed by both source path and exact block text. A changed
        # selector must not inherit stale results from an older export.
        if original in self.resolutions:
            return self.resolutions[original]
        if (
            name in {"glossary", "child-cards", "include", "literalinclude"}
            or (name == "related" and not body)
            or (name == "cards" and body.startswith("from:"))
        ):
            self.warn(f"{name}: needs a snapshot, kept as literal source")
            return _literal(original)
        allowed = set(_STYLE)
        if name == "card":
            allowed.update(("link", "description", "badge"))
        if name in {"tab", "tab-item", "step"}:
            allowed.update(("description", "badge"))
        if name == "checklist":
            allowed.add("show-progress")
        if name == "list-table":
            allowed.add("header-rows")
        unknown = options.keys() - allowed
        if unknown:
            self.warn(f"{name}: unhandled options {', '.join(sorted(unknown))}")
            return _literal(original)
        if name in _GROUPS or name == "checklist":
            return self._section(title, body) if title else body
        if name in _CALLOUTS:
            label = name.capitalize() if name != "seealso" else "See also"
            if title:
                label += " — " + title
            content = self._section(label, body)
            return "\n".join(("> " + s if s else ">") for s in content.split("\n"))
        if name == "card":
            heading = (
                self.link(title or options["link"], options["link"])
                if options.get("link")
                else self.inline(title)
            )
            if options.get("badge"):
                heading += " (" + options["badge"] + ")"
            description = self.inline(options.get("description", ""))
            if description:
                heading += " — " + description
            if not body:
                return "- " + heading
            return heading + "\n\n" + body
        if name in {"step", "tab", "tab-item", "dropdown", "since", "deprecated", "changed"}:
            if name == "step":
                parent.steps += 1
                title = f"Step {parent.steps} — {title}"
            if name in {"since", "deprecated", "changed"}:
                title = f"{name.capitalize()} {title}"
            if options.get("badge"):
                title += " (" + options["badge"] + ")"
            if options.get("description"):
                body = self.inline(options["description"]) + "\n\n" + body
            return self._section(title or name.capitalize(), body)
        if name == "related" and body:
            items = [
                ("- " + self.link(s[2:], s[2:]))
                if s.startswith(("- /", "- https://", "- http://"))
                else s
                for s in body.split("\n")
            ]
            return self._section(title or "Related", "\n".join(items))
        if name == "list-table":
            # The source is already a nested CommonMark list, one item per row.
            return self._section(title, body) if title else body
        self.warn(f"{name}: needs a resolver, kept as literal source")
        return _literal(original)

    def _section(self, title: str, body: str) -> str:
        label = f"**{self.inline(title)}**"
        return label + ("\n\n" + body if body else "")

    def convert(self, source: str) -> str:
        """Keep original lines for ordinary Markdown and opaque code or HTML."""
        from patitas.frontmatter import parse_frontmatter

        title = ""
        offset = 0
        if source.startswith("---\n"):
            metadata, _ = parse_frontmatter(source)
            end = re.search("^---[ \t]*$", source[4:], re.M)
            if isinstance(metadata, dict) and metadata and end:
                title = str(metadata.get("title") or "")
                source = source[4 + end.end() :].removeprefix("\n")
                offset = end.string[: end.end()].count("\n") + 2
        lines = source.split("\n")
        types: dict[int, dict[T, str]] = {}
        # A multi-line token can report the final line. Use source offsets
        # for the start, also after multi-line link reference definitions.
        starts = [0, *(m.end() for m in re.finditer("\n", source))]
        fence = None
        for token in Lexer(source).tokenize():
            if token.type == T.EOF:
                continue
            row = bisect_right(starts, token.location.offset) - 1
            if token.type == T.FENCED_CODE_START:
                fence = row
            elif token.type == T.FENCED_CODE_END:
                fence = None
            if token.type == T.HTML_BLOCK:
                for j in range(row, row + token.value.rstrip("\n").count("\n") + 1):
                    types[j] = {T.HTML_BLOCK: ""}
            else:
                types.setdefault(row, {})[token.type] = token.value
        if fence is not None:
            self.line = fence + offset + 1
            self.warn("unclosed code fence, kept the remaining source verbatim")
        stack = [_Block("", "", 0)]
        i = 0
        while i < len(lines):
            self.line = i + offset + 1
            tokens = types.get(i, {})
            node = stack[-1]
            line = lines[i]
            if i + 1 < len(lines):
                line += "\n"
            if T.FENCED_CODE_START in tokens:
                if node.name == "code-tabs" and (m := _TITLE.search(line)):
                    node.parts.append(
                        self._section(next(x for x in m.groups() if x is not None), "") + "\n\n"
                    )
                node.parts.append(line)
            elif _LITERAL.intersection(tokens):
                node.parts.append(line)
            elif T.PARAGRAPH_LINE in tokens and (legacy := _LEGACY.fullmatch(line.strip())):
                if len(stack) > 100:
                    raise ValueError(f"line {self.line}: nesting limit exceeded")
                stack.append(_Block(legacy[1], legacy[2], i))
            elif node.name == "cards" and (card := _CARD_ATTRS.fullmatch(lines[i])):
                attrs = dict(part.split("=", 1) for part in card[2].split())
                badge = " (" + attrs["badge"] + ")" if "badge" in attrs else ""
                node.parts.append(self.inline(card[1]) + badge + "\n")
            elif T.DIRECTIVE_OPEN in tokens:
                if len(stack) > 100:
                    raise ValueError(f"line {self.line}: nesting limit exceeded")
                child = _Block(tokens[T.DIRECTIVE_NAME], tokens.get(T.DIRECTIVE_TITLE, ""), i)
                stack.append(child)
                while i + 1 < len(lines) and T.DIRECTIVE_OPTION in types.get(i + 1, {}):
                    i += 1
                    key, _, value = types[i][T.DIRECTIVE_OPTION].partition(":")
                    if key in child.options:
                        raise ValueError(f"line {i + offset + 1}: duplicate option {key}")
                    child.options[key] = value
            elif T.DIRECTIVE_CLOSE in tokens or (
                line.strip() == ":::"
                and len(stack) > 1
                and _LEGACY.fullmatch(lines[node.start].strip())
            ):
                closer = lines[i].strip().lstrip(":")
                if len(stack) == 1 or (closer and closer != "{/" + node.name + "}"):
                    raise ValueError(f"line {self.line}: mismatched closing directive")
                stack.pop()
                self.line = node.start + offset + 1
                result = self.block(node, stack[-1], "\n".join(lines[node.start : i + 1]))
                parent = stack[-1]
                if (
                    parent.parts
                    and not parent.parts[-1].endswith("\n\n")
                    and parent.parts[-1] != "\n"
                ):
                    parent.parts.append("\n")
                parent.parts.append(result + "\n")
                if i + 1 < len(lines) and lines[i + 1].strip() and node.name != "card":
                    parent.parts.append("\n")
            else:
                first = i
                if T.PARAGRAPH_LINE in tokens:
                    continuation = {T.PARAGRAPH_LINE}
                    if T.BLOCK_QUOTE_MARKER in tokens:
                        continuation.add(T.BLOCK_QUOTE_MARKER)
                    while (
                        i + 1 < len(lines)
                        and set(types.get(i + 1, {})) == continuation
                        and not lines[i + 1].lstrip().startswith(":::")
                    ):
                        i += 1
                chunk = "\n".join(lines[first : i + 1]) + ("\n" if i + 1 < len(lines) else "")
                node.parts.append(self.inline(chunk))
            i += 1
        if len(stack) > 1:
            node = stack[-1]
            raise ValueError(f"line {node.start + offset + 1}: unclosed {node.name} directive")
        output = "".join(stack[0].parts)
        if offset:
            output = output.lstrip("\n")
        if (
            title
            and output.lstrip().split("\n", 1)[0].strip().casefold() != ("# " + title).casefold()
        ):
            output = "# " + title.replace("\n", " ") + "\n\n" + output
        return output

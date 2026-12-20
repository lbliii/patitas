"""Source-preserving conversion of Patitas documentation blocks to CommonMark."""

import posixpath
import re
from bisect import bisect_right
from dataclasses import dataclass, field
from heapq import merge
from pathlib import PurePosixPath
from urllib.parse import quote, unquote

from patitas.directives.builtins.cards import InvalidOptions, card_header
from patitas.lexer import Lexer
from patitas.parsing.inline.links import _parse_inline_link, _parse_link_destination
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
_GROUPS = frozenset({"tabs", "tab-set", "cards", "steps", "code-tabs", "container", "div"})
_STYLE = frozenset({"icon", "columns", "gap", "class", "sync", "open", "collapsed", "collapsible"})
_LITERAL = frozenset({T.FENCED_CODE_CONTENT, T.FENCED_CODE_END, T.INDENTED_CODE, T.HTML_BLOCK})
_WIKI = re.compile(r"(?<![!\\\[])\[\[([^\[\]\s|]+)(?:\|([^\[\]]+))?\]\](?!\]|:[ \t])")
_LEGACY = re.compile(r":::(note|tip|warning|danger|important)\[([^\n]+)\]")
_RUN = re.compile(r"`+")
_QUOTE_PREFIX = re.compile(r"(?: {0,3}> ?)+")
_ROLE = re.compile(r"\{([a-zA-Z][\w:-]*)\}$")
_TITLE = re.compile(r"""\btitle=(?:"([^"]*)"|'([^']*)'|(\S+))""")


def _quoted_fences(lines: list[str]) -> dict[int, tuple[int, bool]]:
    """Map quoted openers to their exclusive end and whether a closer was present.

    Quote markers are part of the source, so only a closer at the opening
    depth can end the example. Leaving the quote ends an unclosed fence.
    """
    spans = {}
    depth = 0
    start = width = 0
    marker = ""
    for row, raw in enumerate(lines):
        if not depth and (">" not in raw or ("```" not in raw and "~~~" not in raw)):
            continue
        line = raw.expandtabs(4)
        prefix = _QUOTE_PREFIX.match(line)
        current = prefix[0].count(">") if prefix else 0
        if current < depth:
            spans[start] = (row, False)
            depth = 0
        if not prefix or (depth and current != depth):
            continue
        body = line[prefix.end() :].rstrip(" \r")
        content = body.lstrip(" ")
        if len(body) - len(content) > 3:
            continue
        if depth:
            if len(content) >= width and not content.strip(marker):
                spans[start] = (row + 1, True)
                depth = 0
        elif content.startswith(("```", "~~~")):
            marker = content[0]
            info = content.lstrip(marker)
            if marker == "`" and "`" in info:
                continue
            start, depth, width = row, current, len(content) - len(info)
    if depth:
        spans[start] = (len(lines), False)
    return spans


def _url_path(url: str) -> str:
    """Keep the raw path separate from a possibly escaped query or fragment."""
    return url.partition("#")[0].partition("?")[0]


def _page_paths(key: str) -> tuple[str, ...]:
    if key == ".":
        return ("_index.md", "index.md")
    return (key, key + ".md", posixpath.join(key, "_index.md"), posixpath.join(key, "index.md"))


def _escaped(source: str, pos: int) -> bool:
    """An odd run of immediately preceding backslashes escapes one character."""
    i = pos
    while i and source[i - 1] == "\\":
        i -= 1
    return (pos - i) % 2 == 1


def _literal(source: str) -> str:
    """Quote unsupported source without interpreting its contents."""
    width = max((len(m[0]) for m in _RUN.finditer(source)), default=0)
    fence = "`" * max(3, width + 1)
    return f"{fence}text\n{source}\n{fence}"


def _badge(text: str) -> str:
    """A badge is plain text in both forms."""
    return " (" + re.sub(r"([\\`*_\[\]<>~&])", r"\\\1", text) + ")" if text else ""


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
    rank: int = 0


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
        # Match only the path. Keep query parameters and fragments exactly as written.
        base = _url_path(url)
        suffix = url[len(base) :]
        if not base or base.startswith("//") or ":" in base:
            return url
        directory = posixpath.dirname(self.path)
        rooted = base.startswith("/") or (wiki and not base.startswith("."))
        local = unquote(base.lstrip("/"))
        if rooted and self.base_path:
            local = local.removeprefix(self.base_path.strip("/") + "/")
        key = posixpath.normpath(local if rooted else posixpath.join(directory, local))
        if self.pages:
            for candidate in _page_paths(key):
                if candidate in self.pages:
                    return quote(posixpath.relpath(candidate, directory or ".")) + suffix
            # Catalog aliases apply only after a literal inventory miss.
            # Bare wiki paths can be relative to docs/. Rooted .md routes can
            # denote the Markdown representation of a directory index.
            aliases = ()
            if (
                wiki
                and rooted
                and not base.startswith("/")
                and not key.startswith("docs/")
                and key not in {".", "..", "docs"}
                and not key.startswith("../")
            ):
                aliases = _page_paths("docs/" + key)
            elif base.startswith("/") and key.endswith(".md"):
                stem = key.removesuffix(".md")
                aliases = (posixpath.join(stem, "_index.md"), posixpath.join(stem, "index.md"))
            matches = self.pages.intersection(aliases)
            if len(matches) == 1:
                return quote(posixpath.relpath(matches.pop(), directory or ".")) + suffix
            if matches:
                self.warn(f"ambiguous catalog alias for {url!r}")
                return url
            # A page such as guides/start.md can be published at guides/start/.
            # Only try that extra directory for a relative route after a file miss.
            if (
                not rooted
                and local.endswith("/")
                and not local.rstrip("/").endswith(".md")
                and posixpath.basename(self.path) not in {"index.md", "_index.md"}
            ):
                route = posixpath.normpath(posixpath.join(self.path.removesuffix(".md"), local))
                matches = self.pages.intersection(_page_paths(route))
                if len(matches) == 1:
                    return quote(posixpath.relpath(matches.pop(), directory or ".")) + suffix
                if matches:
                    self.warn(f"ambiguous published route for {url!r}")
                    return url
            if wiki or PurePosixPath(local).suffix in {"", ".md"}:
                self.warn(f"no exported page for {url!r}")
        if wiki and rooted:
            return "/" + base.strip("/") + ("" if PurePosixPath(base).suffix else "/") + suffix
        return url

    def link(self, label: str, target: str, *, wiki: bool = False) -> str:
        target = self.target(target.strip(), wiki=wiki)
        if not target or not _scheme_allowed(target, frozenset({"https", "http", "mailto", "tel"})):
            self.warn(f"unresolved or unsupported link {target!r}")
            return _label(label) + " (" + quote(target, safe="/.:") + ")"
        return f"[{_label(label)}]({quote(target, safe='/:@#?&=+%~;,$!*-._')})"

    def prose(self, text: str, *, reference: bool = False) -> str:
        """Replace just the destination. Preserve delimiters, labels and titles."""
        if not self.pages:
            return text
        out = []
        start = 0
        scan = 0
        marker = "]:" if reference else "]("
        while (pos := text.find(marker, scan)) != -1:
            scan = pos + len(marker)
            if _escaped(text, pos):
                continue
            while scan < len(text) and text[scan] in " \t\n":
                scan += 1
            parsed = _parse_link_destination(text, scan)
            if not parsed:
                if reference:
                    break
                continue
            url, end = parsed
            angle = text[scan] == "<"
            begin = scan + int(angle)
            scan = end
            if not reference:
                if end == len(text):
                    continue
                if text[end] == ")":
                    scan += 1
                else:
                    # Validate and skip the whole title, including link-like text.
                    link = _parse_inline_link(text, pos + 1)
                    if not link:
                        continue
                    scan = link[2]
            if url:
                target = self.target(url)
                if target != url:
                    # Use source spelling for the suffix, including escaped parens.
                    raw = text[begin : end - int(angle)]
                    out.extend((text[start:begin], _url_path(target)))
                    start = begin + len(_url_path(raw))
            if reference:
                break
        out.append(text[start:])
        return "".join(out)

    def glossary_term(self, original: str, label: str) -> str | None:
        """An annotated term needs a trusted definition from the same document."""
        return self.resolutions.get(original)

    def inline(self, source: str) -> str:
        """Match equal-length code delimiters before converting surrounding prose."""
        runs = list(_RUN.finditer(source))
        spans: dict[int, tuple[int, int]] = {}
        next_run: dict[int, int] = {}
        for run in reversed(runs):
            # Escapes affect only openers. Inside a span every tick is literal
            # until a full, equal-length run closes it, even after a backslash.
            begin = run.start() + int(_escaped(source, run.start()))
            width = run.end() - begin
            if width in next_run:
                spans[run.start()] = begin, next_run[width]
            next_run[len(run[0])] = run.end()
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
            begin, end = spans[opening.start()]
            prefix = source[start:begin]
            role = _ROLE.search(prefix) if opening.end() - begin == 1 else None
            raw = source[begin:end]
            if role:
                out.append(self.prose(prefix[: role.start()]))
                value = raw[1:-1]
                term = (
                    self.glossary_term(role[0] + raw, value)
                    if role[1] in {"gterm", "term"}
                    else None
                )
                if term is not None:
                    out.append(term)
                elif role[1] in {"ref", "doc"}:
                    label, sep, dest = value.rstrip(">").rpartition("<")
                    target = dest if sep else value
                    if role[1] == "ref" and not target.startswith(("#", "/")):
                        target = "#" + target
                    out.append(self.link(label.strip() or value, target, wiki=role[1] == "doc"))
                elif role[1] in {"kbd", "code", "math", "abbr"}:
                    out.append(raw)
                elif role[1] in {"sub", "sup", "icon"}:
                    # Keep the distinction in plain text without an HTML or SVG runtime.
                    marker = {"sub": r"\_", "sup": "^", "icon": "icon: "}[role[1]]
                    out.append(marker + raw)
                else:
                    self.warn(f"unresolved role {role[1]!r}")
                    out.append("\\" + role[0] + raw)
            else:
                out.extend((self.prose(prefix), raw))
            start = end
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
        if name in {"tab", "tab-item", "step", "dropdown", "details"}:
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
            heading += _badge(options.get("badge", ""))
            description = self.inline(options.get("description", ""))
            if not body:
                return "- " + heading + ("\n  " + description if description else "")
            if not description and options.get("link") and "\n" not in body and body[0].isalpha():
                return "- " + heading + "\n  " + body
            if description:
                heading += " — " + description
            return heading + "\n\n" + body
        if name in {
            "step",
            "tab",
            "tab-item",
            "dropdown",
            "details",
            "since",
            "deprecated",
            "changed",
        }:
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

    def convert(self, source: str, *, frontmatter: bool = True) -> str:
        """Keep original lines for ordinary Markdown and opaque code or HTML."""
        from patitas.frontmatter import parse_frontmatter

        title = ""
        fields = ""
        offset = 0
        if frontmatter and source.startswith("---\n"):
            metadata, _ = parse_frontmatter(source)
            end = re.search("^---[ \t]*$", source[4:], re.M)
            if isinstance(metadata, dict) and metadata and end:
                from patitas._export_frontmatter import render_fields

                raw_title = metadata.get("title")
                if isinstance(raw_title, (str, int, float)):
                    title = str(raw_title).replace("\n", " ")
                source = source[4 + end.end() :].removeprefix("\n")
                header = end.string[: end.start()]
                offset = header.count("\n") + 2
                fields = render_fields(self, metadata, header, empty=not source.strip())
        lines = source.split("\n")
        types: dict[int, dict[T, str]] = {}
        # A multi-line token can report the final line. Use source offsets
        # for the start, also after multi-line link reference definitions.
        starts = [0, *(m.end() for m in re.finditer("\n", source))]
        fence = None
        quotes = _quoted_fences(lines)
        lexer_source = source
        if quotes:
            # Quoted fences are container-owned. Keep offsets stable but hide
            # their bodies so a list-like example cannot change lexer mode.
            masked = lines.copy()
            for opening, (end, _) in quotes.items():
                for j in range(opening + 1, end):
                    masked[j] = ">".ljust(len(lines[j]))
            lexer_source = "\n".join(masked)
        quoted_until = 0
        for token in Lexer(lexer_source).tokenize():
            if token.type == T.EOF:
                continue
            row = bisect_right(starts, token.location.offset) - 1
            if row < quoted_until:
                continue
            if token.type == T.FENCED_CODE_START:
                # The export pass masks quoted fence bodies and closers.
                # Use the original source span to keep the entire example literal.
                if row in quotes and T.BLOCK_QUOTE_MARKER in types.get(row, {}):
                    quoted_until, closed = quotes[row]
                    for j in range(row, quoted_until):
                        types[j] = {T.FENCED_CODE_CONTENT: ""}
                    if not closed:
                        self.line = row + offset + 1
                        self.warn("unclosed code fence in block quote, kept the source verbatim")
                    continue
                fence = row
            elif token.type == T.FENCED_CODE_END:
                fence = None
            if token.type == T.LINK_REFERENCE_DEF:
                # Keep the full source slice, including a title or destination
                # on a continuation line, rather than rebuilding token fields.
                definition = source[starts[row] : token.location.end_offset]
                types.setdefault(row, {})[token.type] = definition
            elif token.type == T.HTML_BLOCK:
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
            elif T.FOOTNOTE_DEF in tokens:
                # CommonMark can consume a short definition as a link reference,
                # hiding the body and turning its marker into a spurious link.
                node.parts.append(self.inline(line.replace("[^", r"\[^", 1)))
            elif T.LINK_REFERENCE_DEF in tokens:
                definition = tokens[T.LINK_REFERENCE_DEF]
                node.parts.append(self.prose(definition, reference=True))
                i += definition.removesuffix("\n").count("\n")
            elif _LITERAL.intersection(tokens):
                node.parts.append(line)
            elif T.PARAGRAPH_LINE in tokens and (legacy := _LEGACY.fullmatch(line.strip())):
                if len(stack) > 100:
                    raise ValueError(f"line {self.line}: nesting limit exceeded")
                stack.append(_Block(legacy[1], legacy[2], i))
            elif (
                node.name == "cards"
                and T.LIST_ITEM_MARKER in tokens
                and lines[i].startswith(("- ", "* ", "+ "))
            ):
                try:
                    header, attrs = card_header(lines[i])
                except InvalidOptions as exc:
                    self.warn(f"cards at column {exc.column}: {exc}")
                    node.parts.append(_literal(lines[i]) + "\n")
                else:
                    node.parts.append(self.inline(header) + _badge(attrs.get("badge", "")) + "\n")
                    if description := attrs.get("description"):
                        node.parts.append("  " + self.inline(description) + "\n")
            elif (
                node.name in {"steps", "tabs", "tab-set"}
                and set(tokens) == {T.ATX_HEADING}
                and line.startswith("#")
            ):
                value = tokens[T.ATX_HEADING]
                rank = len(value) - len(value.lstrip("#"))
                if not node.rank:
                    if any(p.strip() for p in node.parts):
                        self.warn(f"{node.name}: expected a heading before the first body")
                    node.rank = rank
                if rank != node.rank:
                    if rank < node.rank:
                        self.warn(f"{node.name}: shallower heading inside group")
                    node.parts.append(self.inline(line))
                else:
                    label = value[rank:].strip()
                    if not label or "{#" in label or "](" in label:
                        self.warn(f"{node.name}: invalid or ambiguous group label")
                    if node.name == "steps":
                        node.steps += 1
                        label = f"Step {node.steps} — {label}"
                    if node.parts and node.parts[-1].strip():
                        node.parts.append("\n")
                    node.parts.append(self._section(label, "") + "\n")
                    if i + 1 < len(lines) and lines[i + 1].strip():
                        node.parts.append("\n")
            elif T.DIRECTIVE_OPEN in tokens:
                if len(stack) > 100:
                    raise ValueError(f"line {self.line}: nesting limit exceeded")
                child = _Block(tokens[T.DIRECTIVE_NAME], tokens.get(T.DIRECTIVE_TITLE, ""), i)
                if node.rank and child.name in (
                    ("step",) if node.name == "steps" else ("tab", "tab-item")
                ):
                    self.warn(f"{node.name}: mixed headings and explicit children")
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
            output = "# " + title + "\n\n" + output
        if fields:
            heading = ""
            if output.startswith("# "):
                first, _, output = output.partition("\n")
                heading = first + "\n\n"
            output = heading + fields + "\n\n" + output.lstrip("\n")
        return output

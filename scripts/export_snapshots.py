"""Build reviewable --resolutions files for one local Furatena Markdown mount.

This checkout tool runs in a Furatena environment. The portable reader and
Patitas package have no site dependency. Never render templates or open paths
from directive options.
"""

import argparse
import hashlib
import json
import posixpath
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, unquote

import yaml

from patitas._commonmark import _Block, _Export, _url_path

_GENERATED = {"related", "child-cards", "glossary"}
_ESCAPES = str.maketrans({c: "\\" + c for c in "\\`*_[]<>&!~"})


def _text(value: str) -> str:
    return " ".join(value.split()).translate(_ESCAPES)


def _limit(options: dict[str, str]) -> int | None:
    raw = options.get("limit", "0")
    if not raw.isdecimal():
        raise ValueError("invalid limit")
    return int(raw) or None


def _flag(options: dict[str, str], key: str) -> bool:
    raw = options.get(key, "false").lower()
    if raw not in {"", "true", "false"}:
        raise ValueError(f"invalid {key}")
    return raw != "false"


def _terms(opts, glossary):
    from furatena.catalog.glossary_data import filter_terms

    if opts.keys() - {"tags", "sorted", "show-tags", "collapsed", "limit"}:
        raise ValueError("unsupported glossary options")
    tags = [s.strip() for s in opts.get("tags", "").split(",") if s.strip()]
    terms = filter_terms(glossary, tags)
    if _flag(opts, "sorted"):
        terms.sort(key=lambda t: t["term"].lower())
    show = _flag(opts, "show-tags")
    lines = []
    for item in terms[: _limit(opts)]:
        definition = " ".join(item["definition"].split())
        # Keep inline code and emphasis, without activating HTML or links.
        definition = definition.translate(str.maketrans({c: "\\" + c for c in "[]<>&"}))
        suffix = " (" + _text(", ".join(item["tags"])) + ")" if show else ""
        lines.append(f"- **{_text(item['term'])}** — {definition}{suffix}")
    return "\n".join(lines)


def _label(page):
    return str(page.meta.get("title") or page.slug.rsplit("/", 1)[-1].replace("-", " ").title())


def _links(node, page, children, incoming, *, heading=""):
    opts = node.options
    title = ""
    if node.name == "related":
        if opts.keys() - {"section_title", "section-title", "limit"} or (
            "section_title" in opts and "section-title" in opts
        ):
            raise ValueError("unsupported related options")
        title = opts.get("section_title") or opts.get("section-title") or node.title or "Related"
        selected = incoming[: _limit(opts)]
        descriptions = False
    else:
        include = opts.get("include", "all")
        fields = {s.strip() for s in opts.get("fields", "title, description").split(",")}
        if (
            opts.keys() - {"columns", "gap", "class", "fields", "include"}
            or include not in {"all", "pages", "sections"}
            or "title" not in fields
            or fields - {"title", "description", "icon"}
        ):
            raise ValueError("unsupported child-cards options")
        selected = [
            c
            for c in children
            if include == "all" or (c.path.name == "_index.md") == (include == "sections")
        ]
        selected.sort(key=lambda c: (int(c.meta.get("weight") or 100), _label(c), c.source_path))
        descriptions = "description" in fields
    if not selected:
        return ""
    lines = []
    if title and title.casefold() != heading.casefold():
        lines.append(f"**{_text(title)}**\n")
    for target in selected:
        rel = posixpath.relpath(target.source_path, posixpath.dirname(page.source_path) or ".")
        text = _text(_label(target))
        if not text:
            raise ValueError("missing target title")
        line = f"- [{text}]({quote(rel)})"
        if descriptions and target.meta.get("description"):
            line += " — " + _text(str(target.meta["description"]))
        lines.append(line)
    return "\n".join(lines)


class _Collector(_Export):
    """Reuse exporter's lexer, literal handling and exact source boundaries."""

    def __init__(self, path):
        super().__init__(path, set())
        self.blocks = []
        self.headings = {}
        self.cards = set()
        self.terms = {}

    def glossary_term(self, original, label):
        self.terms[original] = (self.line, label.strip().casefold())
        return None

    def block(self, node: _Block, parent: _Block, original: str) -> str:
        if node.name == "card" and node.options.get("link"):
            self.cards.add(node.options["link"].strip())
        if node.name in _GENERATED and not (node.name == "related" and "".join(node.parts).strip()):
            self.blocks.append((self.line, node, original))
            # One exact block may occur more than once. Omit its label only
            # when every occurrence is introduced by the same Markdown heading.
            previous = next((s.strip() for s in reversed(parent.parts) if s.strip()), "")
            marks, _, text = previous.partition(" ")
            heading = text if marks in {"#", "##", "###", "####", "#####", "######"} else ""
            if self.headings.setdefault(original, heading) != heading:
                self.headings[original] = ""
        return super().block(node, parent, original)


def _in_scope(meta, mount, edition):
    from furatena.catalog.lifecycle import is_public_meta

    return (
        is_public_meta(meta)
        and not any(meta.get(k) for k in ("draft", "private", "hidden", "archived_at"))
        and meta.get("edition", edition) == edition
        and meta.get("mount", mount) == mount
    )


def _inputs(root, glossary):
    hashes = {}
    for path in sorted(root.rglob("*.md")):
        if path.is_symlink() or not path.is_file():
            raise ValueError("expected regular Markdown sources")
        hashes[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    if not hashes:
        raise ValueError("no Markdown files")
    if glossary and (glossary.is_symlink() or not glossary.is_file()):
        raise ValueError("expected a regular glossary file")
    data = hashlib.sha256(glossary.read_bytes()).hexdigest() if glossary else None
    return hashlib.sha256(json.dumps([hashes, data], sort_keys=True).encode()).hexdigest()


def build(root: Path, mount: str, edition: str, glossary: Path | None = None):
    from furatena.catalog.loader import _build_md_backlinks
    from furatena.catalog.sources.scanner import FilesystemScanner
    from furatena.catalog.sources.types import MountSourceConfig

    root = root.resolve()
    revision = _inputs(root, glossary)
    scanner = FilesystemScanner(MountSourceConfig())
    pages = [
        p for p in scanner.scan(root, include_private=False) if _in_scope(p.meta, mount, edition)
    ]
    if len({p.url for p in pages}) != len(pages):
        raise ValueError("ambiguous catalog route")
    pages = scanner.resolve_wikilinks(pages, scanner.build_slug_to_url(pages))
    by_url = {p.url: p for p in pages}
    # The related handler uses the pre-render graph, not backlinks added by generated lists.
    backlinks = _build_md_backlinks(
        [(p.url, p.slug, _label(p), p.body) for p in pages], set(by_url)
    )
    children = defaultdict(list)
    for page in pages:
        if page.slug:
            children[page.slug.rpartition("/")[0]].append(page)

    terms = []
    if glossary:
        data = yaml.safe_load(glossary.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("terms"), list):
            raise ValueError("invalid glossary")
        for item in data["terms"]:
            if not isinstance(item, dict):
                raise ValueError("invalid glossary term")
            if _in_scope(item, mount, edition):
                if (
                    not all(
                        isinstance(item.get(k), str) and item[k].strip()
                        for k in ("term", "definition")
                    )
                    or not isinstance(item.get("tags"), list)
                    or not all(isinstance(t, str) for t in item["tags"])
                ):
                    raise ValueError("invalid glossary term")
                terms.append(item)

    # Only authored cards in visible, same-edition pages contribute edges.
    # Resolve with the same inventory and URL rules as the consuming exporter.
    paths = {p.source_path for p in pages}
    finders = {}
    card_sources = defaultdict(list)
    for page in pages:
        finder = _Collector(page.source_path)
        finder.convert(page.path.read_text(encoding="utf-8"))
        finders[page.source_path] = finder
        for href in sorted(finder.cards):
            path = _url_path(href)
            if not path or path.startswith("//") or ":" in path:
                continue
            resolver = _Export(page.source_path, paths)
            local = resolver.target(path)
            dest = posixpath.normpath(
                posixpath.join(posixpath.dirname(page.source_path), unquote(local))
            )
            if not resolver.warnings and dest in paths and dest != page.source_path:
                card_sources[dest].append(page)

    definitions = defaultdict(list)
    for term in terms:
        definitions[term["term"].strip().casefold()].append(term)

    resolutions = {}
    pending = []
    for page in pages:
        finder = finders[page.source_path]
        for line, node, original in finder.blocks:
            try:
                if "".join(node.parts).strip() or (node.title and node.name != "related"):
                    raise ValueError("unsupported generated body or title")
                if node.name == "glossary":
                    result = _terms(node.options, terms)
                else:
                    incoming = [by_url[ref["href"]] for ref in backlinks.get(page.url, ())]
                    if node.name == "related" and not incoming:
                        # Preserve catalog results and their ordering when available.
                        unique = {p.source_path: p for p in card_sources[page.source_path]}
                        incoming = sorted(
                            unique.values(), key=lambda p: (_label(p).lower(), p.source_path)
                        )
                    result = _links(
                        node, page, children[page.slug], incoming, heading=finder.headings[original]
                    )
                if not result:
                    raise ValueError("no public matches")
            except ValueError as error:
                pending.append(f"{page.source_path}:{line}: {node.name}: {error}")
                continue
            resolutions.setdefault(page.source_path, {})[original] = result
        for original, (line, key) in finder.terms.items():
            if len(definitions[key]) != 1:
                pending.append(
                    f"{page.source_path}:{line}: glossary term: no unique public definition"
                )
                continue
            item = definitions[key][0]
            label = _text(item["term"])
            description = _text(item["definition"])
            rendered = f"**{label}**"
            # A glossary already on the page carries the expanded definition.
            if not any(
                f"- **{label}** — {description}" in text
                for block, text in resolutions.get(page.source_path, {}).items()
                if block.lstrip(":").startswith("{glossary}")
            ):
                rendered += f" ({description})"
            resolutions.setdefault(page.source_path, {})[original] = rendered
    if _inputs(root, glossary) != revision:
        raise ValueError("sources changed during snapshot generation")
    manifest = {
        "mount": mount,
        "edition": edition,
        "scope": "public",
        "revision": revision,
        "pending": pending,
    }
    return {"resolutions.json": resolutions, "manifest.json": manifest}


def encode_bundle(bundle):
    return {
        name: (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
        for name, obj in bundle.items()
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--mount", required=True)
    parser.add_argument("--edition", required=True)
    parser.add_argument("--glossary", type=Path, help="Trusted YAML for this mount and edition")
    parser.add_argument("--strict", action="store_true", help="Require nonempty selections")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("-o", "--output", type=Path, help="New snapshot directory")
    mode.add_argument("--check", type=Path, help="Recompute and compare an existing directory")
    args = parser.parse_args()
    try:
        bundle = build(args.source, args.mount, args.edition, args.glossary)
        pending = bundle["manifest.json"]["pending"]
        for message in pending:
            print(message, file=sys.stderr)
        if pending and args.strict:
            return 1
        files = encode_bundle(bundle)
        if args.check:
            if any((args.check / name).read_bytes() != data for name, data in files.items()):
                print("stale or mismatched snapshot bundle", file=sys.stderr)
                return 1
        else:
            if args.output.resolve().is_relative_to(args.source.resolve()):
                raise ValueError("choose a snapshot directory outside the source tree")
            args.output.mkdir()
            for name, data in files.items():
                with (args.output / name).open("xb") as output:
                    output.write(data)
    except (ValueError, OSError, yaml.YAMLError, ImportError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())

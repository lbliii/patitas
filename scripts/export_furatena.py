"""Strict offline review export from a trusted local Furatena mount."""

import argparse
import json
import posixpath
import sys
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from export_snapshots import _inputs, build, encode_bundle
from markdown_it import MarkdownIt

from patitas._commonmark import _Export


class _Ids(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id" and value:
                self.ids.add(value)


def local_file(root, name):
    path = root / name
    if not path.is_relative_to(root) or path.resolve() != path or not path.is_file():
        raise ValueError(f"missing or unsafe artifact: {name}")
    return path


def validate(pages, public):
    from furatena.catalog.deployment_manifest import read_deployment_manifest
    from furatena.catalog.render import DocsRenderer
    from furatena.catalog.sources.scanner import file_to_url

    reader = MarkdownIt("commonmark")
    renderer = DocsRenderer()
    sizes = {}
    prefix = ""
    if public:
        manifest = read_deployment_manifest(local_file(public, "export.manifest.json"))
        if not manifest or manifest.target != "static":
            raise ValueError("expected a Furatena static export manifest")
        prefix = str(manifest.extensions.get("base_path", "")).rstrip("/")
        sizes = {item.path: item.bytes for item in manifest.artifacts}

    @cache
    def anchors(name):
        _, ir = renderer.parse(pages[name])
        found = {heading.anchor for heading in ir.headings}
        if public:
            route, _ = file_to_url(Path("."), Path(name))
            html = local_file(public, route.lstrip("/") + "index.html")
            parser = _Ids()
            parser.feed(html.read_text(encoding="utf-8"))
            parser.close()
            found.intersection_update(parser.ids)
        return found

    @cache
    def check_artifact(path):
        if not public:
            raise ValueError("generated links require --public from a fresh Furatena export")
        relative = path.removeprefix(prefix + "/")
        if relative == path or not relative or ".." in relative.split("/"):
            raise ValueError("endpoint outside the published base path")
        artifact = local_file(public, relative)
        size = artifact.stat().st_size
        # Theme assets are copied separately from manifest-managed sidecars.
        if not size or (not relative.startswith("static/") and sizes.get(relative) != size):
            raise ValueError("empty, unlisted or stale generated endpoint")
        if relative.endswith(".json"):
            json.loads(artifact.read_bytes())

    errors = []
    for name, text in pages.items():
        for token in reader.parse(text):
            for child in token.children or ():
                if child.type not in {"link_open", "image"}:
                    continue
                href = child.attrGet("src" if child.type == "image" else "href")
                if not href:
                    continue
                try:
                    url = urlsplit(str(href))
                    if url.scheme or url.netloc:
                        continue
                    path = unquote(url.path)
                    if path.startswith("/"):
                        check_artifact(path)
                        continue
                    target = (
                        posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
                        if path
                        else name
                    )
                    if path and target not in pages:
                        if path.endswith(".md") or not Path(path).suffix:
                            raise ValueError("missing local page")
                        continue
                    if url.fragment and unquote(url.fragment) not in anchors(target):
                        raise ValueError("missing heading anchor")
                except (OSError, ValueError) as exc:
                    line = token.map[0] + 1 if token.map else 1
                    errors.append(f"{name}:{line}: {href}: {exc}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--mount", required=True)
    parser.add_argument("--edition", required=True)
    parser.add_argument("--base-path", default="")
    parser.add_argument("--glossary", type=Path)
    parser.add_argument(
        "--snapshots", type=Path, help="Require an exact match to this reviewed bundle"
    )
    parser.add_argument("--public", type=Path, help="Trusted directory from fura export --fresh")
    parser.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    root = args.source.resolve()
    output = args.output
    try:
        if (
            output.exists()
            or output.is_symlink()
            or any(
                output.resolve().is_relative_to(folder.resolve())
                for folder in (root, args.public, args.snapshots)
                if folder
            )
        ):
            raise ValueError("choose a new output directory outside the inputs")
        bundle = build(root, args.mount, args.edition, args.glossary)
        manifest = bundle["manifest.json"]
        if args.snapshots:
            for name, data in encode_bundle(bundle).items():
                if local_file(args.snapshots.resolve(), name).read_bytes() != data:
                    print(f"stale or mismatched snapshot bundle: {name}", file=sys.stderr)
                    return 1
        warnings = list(manifest["pending"])
        # Reuse only the fresh, in-memory values. Never reopen a checked snapshot.
        files = {path.relative_to(root).as_posix(): path for path in sorted(root.rglob("*.md"))}
        names = set(files)
        pages = {}
        for name, path in files.items():
            exporter = _Export(
                name, names, args.base_path, bundle["resolutions.json"].get(name, {})
            )
            try:
                pages[name] = exporter.convert(path.read_text(encoding="utf-8"))
            except ValueError as exc:
                raise ValueError(f"{name}: {exc}") from exc
            warnings.extend(exporter.warnings)
        warnings.extend(validate(pages, args.public.resolve() if args.public else None))
        if _inputs(root, args.glossary) != manifest["revision"]:
            warnings.append("inputs changed during export")
        if warnings:
            for warning in warnings:
                print(warning, file=sys.stderr)
            return 1
        output.mkdir()
        for name, text in pages.items():
            dest = output / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("x", encoding="utf-8") as stream:
                stream.write(text)
    except (ImportError, OSError, ValueError, yaml.YAMLError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())

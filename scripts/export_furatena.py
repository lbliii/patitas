"""Strict offline review export from a trusted local Furatena mount."""

import argparse
import hashlib
import json
import posixpath
import sys
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import yaml
from export_snapshots import _inputs, build, encode_bundle
from markdown_it import MarkdownIt

from patitas._commonmark import _Export, _url_path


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


FOLDER = "_furatena"


def _links(reader, text):
    for token in reader.parse(text):
        for child in token.children or ():
            if child.type in {"link_open", "image"}:
                href = child.attrGet("src" if child.type == "image" else "href")
                if href:
                    yield token.map[0] + 1 if token.map else 1, str(href)


class _BundleExport(_Export):
    """Use the exporter's literal-aware destination parser for the second pass."""

    def __init__(self, *args, redirects):
        super().__init__(*args)
        self.redirects = redirects

    def target(self, url, *, wiki=False):
        return _redirect(super().target(url, wiki=wiki), self.redirects)


def _redirect(url, redirects):
    raw = _url_path(url)
    return redirects.get(unquote(raw), raw) + url[len(raw) :]


def _bundle_files(payloads):
    # Preserve machine-readable files verbatim. Their internal URLs still
    # describe the publisher, so offer separate local navigation.
    if not payloads:
        return {}
    index = ["# Generated files", ""]
    sums = []
    files = {}
    for name, data in sorted(payloads.items()):
        label = quote(name, safe="/")
        index.append(f"- [{label}]({label})")
        sums.append(f"{hashlib.sha256(data).hexdigest()}  {name}")
        files[f"{FOLDER}/{name}"] = data
    files[f"{FOLDER}/index.md"] = ("\n".join(index) + "\n").encode()
    files[f"{FOLDER}/SHA256SUMS"] = ("\n".join(sums) + "\n").encode()
    return files


def _check_build(manifest, *, app_root, source, mount, base_path):
    from furatena.catalog.static_provenance import static_build_inputs

    recorded = manifest.fingerprints.get("build")
    if not isinstance(recorded, dict) or "inventories" not in recorded:
        raise ValueError("missing local build fingerprints")
    prefix = str(manifest.extensions.get("base_path", "")).rstrip("/")
    if prefix and base_path and prefix != base_path.rstrip("/"):
        raise ValueError("published base path does not match")
    # Publishers before 0.4 have no feed option. Their default fingerprint is unchanged.
    feed = manifest.extensions.get("release_feed", False)
    if not isinstance(feed, bool):
        raise ValueError("invalid release feed option")
    current = static_build_inputs(
        app_root,
        base_path=prefix,
        site_url=str(manifest.extensions.get("site_url", "")),
        include_index_txt=manifest.extensions.get("include_index_txt", True),
        source=source,
        mount=mount,
        **({"release_feed": True} if feed else {}),
    )
    if current is None:
        raise ValueError("expected a local filesystem application")
    if current != recorded:
        changed = sorted(key for key in current if current[key] != recorded.get(key))
        raise ValueError("changed " + (", ".join(changed) or "build fields"))


def validate(pages, public, *, offline, app_root, source, mount, base_path):
    from furatena.catalog.deployment_manifest import read_deployment_manifest
    from furatena.catalog.render import DocsRenderer
    from furatena.catalog.sources.scanner import file_to_url

    reader = MarkdownIt("commonmark")
    renderer = DocsRenderer()
    records = {}
    prefix = ""
    if public:
        manifest = read_deployment_manifest(local_file(public, "export.manifest.json"))
        if not manifest or manifest.target != "static":
            raise ValueError("expected a Furatena static export manifest")
        try:
            _check_build(
                manifest, app_root=app_root, source=source, mount=mount, base_path=base_path
            )
        except (OSError, ValueError, yaml.YAMLError) as exc:
            return [f"stale build provenance: {exc}. Rebuild with fura export --fresh"], {}, {}
        prefix = str(manifest.extensions.get("base_path", "")).rstrip("/")
        for item in manifest.artifacts:
            if item.path in records:
                raise ValueError(f"duplicate static artifact: {item.path}")
            records[item.path] = item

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

    payloads = {}
    redirects = {}

    def check_artifact(relative):
        if not public:
            raise ValueError("generated links require --public from a fresh Furatena export")
        if (
            not relative.isprintable()
            or "\\" in relative
            or ":" in relative
            or any(part in {"", ".", ".."} for part in relative.split("/"))
            or (offline and relative.partition("/")[0].casefold() in {"index.md", "sha256sums"})
        ):
            raise ValueError("endpoint outside the published base path or reserved")
        if relative in payloads:
            return
        record = records.get(relative)
        if record is None:
            raise ValueError(f"unlisted generated endpoint: {relative}")
        data = local_file(public, relative).read_bytes()
        if not data or record.bytes != len(data):
            raise ValueError(f"empty or stale generated endpoint: {relative}")
        if record.fingerprint != "sha256:" + hashlib.sha256(data).hexdigest():
            raise ValueError(
                f"missing or stale SHA-256 for {relative}, rebuild with fura export --fresh"
            )
        if relative.endswith(".json"):
            json.loads(data)
        # Copy exactly these bytes, never a second read of the checked path.
        payloads[relative] = data
        if offline and relative == "llms.txt":
            for _, href in _links(reader, data.decode("utf-8")):
                url = urlsplit(href)
                path = unquote(url.path)
                if (
                    not url.scheme
                    and not url.netloc
                    and path.startswith(prefix + "/llms/")
                    and path.endswith(".txt")
                ):
                    check_artifact(path.removeprefix(prefix + "/"))

    errors = []
    for name, text in pages.items():
        directory = posixpath.dirname(name)
        for line, href in _links(reader, text):
            try:
                url = urlsplit(href)
                if url.scheme or url.netloc:
                    continue
                path = unquote(url.path)
                target = posixpath.normpath(posixpath.join(directory, path)) if path else name
                if path.startswith("/") or (target in records and target not in pages):
                    if path.startswith("/"):
                        if not path.startswith(prefix + "/"):
                            raise ValueError("endpoint outside the published base path")
                        target = path.removeprefix(prefix + "/")
                    check_artifact(target)
                    if offline:
                        local = posixpath.relpath(f"{FOLDER}/{target}", directory or ".")
                        redirects.setdefault(name, {})[path] = quote(local)
                    continue
                if path and target not in pages:
                    if path.endswith(".md") or not Path(path).suffix:
                        raise ValueError("missing local page")
                    continue
                if url.fragment and unquote(url.fragment) not in anchors(target):
                    raise ValueError("missing heading anchor")
            except (OSError, ValueError) as exc:
                errors.append(f"{name}:{line}: {href}: {exc}")
    return errors, redirects, _bundle_files(payloads) if offline else {}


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
    parser.add_argument("--app-root", type=Path, help="Trusted local Furatena app for --public")
    parser.add_argument("--public", type=Path, help="Trusted directory from fura export --fresh")
    parser.add_argument(
        "--bundle",
        action="store_true",
        help="Bundle verified endpoints and rewrite Markdown links for offline use",
    )
    parser.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    if bool(args.public) != bool(args.app_root):
        parser.error("provide --app-root and --public together to verify build provenance")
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
        if args.bundle and any(Path(name).parts[0].casefold() == FOLDER for name in names):
            raise ValueError(f"reserved bundle directory: {FOLDER}")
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
        errors, redirects, attachments = validate(
            pages,
            args.public.resolve() if args.public else None,
            offline=args.bundle,
            app_root=args.app_root,
            source=root,
            mount=args.mount,
            base_path=args.base_path,
        )
        warnings.extend(errors)
        if redirects and not warnings:
            reader = MarkdownIt("commonmark")
            for name, mapping in redirects.items():
                relinker = _BundleExport(
                    name,
                    names,
                    args.base_path,
                    bundle["resolutions.json"].get(name, {}),
                    redirects=mapping,
                )
                rewritten = relinker.convert(files[name].read_text(encoding="utf-8"))
                # A snapshot or unsupported link syntax must never silently leave
                # behind a hosted URL or change an unrelated destination.
                expected = [_redirect(url, mapping) for _, url in _links(reader, pages[name])]
                if [url for _, url in _links(reader, rewritten)] != expected:
                    warnings.append(f"{name}: could not relocate all generated links")
                warnings.extend(relinker.warnings)
                pages[name] = rewritten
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
        for name, data in attachments.items():
            dest = output / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
    except (ImportError, OSError, ValueError, yaml.YAMLError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())

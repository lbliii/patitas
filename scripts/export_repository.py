"""Convert tracked README.md and docs/**/*.md for use in the same Git checkout.

The output is a review overlay. Repository links keep their spelling and require
the rest of the checkout. Never copy linked sources into a documentation export.
"""

import argparse
import os
import posixpath
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

from patitas._commonmark import _Export, _url_path


def inventory(root: Path) -> tuple[dict[str, Path], set[str]]:
    """Select Markdown inputs and verify tracked paths without following symlinks."""
    result = subprocess.run(
        ["git", "-C", root, "ls-files", "--stage", "-z"],
        check=True,
        capture_output=True,
    )
    files = {}
    paths = set()
    for entry in result.stdout.split(b"\0"):
        if not entry:
            continue
        mode, _, name = entry.partition(b"\t")
        if not mode.endswith(b" 0"):
            raise ValueError("resolve unmerged paths before exporting")
        if not mode.startswith(b"100"):
            continue
        key = os.fsdecode(name)
        source = root / key
        if source.resolve() != source or not source.is_file():
            continue
        paths.add(key)
        parent = posixpath.dirname(key)
        while parent and parent not in paths:
            paths.add(parent)
            parent = posixpath.dirname(parent)
        if key == "README.md" or (key.startswith("docs/") and key.endswith(".md")):
            files[key] = source
    if not files:
        raise ValueError("no tracked README.md or docs Markdown sources")
    return files, paths


class _RepositoryExport(_Export):
    def __init__(self, path: str, pages: set[str], paths: set[str]):
        super().__init__(path, pages)
        self.paths = paths

    def target(self, url: str, *, wiki: bool = False) -> str:
        # Only ordinary relative destinations can refer to the repository.
        # Site routes and wiki links keep the standard exporter's semantics.
        path = unquote(_url_path(url))
        if not wiki and path and not path.startswith("/") and ":" not in path:
            key = posixpath.normpath(posixpath.join(posixpath.dirname(self.path), path))
            if key in self.paths:
                return url
        return super().target(url, wiki=wiki)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path, help="Trusted local checkout")
    parser.add_argument("-o", "--output", type=Path, required=True, help="New overlay directory")
    parser.add_argument("--strict", action="store_true", help="Write nothing on warnings")
    args = parser.parse_args()
    try:
        root = args.repository.resolve()
        output = args.output
        if output.exists() or output.resolve().is_relative_to(root):
            raise ValueError("choose a new output directory outside the checkout")
        files, paths = inventory(root)
        pages = set(files)
        converted = {}
        warnings = []
        for key, source in files.items():
            exporter = _RepositoryExport(key, pages, paths)
            try:
                converted[key] = exporter.convert(source.read_text(encoding="utf-8"))
            except ValueError as exc:
                raise ValueError(f"{key}: {exc}") from exc
            warnings.extend(exporter.warnings)
        for message in warnings:
            print(message, file=sys.stderr)
        if args.strict and warnings:
            return 1
        output.mkdir()
        for key, text in converted.items():
            target = output / key
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8") as stream:
                stream.write(text)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())

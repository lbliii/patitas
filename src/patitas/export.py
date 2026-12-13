"""Export a document or Markdown source tree to portable CommonMark."""

import argparse
import json
import sys
from pathlib import Path

from patitas._commonmark import _Export


def _unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject ambiguous document paths and block keys before JSON discards them."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key in resolutions")
        result[key] = value
    return result


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 Markdown file, directory, or - for stdin")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="New file or directory (default stdout for a single document)",
    )
    parser.add_argument(
        "--strict", action="store_true", help="Write nothing if any conversion needs review"
    )
    parser.add_argument(
        "--base-path",
        default="",
        help="Site URL prefix to strip when resolving page links in a tree",
    )
    parser.add_argument(
        "--resolutions",
        type=Path,
        help="Trusted JSON snapshots keyed by document path and exact source block",
    )
    args = parser.parse_args()
    source = args.source
    output = args.output
    try:
        if output is not None and output.exists():
            parser.error(f"output already exists: {output}")
        tree = source.is_dir()
        if tree:
            if output is None:
                parser.error("a directory requires --output")
            if output.resolve().is_relative_to(source.resolve()):
                parser.error("choose an output directory outside the source tree")
            files = {
                p.relative_to(source).as_posix(): p
                for p in sorted(source.rglob("*.md"))
                if p.is_file() and not p.is_symlink()
            }
            if not files:
                parser.error("no Markdown files found")
        else:
            files = {source.name: source}
        pages = set(files) if tree else set()
        snapshots = {}
        if args.resolutions:
            snapshots = json.loads(
                args.resolutions.read_text(encoding="utf-8"), object_pairs_hook=_unique_keys
            )
            if not isinstance(snapshots, dict) or not all(
                isinstance(items, dict)
                and all(isinstance(value, str) and value.strip() for value in items.values())
                for items in snapshots.values()
            ):
                parser.error("expected {path: {source: non-empty Markdown}} in resolutions")
        converted = {}
        review = False
        for path, file in files.items():
            exporter = _Export(path, pages, args.base_path, snapshots.get(path, {}))
            text = sys.stdin.read() if file == Path("-") else file.read_text(encoding="utf-8")
            try:
                converted[path] = exporter.convert(text)
            except ValueError as exc:
                raise ValueError(f"{file}: {exc}") from exc
            for warning in exporter.warnings:
                print(warning, file=sys.stderr)
                review = True
        if review and args.strict:
            return 1
        if output is None:
            sys.stdout.write(converted[source.name])
        else:
            if tree:
                output.mkdir()
            for path, result in converted.items():
                target = output / path if tree else output
                if tree:
                    target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("x", encoding="utf-8") as stream:
                    stream.write(result)
        return 0
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(_main())

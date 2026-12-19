"""Isolated Patitas worker. Only the plugin's fixed built-in rules are loaded."""

import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 262_144
MAX_FINDINGS = 12


def commonmark(path, markdown):
    """Compare the checked-in CommonMark 0.31.2 fixture to the installed parser."""
    with Path(path).open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversize CommonMark fixture")
    cases = json.loads(raw)
    if (
        not isinstance(cases, list)
        or len(cases) != 652
        or any(
            not isinstance(case, dict)
            or type(case.get("example")) is not int
            or case["example"] != index
            or not isinstance(case.get("markdown"), str)
            or not isinstance(case.get("html"), str)
            for index, case in enumerate(cases, 1)
        )
    ):
        raise ValueError("expected CommonMark 0.31.2 fixture with cases 1-652")
    parse = markdown(profile="commonmark")
    failures = [case["example"] for case in cases if parse(case["markdown"]) != case["html"]]
    if failures:
        print(
            f"CommonMark: {len(failures)} of 652 differ. First case IDs: {failures[:MAX_FINDINGS]}"
        )
    return bool(failures)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--commonmark")
    cli.add_argument("files", nargs="*")
    args = cli.parse_args()

    if sys.version_info < (3, 14):  # noqa: UP036 - hook can start on system Python
        print("The check needs Python 3.14+ with Patitas installed.")
        return 1
    try:
        from patitas import Markdown, lint
        from patitas.linting import HeadingIncrementRule, NoEmptyLinkRule
    except ImportError:
        print("Install Patitas with the lint API in the Python 3.14+ environment on PATH.")
        return 1

    rules = (HeadingIncrementRule(), NoEmptyLinkRule())
    total = 0
    for file in args.files:
        try:
            with Path(file).open("rb") as handle:
                raw = handle.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                print(f"{file!r}: file exceeds the {MAX_BYTES}-byte quick-check limit.")
                return 1
            diagnostics = lint(raw.decode("utf-8"), source_file=file, rules=rules)
        except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
            print(f"{file!r}: could not check Markdown ({type(exc).__name__}).")
            return 1
        for item in diagnostics:
            if total < MAX_FINDINGS:
                loc = item.location
                # This rule's full message includes the destination, possibly a private URL.
                message = (
                    "Link has no visible text." if item.rule_id == "no-empty-link" else item.message
                )
                print(f"{file}:{loc.lineno}:{loc.col_offset}: [{item.rule_id}] {message}")
            total += 1
    if total > MAX_FINDINGS:
        print(f"{total - MAX_FINDINGS} more findings omitted.")
    if args.commonmark is not None:
        try:
            failed_spec = commonmark(args.commonmark, Markdown)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"Could not check CommonMark fixture ({type(exc).__name__}).")
            return 1
    else:
        failed_spec = False
    if total == 0 and not failed_spec:
        checks = []
        if args.files:
            checks.append(f"{len(args.files)} Markdown file(s)")
        if args.commonmark is not None:
            checks.append("652 CommonMark examples")
        print(f"Patitas checks passed: {', '.join(checks)}.")
    return int(total > 0 or failed_spec)


if __name__ == "__main__":
    raise SystemExit(main())

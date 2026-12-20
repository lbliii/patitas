"""Compare warm preview edits with incremental parsing plus complete rendering."""

import argparse
from collections.abc import Callable
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns

from benchmarks.audit_documents import body
from patitas import Markdown, Preview


def measure(baseline: Callable[[], object], candidate: Callable[[], object]) -> tuple[float, float]:
    """Alternate order and return per-edit medians in milliseconds."""
    samples: tuple[list[float], list[float]] = ([], [])
    for order in ((0, 1), (1, 0)) * 2:
        for index in order:
            run = (baseline, candidate)[index]
            start = perf_counter_ns()
            result = run()
            samples[index].append((perf_counter_ns() - start) / 1e6)
            del result
    return median(samples[0]), median(samples[1])


def time_edit(md: Markdown, old: Preview, pos: int, letter: str) -> tuple[float, float]:
    def baseline() -> tuple[object, str]:
        source = "".join((old.source[:pos], letter, old.source[pos + 1 :]))
        doc = md.parse_incremental(source, old.document, pos, pos + 1, 1)
        return doc, md.render(doc, source=source)

    def candidate() -> Preview:
        return old.edit(pos, pos + 1, letter)

    check = candidate()
    assert baseline() == (check.document, check.html)
    return measure(baseline, candidate)


def report(label: str, rows: list[tuple[float, float]]) -> None:
    if not rows:
        print(f"{label}: no matching documents")
        return
    before, after = zip(*rows, strict=True)
    ratios = [x / y for x, y in rows]
    print(
        f"{label} ({len(rows)} docs): median {median(before):.4f} -> {median(after):.4f} ms, "
        f"median ratio {median(ratios):.2f}x, aggregate {sum(before) / sum(after):.2f}x, "
        f">=50x on {sum(r >= 50 for r in ratios)}"
    )


def study(roots: list[Path], profile: str | None) -> None:
    md = Markdown(profile=profile)
    random_rows = []
    fence_rows = []
    paragraph_rows = []
    fallback_rows = []
    positions = fences = paragraphs = 0
    for root in roots:
        if not root.is_dir():
            raise FileNotFoundError(root)
        for path in sorted(root.rglob("*.md")):
            if path.stat().st_size < 20_000:
                continue
            source = body(path)
            if len(source) < 20_000:
                continue
            old = md.preview(source)
            assert old.html == md.render(old.document, source=source), path
            choices = [i for i in range(1, len(source) - 1) if source[i - 1 : i + 2].isalpha()]
            sample = Random(path.as_posix()).sample(choices, min(16, len(choices)))
            timed_fence = timed_paragraph = False
            for index, pos in enumerate(sample):
                positions += 1
                letter = "X" if source[pos] != "X" else "Y"
                updated = old.edit(pos, pos + 1, letter)
                fence = updated.document is old.document
                # Only local edits retain the same immutable region index.
                paragraph = not fence and bool(old._regions) and updated._regions is old._regions
                fences += int(fence)
                paragraphs += int(paragraph)
                expected = source[:pos] + letter + source[pos + 1 :]
                full = md.parse(expected)
                assert updated.source == expected and updated.document == full, (path, pos)
                assert updated.html == md.render(full, source=expected), (path, pos)
                if index == 0 or (fence and not timed_fence) or (paragraph and not timed_paragraph):
                    row = time_edit(md, old, pos, letter)
                    if index == 0:
                        random_rows.append(row)
                        if not (fence or paragraph):
                            fallback_rows.append(row)
                    if fence:
                        fence_rows.append(row)
                        timed_fence = True
                    if paragraph:
                        paragraph_rows.append(row)
                        timed_paragraph = True
        print(
            f"{root}: cumulative {len(random_rows)} documents, {positions} edits, "
            f"{fences} fence and {paragraphs} paragraph updates",
            flush=True,
        )
    report("First eligible fence edit", fence_rows)
    report("First eligible paragraph edit", paragraph_rows)
    report("First random edit", random_rows)
    report("Fallback within random edits", fallback_rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs="+")
    parser.add_argument("--profile", choices=["patitas", "commonmark"])
    args = parser.parse_args()
    study(args.roots, args.profile)

"""Read-only document audit. See benchmarks/README.md for the sampling method."""

import argparse
import gc
import tracemalloc
from collections import Counter
from collections.abc import Callable
from html.parser import HTMLParser
from pathlib import Path
from statistics import median
from time import perf_counter

from markdown_it import MarkdownIt

from patitas import Markdown
from patitas.nodes import Heading, Paragraph
from patitas.renderers import HtmlRenderer


class Links(HTMLParser):
    """Count destinations in rendered anchors, including repeated references."""

    def __init__(self, html: str) -> None:
        super().__init__()
        self.links: Counter[str] = Counter()
        self.feed(html)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a" and (href := dict(attrs).get("href")):
            self.links[href] += 1


def body(path: Path) -> str:
    source = path.read_text(encoding="utf-8")
    if source.startswith("---\n") and "\n---\n" in source:
        return source.split("\n---\n", 1)[1]
    return source


def audit(root: Path) -> None:
    files = sorted((path.stat().st_size, path) for path in root.rglob("*.md"))
    md = Markdown()
    strict = Markdown(profile="commonmark")
    oracle = MarkdownIt("commonmark")
    counts = Counter()
    for _, path in dict.fromkeys(files[::32] + files[-5:]):
        source = body(path)
        counts["documents"] += 1
        doc = md.parse(source)
        renderer = HtmlRenderer(source=source)
        renderer.render(doc)
        slugs = [h.slug for h in renderer.get_headings()]
        counts["headings"] += len(slugs)
        counts["duplicate_ids"] += len(slugs) - len(set(slugs))
        counts["empty_ids"] += slugs.count("")
        candidates = []
        lines = {0: 1}
        for index, char in enumerate(source):
            if char == "\n":
                lines[index + 1] = len(lines) + 1
        for block in doc.children:
            loc = block.location
            start = source.rfind("\n", 0, loc.offset) + 1
            counts["wrong_start_line"] += lines[start] != loc.lineno
            if isinstance(block, (Heading, Paragraph)) and loc.end_offset > loc.offset + 5:
                candidates.append(loc.offset + 4)
        if "]:" in source:
            env = {}
            expected = Links(oracle.render(source, env)).links
            actual = Links(strict(source)).links
            targets = {ref["href"] for ref in env.get("references", {}).values()}
            counts["target_links"] += sum(expected[k] for k in targets)
            missing = sum(max(0, expected[k] - actual[k]) for k in targets)
            counts["missing"] += missing
            if missing:
                print(path.relative_to(root), "missing", missing)
        if not candidates:
            continue
        pos = candidates[len(candidates) // 2]
        for value in ("X", "keyword"):
            edited = source[:pos] + value + source[pos + 1 :]
            inc = md.parse_incremental(edited, doc, pos, pos + 1, len(value))
            full = md.parse(edited)
            counts["edits"] += 1
            counts["reuse"] += any(a is b for a, b in zip(doc.children, inc.children, strict=False))
            if inc != full or md.render(inc, source=edited) != md.render(full, source=edited):
                counts["edit_mismatches"] += 1
                print(path.relative_to(root), pos, value, "incremental mismatch")
    print(root, dict(counts))


def measure(label: str, run: Callable[[], object]) -> None:
    run()
    samples = []
    for _ in range(5):
        gc.collect()
        start = perf_counter()
        run()
        samples.append(1000 * (perf_counter() - start))
    gc.collect()
    tracemalloc.start()
    run()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    print(f"{label}: {median(samples):.2f} ms, peak {peak / 2**20:.3f} MiB")


def stress(n: int) -> None:
    notes = Markdown(plugins=["footnotes"])
    text = " ".join(f"word[^{i}]" for i in range(n)) + "\n\n"
    text += "".join(f"[^{i}]: Note {i}\n" for i in range(n))
    doc = notes.parse(text)
    assert notes.render(doc, source=text).count('<li id="fn-') == n
    measure(f"render {n} notes", lambda: notes.render(doc, source=text))
    md = Markdown()
    refs = "💫\n\n" + "".join(f"[ref{i}]: /articles/{i}/article-name-here/\n" for i in range(2 * n))
    refs += "\n# After\n"
    measure(f"parse {2 * n} definitions", lambda: md.parse(refs))


def reference_stress(n: int) -> None:
    md = Markdown(profile="commonmark")
    plain = "[ref0]\n\n" + "".join(f'[ref{i}]: /a/path/to/{i} "title"\n' for i in range(n))
    pipes = "[ref|0]\n\n" + "".join(f'[ref|{i}]: /a|path/to/{i} "title|more"\n' for i in range(n))
    quoted = "> ~~~\n" + "".join(f"> [ref{i}]: /wrong\n" for i in range(n)) + "> ~~~\n\n[ref0]\n"
    measure(f"parse {n} plain definitions", lambda: md.parse(plain))
    measure(f"parse {n} definitions with pipes", lambda: md.parse(pipes))
    measure(f"parse {n} quoted code lines", lambda: md.parse(quoted))
    # Report correctness alongside timing so the original broken baseline can run too.
    print("pipe fields preserved", 'href="/a%7Cpath/to/0" title="title|more"' in md(pipes))
    html = md(quoted)
    print("quoted definitions literal", html.count("]: /wrong") == n and "<p>[ref0]</p>" in html)


def profile(path: Path) -> None:
    md = Markdown()
    source = body(path)
    doc = md.parse(source)
    print(path, len(source), "characters")
    measure("parse", lambda: md.parse(source))
    measure("render", lambda: md.render(doc, source=source))
    measure("pipeline", lambda: md(source))
    pos = len(source) // 2
    if source:
        changed = source[:pos] + "X" + source[pos + 1 :]
        expected = md.parse(changed)
        assert md.parse_incremental(changed, doc, pos, pos + 1, 1) == expected
        measure("edit full", lambda: md.parse(changed))
        measure("edit incremental", lambda: md.parse_incremental(changed, doc, pos, pos + 1, 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="Corpus directories or large files")
    parser.add_argument("--stress", action="store_true")
    parser.add_argument("--references", action="store_true")
    args = parser.parse_args()
    if args.references:
        for size in (1000, 4000):
            reference_stress(size)
    for path in args.paths:
        if path.is_dir():
            audit(path)
        else:
            profile(path)
    if args.stress:
        for size in (500, 1000, 2000, 4000):
            stress(size)

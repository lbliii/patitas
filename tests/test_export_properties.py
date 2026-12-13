"""Semantic export fuzzing. Run with uv run pytest tests/test_export_properties.py."""

import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st
from markdown_it import MarkdownIt

from patitas._commonmark import _Export

pytestmark = pytest.mark.property

# Bounded, reproducible cases run in the normal suite. Hypothesis shrinks failures.
corpus = settings(max_examples=350, derandomize=True, deadline=None)
payloads = st.sampled_from(
    [
        "[[setup]]",
        "{doc}`setup`",
        "[Go](/manual/setup/)",
        "```",
        ":::{warning}",
        "echo '[[setup]]'",
        "plain",
        "- ~~~",
    ]
)


def export(source: str) -> str:
    exporter = _Export("_index.md", {"_index.md", "setup.md"}, "/manual")
    result = exporter.convert(source)
    assert not exporter.warnings
    return result


def fences(text: str) -> list[tuple[str, str]]:
    return [(t.info, t.content) for t in MarkdownIt("commonmark").parse(text) if t.type == "fence"]


@corpus
@given(
    prefix=st.sampled_from(["", "> ", "> > ", "- "]),
    marker=st.sampled_from(["`", "~"]),
    width=st.integers(3, 5),
    payload=payloads,
    after=st.booleans(),
)
def test_fences_preserve_code_and_language(prefix, marker, width, payload, after):
    if payload == marker * width:
        # A literal fence in the example needs a longer outer delimiter.
        width += 1
    fence = marker * width
    indent = "  " if prefix == "- " else prefix
    source = f"{prefix}{fence}python\n{indent}{payload}\n{indent}{fence}\n"
    if after:
        source += "\n```sh\necho ok\n```\n"
    source += "\n[[setup]]\n"
    expected = fences(source)
    assert expected[0] == ("python", payload + "\n")
    output = export(source)
    assert fences(output) == expected
    assert output.endswith("\n[setup](setup.md)\n")


@corpus
@given(
    prefix=st.sampled_from(["", "\\` ", "word ", "one\n", "a ``open "]),
    width=st.integers(1, 4),
    payload=payloads,
)
def test_spans_remain_literal(prefix, width, payload):
    ticks = "`" * width
    source = f"{prefix}{ticks} {payload} {ticks}\n"
    tokens = MarkdownIt("commonmark").parse(source)
    spans = [c.content for t in tokens for c in t.children or [] if c.type == "code_inline"]
    # The independent reader must see exactly the literal span we generated.
    assume(spans == [payload])
    assert export(source) == source


@corpus
@given(
    form=st.sampled_from(["inline", "angle", "reference", "wiki", "doc"]),
    page=st.sampled_from(["/manual/setup/", "setup", "setup.md"]),
    query=st.sampled_from(
        ["", "?mode=quick", "?next=(help)", "?a=b%2Fc&tag=x+y", "?t=12:00", "?x="]
    ),
    fragment=st.sampled_from(["", "#install", "#install?x"]),
)
def test_links_resolve_to_exported_page(form, page, query, fragment):
    url = page + query + fragment
    source = {
        "inline": f"[Go]({url})",
        "angle": f"[Go](<{url}>)",
        "reference": f"[Go][ref]\n\n[ref]: {url}",
        "wiki": f"[[{url}|Go]]",
        "doc": f"{{doc}}`Go <{url}>`",
    }[form]
    tokens = MarkdownIt("commonmark").parse(export(source + "\n"))
    targets = [
        str(c.attrs["href"]) for t in tokens for c in t.children or [] if c.type == "link_open"
    ]
    # Generated links percent-encode parentheses. Keep already-encoded query bytes intact.
    expected = "setup.md" + query + fragment
    assert len(targets) == 1
    assert targets[0] == expected or targets[0] == expected.replace("(", "%28").replace(")", "%29")

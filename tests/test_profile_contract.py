"""Characterize omitted profiles on the pre-profile Patitas baseline.

Strict mode is a proposal. Its target for the official examples is the fixture's
exact HTML. For syntax outside that fixture, a separate CommonMark reader checks
the proposed expectations below. No strict Patitas API is assumed here.
"""

import re

import pytest
from markdown_it import MarkdownIt

from patitas import DictParseCache, Markdown, parse, render
from patitas.nodes import Document, SourceLocation
from patitas.parser import Parser
from patitas.renderers.html import HtmlRenderer
from tests.test_commonmark_spec import SPEC_TESTS

# Complete delta from CommonMark 0.31.2, keyed by official example number.
# Each tuple lists the generated IDs in source order, including empty IDs.
_DEFAULT_IDS = {
    10: ("foo",),
    59: ("foo",),
    62: ("foo", "foo-1", "foo-2", "foo-3", "foo-4", "foo-5"),
    66: ("foo-bar-baz",),
    67: ("foo",),
    68: ("foo", "foo-1", "foo-2"),
    71: ("foo", "bar"),
    72: ("foo", "foo-1"),
    73: ("foo",),
    74: ("foo-b",),
    75: ("foo",),
    76: ("foo", "foo-1", "foo-2"),
    77: ("foo",),
    78: ("baz",),
    79: ("", "-1", "-2"),
    80: ("foo-bar", "foo-bar-1"),
    81: ("foo-bar-baz",),
    82: ("foo-bar-baz",),
    83: ("foo", "foo-1"),
    84: ("foo", "foo-1", "foo-2"),
    86: ("foo",),
    89: ("foo",),
    90: ("foo",),
    91: ("foo", "a-titlea-lot"),
    95: ("foo-bar",),
    96: ("foo", "bar"),
    102: ("foo",),
    103: ("bar",),
    115: ("heading", "heading-1"),
    141: ("foo", "baz"),
    214: ("foo",),
    215: ("bar",),
    227: ("aaa",),
    228: ("foo",),
    229: ("foo",),
    230: ("foo",),
    232: ("foo",),
    300: ("foo", "bar"),
    646: ("foo",),
    647: ("foo",),
}


def _low_level(source: str) -> str:
    location = SourceLocation(1, 1, 0, len(source), None)
    doc = Document(location=location, children=tuple(Parser(source).parse()))
    return HtmlRenderer(source=source).render(doc)


def _assert_defaults(source: str, public: str, low_level: str) -> None:
    assert Markdown()(source) == public, source
    assert render(parse(source), source=source) == public, source
    assert _low_level(source) == low_level, source


@pytest.mark.commonmark
def test_exact_default_deltas_from_commonmark_0_31_2() -> None:
    """Build the expected default from the fixture. Never normalize actual output."""
    assert _DEFAULT_IDS.keys() <= {case["example"] for case in SPEC_TESTS}
    for case in SPEC_TESTS:
        number = case["example"]
        expected = case["html"]
        if number in _DEFAULT_IDS:
            ids = _DEFAULT_IDS[number]
            tags = re.findall(r"<h[1-6]>", expected)
            for tag, anchor in zip(tags, ids, strict=True):
                expected = expected.replace(tag, f'{tag[:-1]} id="{anchor}">', 1)
        _assert_defaults(case["markdown"], expected, expected)


# The public APIs install built-in handlers. A bare renderer uses generic
# wrappers, even when the low-level parser recognizes the same syntax.
_PUBLIC_NOTE = (
    '<div class="admonition note">\n  <p class="admonition-title">Note</p>\n<p>{body}</p>\n</div>\n'
)
_BARE_NOTE = '<div class="directive directive-note">\n<p>{body}</p>\n</div>\n'
_FENCE = '<pre><code class="language-md">:::{note}\n{kbd}`Ctrl`\n:::\n</code></pre>\n'


@pytest.mark.parametrize(
    ("source", "public", "bare", "strict"),
    [
        pytest.param(
            "# Hello, World!\n",
            '<h1 id="hello-world">Hello, World!</h1>\n',
            '<h1 id="hello-world">Hello, World!</h1>\n',
            "<h1>Hello, World!</h1>\n",
            id="heading-anchor",
        ),
        pytest.param(
            ":::{note}\nRead *this*.\n:::\n",
            _PUBLIC_NOTE.format(body="Read <em>this</em>."),
            _BARE_NOTE.format(body="Read <em>this</em>."),
            "<p>:::{note}\nRead <em>this</em>.\n:::</p>\n",
            id="braced-note",
        ),
        pytest.param(
            "```md\n:::{note}\n{kbd}`Ctrl`\n:::\n```\n",
            _FENCE,
            _FENCE,
            _FENCE,
            id="literal-fence",
        ),
        pytest.param(
            "Use {kbd}`Ctrl` and {ref}`Intro`.\n",
            "<p>Use <kbd>Ctrl</kbd> and "
            '<a class="reference internal" href="#Intro">Intro</a>.</p>\n',
            '<p>Use <span class="role role-kbd">Ctrl</span> and '
            '<span class="role role-ref">Intro</span>.</p>\n',
            "<p>Use {kbd}<code>Ctrl</code> and {ref}<code>Intro</code>.</p>\n",
            id="role-text",
        ),
        pytest.param(
            ":::{note}\nHello\n::\n",
            _PUBLIC_NOTE.format(body="Hello\n::"),
            _BARE_NOTE.format(body="Hello\n::"),
            "<p>:::{note}\nHello\n::</p>\n",
            id="short-closer",
        ),
        # Known loss to review before choosing a profile policy. Today the
        # unmatched closing name disappears and only its colons survive.
        pytest.param(
            ":::{note}\nHello\n:::{/tip}\n",
            _PUBLIC_NOTE.format(body="Hello\n:::"),
            _BARE_NOTE.format(body="Hello\n:::"),
            "<p>:::{note}\nHello\n:::{/tip}</p>\n",
            id="mismatched-named-closer",
        ),
    ],
)
def test_extension_boundaries(
    source: str, public: str, bare: str, strict: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The contract describes a plain install. Other tests install a process-wide icon resolver.
    monkeypatch.setattr("patitas.icons.get_icon", lambda name: None)
    _assert_defaults(source, public, bare)
    assert Markdown(plugins=[])(source) == public
    assert MarkdownIt("commonmark").render(source) == strict


def test_disabled_strikethrough_and_cache_hit() -> None:
    """Default and strict both leave double tildes literal. Only opt-in strikes."""
    source = "~~old~~\n"
    literal = "<p>~~old~~</p>\n"
    _assert_defaults(source, literal, literal)
    assert MarkdownIt("commonmark").render(source) == literal
    cache = DictParseCache()
    disabled = Markdown(plugins=[])
    cold = disabled.parse(source, cache=cache)
    enabled = Markdown(plugins=["strikethrough"])
    other = enabled.parse(source, cache=cache)
    assert enabled.render(other, source=source) == "<p><del>old</del></p>\n"
    warm = disabled.parse(source, cache=cache)
    assert warm is cold
    assert disabled.render(warm, source=source) == literal

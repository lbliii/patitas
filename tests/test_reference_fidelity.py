"""Document-wide link references and literal code in quoted examples."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from markdown_it import MarkdownIt

from patitas import Markdown


@pytest.mark.parametrize("profile", [None, "commonmark", "patitas"])
@pytest.mark.parametrize("prefix", ["> ", "> > ", ">>"])
@pytest.mark.parametrize("marker", ["```", "~~~"])
def test_quoted_fence_cannot_shadow_real_definition(
    profile: str | None, prefix: str, marker: str
) -> None:
    source = (
        f"[go][x]\n\n{prefix}{marker}md\n{prefix}[x]: /wrong\n{prefix}{marker}\n\n"
        '[x]: /right|path "A | B"\n\n[x]\n'
    )
    md = Markdown(profile=profile)
    html = md(source)
    assert html == MarkdownIt().render(source)
    assert html.count('href="/right%7Cpath" title="A | B"') == 2
    assert '<code class="language-md">[x]: /wrong\n</code>' in html


@pytest.mark.parametrize(
    "quote",
    [
        "> ~~~\n> [x]: /wrong\n> ~~~",
        ">\t   ~~~md\n>\t\t[x]: /wrong",
        "> ~~~\n> [x]:\t/wrong\n> ~~~",
        '> > ~~~\n> > [x]: /wrong\t"title"\n> > ~~~',
        "> ```\n> [x]: /wrong",
        "> ```python\n> ---\n> [x]: /wrong",
        "> ~~~~\n> ~~~\n> [x]: /wrong\n> ~~~~~",
        "> ```\n> ~~~\n> [x]: /wrong\n> ```",
        "> ~~~\n> ~~~ suffix\n> [x]: /wrong\n> ~~~",
        "> ~~~\n>     ~~~\n> [x]: /wrong\n> ~~~",
        "> ~~~\n> > ~~~\n> [x]: /wrong\n> ~~~",
        "> ~~~\n> - ```\n> [x]: /wrong\n> ~~~",
        "> ~~~\n>\n> [x]: /wrong\n>\n> ~~~",
        '> ~~~\n> [x]: /wrong "<title>"\n> ~~~',
        ">   ~~~\n>   [x]: /wrong\n>   ~~~",
    ],
)
def test_quoted_code_is_literal_until_a_matching_close_or_quote_exit(quote: str) -> None:
    source = f"{quote}\n\n[x]\n"
    assert Markdown(profile="commonmark")(source) == MarkdownIt().render(source)


def test_definition_lookahead_cannot_consume_text_outside_quote() -> None:
    source = "> ~~~\n> [x]:\n/out\n\n[x]\n"
    assert Markdown(profile="commonmark")(source) == MarkdownIt().render(source)


@pytest.mark.parametrize(
    "quote",
    [
        "> ~~~\n> [x]: /wrong\n> ~~~\n> [x]: /right",
        "> ~~~\n> [x]: /wrong\n\n> [x]: /right",
        "> > ~~~\n> > [x]: /wrong\n> [x]: /right",
    ],
)
def test_real_quoted_definition_after_fence_still_resolves(quote: str) -> None:
    html = Markdown()(f"[x]\n\n{quote}\n")
    assert html.startswith('<p><a href="/right">x</a></p>')
    assert "[x]: /wrong" in html


def test_reference_fields_and_quoted_fence_state_are_local_to_each_parse() -> None:
    md = Markdown()

    def check(i: int) -> None:
        source = f"> ~~~\n> [x]: /hidden\n\n[x]\n\n[x]: /{i}|ok\n"
        assert md(source).endswith(f'<p><a href="/{i}%7Cok">x</a></p>\n')

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(check, range(32)))


def test_editing_a_quoted_fence_recomputes_global_references() -> None:
    md = Markdown(profile="commonmark")
    before = "[x]\n\n> ~~~\n> [x]: /wrong\n> ~~~\n\n[x]: /right\n"
    after = before.replace("> ~~~\n", ">\n", 1)
    pos = before.index(" ~~~")
    doc = md.parse(before)
    edited = md.parse_incremental(after, doc, pos, pos + 4, 0)
    assert edited == md.parse(after)
    assert md.render(edited, source=after).startswith('<p><a href="/wrong">x</a></p>')
    assert md.render(doc, source=before).startswith('<p><a href="/right">x</a></p>')

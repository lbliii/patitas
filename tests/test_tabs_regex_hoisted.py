"""Tab-item extraction must reuse one compiled matcher."""

import re

from patitas import Markdown
from patitas.directives.builtins import tabs

TAB_SET = "::::{tab-set}\n:::{tab-item} One\nAlpha\n:::\n:::{tab-item} Two\nBeta\n:::\n::::\n"


def test_tab_item_regex_is_compiled_once_for_many_directives(monkeypatch) -> None:
    compiles = [0]
    real_compile = re.compile

    def counting_compile(pattern, flags=0):
        compiles[0] += 1
        return real_compile(pattern, flags)

    monkeypatch.setattr(re, "compile", counting_compile)
    monkeypatch.setattr(tabs.re, "compile", counting_compile)

    md = Markdown()
    outputs = [md(TAB_SET) for _ in range(10)]

    assert compiles[0] == 0
    assert outputs[0] == outputs[-1]
    assert 'class="tabs"' in outputs[0]
    assert ">One<" in outputs[0]
    assert ">Two<" in outputs[0]


def test_extract_tab_items_still_reads_nested_divs() -> None:
    html = (
        '<div class="tab-item" data-title="One" data-selected="true" '
        'data-icon="" data-badge="" data-disabled="false">'
        "<div>nested</div>body</div>"
        '<div class="tab-item" data-title="Two" data-selected="false" '
        'data-icon="" data-badge="" data-disabled="false">two</div>'
    )
    items = tabs._extract_tab_items(html)
    assert [item.title for item in items] == ["One", "Two"]
    assert items[0].content == "<div>nested</div>body"
    assert items[1].content == "two"

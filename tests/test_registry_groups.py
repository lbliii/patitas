"""Host integration uses only registered directive types and explicit opt-in."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from patitas import (
    DirectiveRegistryBuilder,
    Markdown,
    create_registry_with_defaults,
    extract_text,
    from_json,
    to_json,
)
from patitas.directives.builtins.cards import Card, Cards
from patitas.errors import DirectiveContractError


def test_registry_opt_in_is_immutable_and_local():
    builder = create_registry_with_defaults()
    plain = builder.build()
    native = builder.build(compact_groups=("tabs", "tab-set"))
    assert not plain.compact_groups
    assert native.compact_groups == {"tabs", "tab-set"}
    with pytest.raises(ValueError, match="card"):
        builder.build(compact_groups=("cards",))
    with pytest.raises(ValueError, match="Unsupported"):
        builder.build(compact_groups=("code-tabs",))
    src = ":::{tabs}\n### Use `run` ###\nhello\n### Other\nworld\n:::"
    md = Markdown(directive_registry=native)
    document = md.parse(src)
    first = document.children[0].children[0]
    assert first.name == "tab-item" and first.title == "Use `run`"
    assert first.options == native.get("tab-item").options_class()
    assert from_json(to_json(document), directive_registry=native) == document
    assert Markdown(directive_registry=plain).parse(src) != document
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(md.parse, [src] * 8)) == [document] * 8


def test_card_descriptions_are_distinct_from_bodies_and_survive_storage():
    registry = (
        DirectiveRegistryBuilder().register_all([Card(), Cards()]).build(compact_groups=("cards",))
    )
    src = (
        ':::{cards}\n- [A](/a) {badge=Core description="Have \\"fun\\" & <go>"}\n'
        '  A **body**.\n- [B](/b) {description="Another"}\n:::'
    )
    for md in (Markdown(profile="patitas"), Markdown(directive_registry=registry)):
        doc = md.parse(src)
        assert from_json(to_json(doc), directive_registry=registry) == doc
        assert extract_text(doc) == 'A Have "fun" & <go> A body. B Another'
        assert "&lt;go&gt;" in md(src) and "<go>" not in md(src)
        cards = doc.children[0].children
        assert len(cards[0].children) == 1 and not cards[1].children
        assert cards[1].options.description == "Another"
    with pytest.raises(DirectiveContractError, match="unique"):
        Markdown(directive_registry=registry).parse(
            ':::{cards}\n- [A](/a) {description="one" description="two"}\n:::'
        )


def test_external_registry_without_compact_groups_keeps_explicit_directives():
    from types import SimpleNamespace

    defaults = create_registry_with_defaults().build()
    legacy = SimpleNamespace(get=defaults.get)
    source = ":::{tabs}\n:::{tab-item} Install\nHello\n:::{/tab-item}\n:::{/tabs}"
    expected = Markdown(directive_registry=defaults).parse(source)
    assert expected.children[0].children[0].name == "tab-item"
    assert Markdown(directive_registry=legacy).parse(source) == expected

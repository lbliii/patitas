"""Portability tests for the standalone CommonMark export command."""

import json
import sys
from io import StringIO
from pathlib import Path

import pytest

from patitas._commonmark import _Export
from patitas.export import _main


def convert(source):
    exporter = _Export("guide.md", set())
    result = exporter.convert(source)
    assert exporter.warnings == []
    return result


@pytest.mark.commonmark
def test_preserve_commonmark_examples():
    path = Path(__file__).parent / "fixtures/commonmark_spec_0_31_2.json"
    for example in json.loads(path.read_text()):
        text = example["markdown"]
        assert _Export("guide.md", set()).convert(text) == text, example["example"]


def test_cards_and_title():
    result = convert("""---
title: Start
weight: 1
---

# Start

:::{cards}
:columns: 2

:::{card} Install
:link: /guide/
:badge: New
:description: Get the package

Keep this separate body.
:::{/card}

- [Learn](/learn/) {icon=book badge=Core}
  Tutorial
:::{/cards}
""")
    assert result.count("# Start") == 1
    assert "[Install](/guide/) (New) — Get the package" in result
    assert "Keep this separate body." in result
    assert "- [Learn](/learn/) (Core)\n  Tutorial" in result
    assert ":columns:" not in result


def test_nested_steps_tabs_and_literals():
    sample = '```python title="Python"\n:::{note}\n[[raw]]\n{ref}`literal`\n:::\n```'
    result = convert(
        """::::{steps}
:::{step} Prepare
:::{warning} Slow
Back up the data.
:::
:::{/step}
:::{step} Run
::::{code-tabs}
:sync: test

"""
        + sample
        + """
::::
:::{/step}
::::{/steps}
"""
    )
    assert "**Step 1 — Prepare**" in result and "**Step 2 — Run**" in result
    assert "> **Warning — Slow**\n>\n> Back up the data." in result
    assert "**Python**" in result and sample in result


def test_links_and_code_spans():
    literal = "``x ` [[outside|inside]]\n{doc}`foo` ``"
    result = convert(literal + " [[docs/intro|`Read()`]] and {ref}`Top <top>`")
    assert result == literal + " [`Read()`](/docs/intro/) and [Top](#top)"
    assert convert("    [[example]]\n") == "    [[example]]\n"
    assert convert("<!--\n[[private]]\n-->\n") == "<!--\n[[private]]\n-->\n"


def test_legacy_note_and_checklist():
    assert convert(":::tip[Title]\nText\n:::\n") == "> **Tip — Title**\n>\n> Text\n"
    assert (
        convert(":::{checklist} Start\n:show-progress:\n- [x] Done\n:::\n")
        == "**Start**\n\n- [x] Done\n"
    )


def test_unknown_block_is_literal_and_never_executes():
    raw = ":::{custom} Name\n```bash\nfoo\n```\n:::"
    exporter = _Export("input.md", set())
    assert exporter.convert(raw) == f"````text\n{raw}\n````\n"
    assert "input.md:1: custom" in exporter.warnings[0]


def test_generated_link_rejects_unsafe_scheme():
    exporter = _Export("input.md", set())
    assert "](" not in exporter.convert("[[javascript:bad|Read]]")
    assert exporter.warnings


@pytest.mark.parametrize(
    "source", [":::{tip}\nText", ":::{tip}\n:::{/note}", ":::{cards}\n:gap: a\n:gap: b\n:::"]
)
def test_bad_structure_stops_conversion(source):
    with pytest.raises(ValueError, match="line"):
        _Export("draft.md", set()).convert(source)


def test_directory_snapshot_and_stale_input(tmp_path, monkeypatch, capsys):
    root = tmp_path / "src"
    dest = tmp_path / "out"
    root.mkdir()
    (root / "start").mkdir()
    (root / "start/_index.md").write_text("[Home](/project/)")
    unresolved = ":::{child-cards}\n:columns: 2\n:::"
    original = "[[start#run|Run]]\n\n" + unresolved + "\n"
    page = root / "_index.md"
    page.write_text(original)
    args = ["export", str(root), "-o", str(dest), "--base-path", "/project", "--strict"]
    monkeypatch.setattr(sys, "argv", args)
    assert _main() == 1
    assert not dest.exists()
    assert "_index.md:3: child-cards" in capsys.readouterr().err
    snapshot = tmp_path / "resolved.json"
    snapshot.write_text(json.dumps({"_index.md": {unresolved: "- [Start](start/_index.md)"}}))
    args.extend(["--resolutions", str(snapshot)])
    assert _main() == 0
    assert (
        dest / "_index.md"
    ).read_text() == "[Run](start/_index.md#run)\n\n- [Start](start/_index.md)\n"
    assert (dest / "start/_index.md").read_text() == "[Home](../_index.md)"
    assert page.read_text() == original
    with pytest.raises(SystemExit):
        _main()
    args[3] = str(tmp_path / "again")
    page.write_text(original.replace("columns: 2", "columns: 3"))
    assert _main() == 1
    assert not Path(args[3]).exists()


def test_stdin(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["export", "-"])
    monkeypatch.setattr(sys, "stdin", StringIO(":::{note}\nHello\n:::\n"))
    assert _main() == 0
    assert capsys.readouterr().out == "> **Note**\n>\n> Hello\n"

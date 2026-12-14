"""Portable Markdown export contracts."""

import sys

import pytest

from patitas.export import _main, export_pmd


def test_pmd_uses_existing_translation_and_normalizes_markdown():
    source = """---
title: Guide
private: never-copy
---
:::{note} Read first
See [install](#install).
:::

Install
-------

* _One_
* **Two**

| Item | Quantity |
| :--- | ---: |
| Water | 2 |

~~~python
print("hello")
~~~
"""
    result, notes = export_pmd(source)
    assert not notes
    assert result.startswith("%PMD-0.1\n%PMD:meta\ntitle: Guide\n%PMD:body\n# Guide")
    assert "> **Note — Read first**" in result
    assert "[install](#install)" in result and "## Install {#install}" in result
    assert "- *One*\n- **Two**" in result
    assert "| :--- | ---: |" in result
    assert '```python\nprint("hello")\n```' in result
    assert result.endswith("\n%PMD:end\n")
    assert "never-copy" not in result
    assert export_pmd(source.replace("\n", "\r\n")) == (result, notes)


def test_pmd_section_injection_and_code_escaping():
    source = "%PMD:asset bad\n\n~~~~\n%PMD:end\n\\%PMD:style\n```\n~~~~"
    result, _ = export_pmd(source, title="OK\n%PMD:end")
    assert [line for line in result.splitlines() if line.startswith("%PMD:")] == [
        "%PMD:meta",
        "%PMD:body",
        "%PMD:end",
    ]
    assert "\\%PMD:asset bad" in result
    assert "````\n\\%PMD:end\n\\\\%PMD:style\n```\n````" in result


def test_pmd_links_and_images_never_read_assets(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("DO-NOT-EMBED")
    source = f"[Next](../two/) ![Alt]({secret}) [bad](javascript:alert) [more](#unknown)"
    result, notes = export_pmd(source, base_url="https://example.org/docs/one/")
    assert "[Next](https://example.org/docs/two/)" in result
    assert "DO-NOT-EMBED" not in result and "javascript:" not in result
    assert "Alt" in result and "bad" in result
    assert any("image" in warning for warning in notes)
    assert any("unsafe" in warning for warning in notes)
    plain, notes = export_pmd("[Next](other.md) [more](#absent)")
    assert "Next more" in plain and len(notes) == 2


def test_pmd_font_is_opt_in():
    assert "%PMD:asset" not in export_pmd("text")[0]
    with pytest.raises(ValueError, match="TrueType"):
        export_pmd("text", font=b"not a font")
    document, _ = export_pmd("text", font=b"\x00\x01\x00\x00test")
    assert "%PMD:asset regular font/ttf base64\nAAEAAHRlc3Q=\n%PMD:end" in document


def test_pmd_tree_strict_and_snapshots(tmp_path, monkeypatch, capsys):
    tree, output = tmp_path / "source", tmp_path / "out"
    tree.mkdir()
    (tree / "one.md").write_text("# One")
    (tree / "two.md").write_text(":::{include} dynamic\n:::")
    args = ["export", str(tree), "--format", "pmd", "-o", str(output), "--strict"]
    monkeypatch.setattr(sys, "argv", args)
    assert _main() == 1
    assert not output.exists() and "needs a snapshot" in capsys.readouterr().err
    snapshots = tmp_path / "resolved.json"
    snapshots.write_text('{"two.md": {":::{include} dynamic\\n:::": "Resolved"}}')
    monkeypatch.setattr(sys, "argv", [*args, "--resolutions", str(snapshots)])
    assert _main() == 0
    assert sorted(p.name for p in output.iterdir()) == ["one.pmd", "two.pmd"]
    assert "Resolved" in (output / "two.pmd").read_text()


def test_pmd_presplit_body_and_site_links():
    result, notes = export_pmd(
        "---\nkey: value\n---\n\n[one](/one/) [two](/project/two/) [three](../three/)",
        title="A guide",
        base_url="https://example.org/project/docs/",
        base_path="/project",
    )
    assert not notes
    assert "# A guide" in result and "key: value" in result
    for name in ("one", "two", "three"):
        assert f"[{name}](https://example.org/project/{name}/)" in result


def test_pmd_escaped_blocks_and_decoded_entities():
    result, notes = export_pmd(
        "\\- item\n\n\\# heading\n\na&#13;%PMD:end\n\n[bad](java&#x73;cript:x)",
        base_url="https://example.org/",
    )
    assert "\\- item" in result and "\\# heading" in result
    assert "\r" not in result and result.count("\n%PMD:end") == 1
    assert "cript:x" not in result and notes

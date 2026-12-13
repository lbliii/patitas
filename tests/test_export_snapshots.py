"""Snapshot generator tests. Only the catalog integration needs Furatena."""

import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from markdown_it import MarkdownIt

from patitas._commonmark import _Export

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/export_snapshots.py"
producer = runpy.run_path(str(SCRIPT))


def collect(source):
    finder = producer["_Collector"]("docs/_index.md")
    finder.convert(source)
    return finder.blocks


def page(path, title, weight=10):
    return SimpleNamespace(
        path=Path(path),
        source_path=path,
        meta={"title": title, "description": "A [literal](url)", "weight": weight},
    )


def test_collect_only_replaces_exact_empty_directives():
    block = "::::{related}\n:limit: 1\n:section_title: See also\n::::"
    source = (
        f"```md\n{block}\n```\n\n"
        ":::{related}\nA hand-written paragraph.\n:::\n\n"
        ":::{include} ../file.md\n:::\n\n"
        f"{block}\n"
    )
    [(line, node, original)] = collect(source)
    assert line == 15
    assert original == block
    rendered = producer["_links"](
        node, page("docs/_index.md", "Guide"), [], [page("a.md", "First"), page("b.md", "Second")]
    )
    assert rendered == "**See also**\n\n- [First](../a.md)"
    stale = _Export("docs/_index.md", set(), resolutions={original: rendered})
    changed = original.replace(":limit: 1", ":limit: 2")
    assert changed in stale.convert(changed)
    assert "needs a snapshot" in stale.warnings[0]


@pytest.mark.parametrize(
    ("include", "expected"),
    [
        ("all", ["section/_index.md", "a%20b.md", "z.md"]),
        ("pages", ["a%20b.md", "z.md"]),
        ("sections", ["section/_index.md"]),
    ],
)
def test_child_selection_and_escaping(include, expected):
    [(_, node, _)] = collect(f":::{{child-cards}}\n:include: {include}\n:::")
    children = [
        page("docs/z.md", "X [a](url)"),
        page("docs/a b.md", "X [a](url)"),
        page("docs/section/_index.md", "Section", 5),
    ]
    result = producer["_links"](node, page("docs/_index.md", "Guide"), children, [])
    inline = [c for t in MarkdownIt("commonmark").parse(result) for c in t.children or []]
    assert [c.attrGet("href") for c in inline if c.type == "link_open"] == expected
    assert any("A [literal](url)" in c.content for c in inline)


def test_matching_related_heading_is_not_repeated():
    block = ":::{related}\n:section_title: Next Steps\n:::"
    finder = producer["_Collector"]("guide.md")
    finder.convert(f"## Next steps\n\n{block}\n")
    [(_, node, _)] = finder.blocks
    result = producer["_links"](
        node, page("guide.md", "Guide"), [], [page("a.md", "A")], heading=finder.headings[block]
    )
    assert result == "- [A](a.md)"
    mixed = producer["_Collector"]("guide.md")
    mixed.convert(f"## Next steps\n\n{block}\n\nOther context.\n\n{block}\n")
    assert mixed.headings[block] == ""


def test_unsupported_selectors_are_not_broadened():
    [(_, node, _)] = collect(":::{child-cards}\n:include: unknown\n:::")
    with pytest.raises(ValueError, match="unsupported"):
        producer["_links"](node, page("_index.md", "Home"), [page("a.md", "A")], [])


def generate(root, *args):
    pytest.importorskip("furatena")
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(root), "--mount", "manual", "--edition", "v1", *args],
        text=True,
        capture_output=True,
        timeout=45,
    )


def test_public_snapshots_are_reproducible_and_checked(tmp_path):
    root, other, out, repeat = (tmp_path / p for p in ("one", "two", "out", "repeat"))
    (root / "docs").mkdir(parents=True)
    (root / "docs/_index.md").write_text(":::{child-cards}\n:::\n")
    (root / "docs/guide.md").write_text("---\ntitle: Guide\n---\n:::{related}\n:limit: 1\n:::\n")
    (root / "docs/intro.md").write_text("---\ntitle: Intro\n---\n[[docs/guide]]\n")
    (root / "docs/terms.md").write_text(
        ":::{glossary}\n:tags: parser\n:sorted:\n:show-tags:\n:limit: 1\n:::\n"
    )
    for i, meta in enumerate(
        [
            "draft: true",
            "visibility: private",
            "access: {teams: [staff]}",
            "hidden: true",
            "edition: v2",
            "mount: other",
        ]
    ):
        (root / f"docs/omit{i}.md").write_text(
            f"---\ntitle: A secret\n{meta}\n---\n[[docs/guide]]\n"
        )
    glossary = tmp_path / "terms.yaml"
    glossary.write_text("""terms:
  - {term: Zebra, definition: Later, tags: [parser]}
  - {term: Secret, definition: Internal, tags: [parser], draft: true}
  - {term: Aardvark, definition: Other, tags: [other]}
  - {term: Code, definition: 'Use `code`', tags: [Parser]}
""")
    shutil.copytree(root, other)
    args = ["--strict", "--glossary", glossary]
    for source, dest in [(root, out), (other, repeat)]:
        run = generate(source, *args, "-o", dest)
        assert run.returncode == 0, run.stderr
    for name in ("resolutions.json", "manifest.json"):
        assert (out / name).read_bytes() == (repeat / name).read_bytes()
    raw = (out / "resolutions.json").read_text()
    assert "secret" not in raw.lower() and "omit" not in raw
    snapshots = json.loads(raw)
    assert len(snapshots) == 3
    assert list(snapshots["docs/guide.md"].values()) == ["**Related**\n\n- [Intro](intro.md)"]
    assert list(snapshots["docs/terms.md"].values()) == ["- **Code** — Use `code` (Parser)"]
    # Snapshots select public entries. A whole-tree export still reads all sources.
    public = tmp_path / "public"
    shutil.copytree(root, public, ignore=shutil.ignore_patterns("omit*.md"))
    target = tmp_path / "export"
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "patitas.export",
            public,
            "--strict",
            "--resolutions",
            out / "resolutions.json",
            "-o",
            target,
        ],
        capture_output=True,
        timeout=30,
    )
    assert run.returncode == 0, run.stderr
    assert "[Intro](intro.md)" in (target / "docs/guide.md").read_text()
    assert generate(root, *args, "--check", out).returncode == 0
    assert generate(root, *args, "-o", out).returncode == 2
    assert (out / "resolutions.json").read_text() == raw
    (root / "docs/intro.md").write_text("No longer links to the guide.")
    assert generate(root, *args, "--check", out).returncode == 1
    glossary.write_text(glossary.read_text().replace("Later", "Changed"))
    assert generate(other, *args, "--check", out).returncode == 1


def test_empty_or_unsafe_selections_stay_unresolved(tmp_path):
    root, out = tmp_path / "source", tmp_path / "snapshots"
    root.mkdir()
    (root / "guide.md").write_text(
        ":::{related}\n:::\n\n:::{child-cards}\n:::\n\n"
        ":::{glossary}\n:source: ../secret.yaml\n:tags: test\n:::\n"
    )
    run = generate(root, "--strict", "-o", out)
    assert run.returncode == 1 and not out.exists()
    assert "guide.md:1: related" in run.stderr and "guide.md:4: child-cards" in run.stderr
    assert "guide.md:7: glossary: unsupported" in run.stderr
    run = generate(root, "-o", out)
    assert run.returncode == 0 and json.loads((out / "resolutions.json").read_text()) == {}
    (root / "guide").mkdir()
    (root / "guide/_index.md").write_text("Collision")
    run = generate(root, "-o", tmp_path / "collision")
    assert run.returncode == 2 and "ambiguous catalog route" in run.stderr


def test_card_backlinks_and_glossary_terms_are_source_scoped(tmp_path):
    pytest.importorskip("furatena")
    root = tmp_path / "docs"
    root.mkdir()
    card = ":::{card} Install\n:link: ./install?mode=fast#intro\n:::\n"
    (root / "_index.md").write_text("---\ntitle: Start\n---\n" + card + card)
    (root / "draft.md").write_text("---\ndraft: true\n---\n" + card)
    (root / "example.md").write_text("```md\n" + card + "```\n")
    related = ":::{related}\n:::"
    term = "{gterm}`Hypermedia`"
    (root / "install.md").write_text(f"A {term} site.\n\n{related}\n")
    glossary = tmp_path / "glossary.yaml"
    glossary.write_text("terms:\n  - {term: Hypermedia, definition: Linked content, tags: [web]}\n")
    bundle = producer["build"](root, "manual", "v1", glossary)
    values = bundle["resolutions.json"]["install.md"]
    assert values[related] == "**Related**\n\n- [Start](_index.md)"
    assert "Linked content" in values[term]
    glossary.write_text(
        "terms:\n  - {term: Hypermedia, definition: Hidden, tags: [web], draft: true}\n"
    )
    other = producer["build"](root, "manual", "v1", glossary)
    assert term not in other["resolutions.json"]["install.md"]
    assert "Hidden" not in str(other)
    assert other["manifest.json"]["pending"]


def test_stage_public_modules_and_preserve_authored_index(tmp_path):
    pytest.importorskip("furatena")
    stage = runpy.run_path(str(SCRIPT.with_name("stage_autodoc.py")))["stage"]
    site = tmp_path / "site"
    (site / "content/api").mkdir(parents=True)
    (site / "config").mkdir()
    (site / "config/autodoc.yaml").write_text(
        "autodoc:\n  python:\n    source_dirs: [pkg]\n    include_private: false\n"
    )
    (site / "pkg").mkdir()
    for name in ("__init__", "public", "_internal"):
        (site / "pkg" / f"{name}.py").write_text('"""Package docs."""\ndef example(): pass\n')
    first = tmp_path / "first"
    stage(site, first)
    assert "pkg" in (first / "api/_index.md").read_text()
    assert (first / "api/pkg/public/_index.md").is_file()
    assert not any("_internal" in str(p.relative_to(first)) for p in first.rglob("*.md"))
    assert "_internal" not in (first / "api/_index.md").read_text()
    authored = "Authored copy.\n\n:::{child-cards}\n:include: sections\n:::\n"
    (site / "content/api/_index.md").write_text(authored)
    second = tmp_path / "second"
    stage(site, second)
    assert (second / "api/_index.md").read_text() == authored
    bundle = producer["build"](second, "manual", "v1")
    assert "pkg/_index.md" in str(bundle["resolutions.json"]["api/_index.md"])
    with pytest.raises(FileExistsError):
        stage(site, second)
    (site / "content/api/pkg.md").write_text("Conflicting route")
    with pytest.raises(ValueError, match="collision"):
        stage(site, tmp_path / "third")
    assert not (tmp_path / "third").exists()

"""Internal guides move with their source tree. Standalone exports stay strict."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]


def export(repo, dest, *, standalone=False):
    command = (
        ["-m", "patitas.export"] if standalone else [str(ROOT / "scripts/export_repository.py")]
    )
    return subprocess.run(
        [sys.executable, *command, repo, "--strict", "-o", dest],
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        text=True,
        timeout=30,
    )


def checkout(root, files):
    root.mkdir()
    subprocess.run(["git", "init", "-q", root], check=True)
    for key, content in files.items():
        path = root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", root, "add", "--", "."], check=True)


def test_repository_references_require_real_targets_and_preserve_layout(tmp_path):
    repo, dest = tmp_path / "repo", tmp_path / "out"
    links = (
        "[License](../LICENSE) [Build](../Makefile) [Tests](../tests/) "
        "[App](../examples/greet) [Guide](../site/content/docs/go.md?raw=1#quick) "
        "[Contributing](../CONTRIBUTING.md) [Plans](plans/) [Home](../README.md)\n"
    )
    checkout(
        repo,
        {
            "README.md": "[Notes](docs/notes.md)\n",
            "docs/notes.md": links,
            "docs/plans/draft.md": "# Plan\n",
            "LICENSE": "MIT",
            "Makefile": "check:",
            "tests/test.py": "",
            "examples/greet/main.py": "",
            "CONTRIBUTING.md": "# Join\n",
            "site/content/docs/go.md": "## Quick\n\n:::{related}\n:::\n",
        },
    )
    result = export(repo, dest)
    assert result.returncode == 0, result.stderr
    assert (dest / "docs/notes.md").read_text() == links
    assert {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()} == {
        "README.md",
        "docs/notes.md",
        "docs/plans/draft.md",
    }
    assert export(repo, dest).returncode == 2
    assert export(repo, repo / "out").returncode == 2
    assert export(dest, tmp_path / "alone", standalone=True).returncode == 1


@pytest.mark.parametrize(
    "url",
    [
        "../missing.md",
        "../gone.md",
        "../local.md",
        "../escape.md",
        "../../external.md",
        "/docs/not-real",
    ],
)
def test_unverified_references_block_the_entire_overlay(tmp_path, url):
    repo, dest = tmp_path / "repo", tmp_path / "out"
    checkout(repo, {"README.md": "# Start\n", "docs/page.md": f"[Link]({url})", "gone.md": "old"})
    (repo / "gone.md").unlink()
    (repo / "local.md").write_text("untracked")
    (tmp_path / "external.md").write_text("outside")
    (repo / "escape.md").symlink_to(tmp_path / "external.md")
    subprocess.run(["git", "-C", repo, "add", "escape.md"], check=True)
    result = export(repo, dest)
    assert result.returncode == 1 and not dest.exists()
    assert f"docs/page.md:1: no exported page for '{url}'" in result.stderr


def test_css_example_needs_its_closer_and_keeps_its_bytes(tmp_path):
    repo, dest = tmp_path / "repo", tmp_path / "out"
    css = ":root {\n    --code-bg: light-dark(#e2e8f0, #334155);\n}\n"
    source = "Darker code blocks\n\n```css\n" + css
    checkout(repo, {"docs/typography.md": source})
    result = export(repo, dest)
    assert result.returncode == 1 and not dest.exists()
    assert "typography.md:3: unclosed code fence" in result.stderr
    (repo / "docs/typography.md").write_text(source + "```\n")
    assert export(repo, dest).returncode == 0
    tokens = MarkdownIt("commonmark").parse((dest / "docs/typography.md").read_text())
    assert [(t.info, t.content) for t in tokens if t.type == "fence"] == [("css", css)]

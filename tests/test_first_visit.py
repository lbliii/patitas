"""Run the Python a reader copies and check the output printed underneath."""

import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest
from markdown_it import MarkdownIt

import patitas

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "site/content"


@pytest.mark.parametrize(
    "page",
    [
        ROOT / "README.md",
        CONTENT / "_index.md",
        CONTENT / "docs/get-started/_index.md",
        CONTENT / "docs/get-started/quickstart.md",
        CONTENT / "docs/reference/nodes.md",
        CONTENT / "docs/directives/_index.md",
        CONTENT / "docs/extending/plugins.md",
        CONTENT / "docs/extending/custom-directives.md",
        CONTENT / "product/profiles.md",
        CONTENT / "product/tree.md",
        CONTENT / "use-cases/outline.md",
    ],
    ids=lambda path: str(path.relative_to(ROOT)),
)
def test_printed_examples(page: Path) -> None:
    code = []
    expected = []
    for block in MarkdownIt("commonmark").parse(page.read_text(encoding="utf-8")):
        if block.type != "fence":
            continue
        if block.info == "python":
            code.append(block.content)
        elif block.info in {"html", "text"}:
            expected.append(block.content)
    assert expected, f"No example output found in {page}"

    # Use a fresh interpreter so process-wide icon and highlighting hooks from
    # other tests cannot change the output a new reader sees.
    result = subprocess.run(
        [sys.executable, "-c", "\n".join(code)],
        env={**os.environ, "PYTHONPATH": str(Path(patitas.__file__).resolve().parents[1])},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "".join(expected)


def test_basic_scripts(capsys: pytest.CaptureFixture[str]) -> None:
    basic = ROOT / "examples/basic"
    runpy.run_path(str(basic / "hello_markdown.py"))
    title = '<h1 id="release-notes">Release notes</h1>\n'
    heading = '<h2 id="install">Install</h2>\n'
    assert capsys.readouterr().out == title + "<p>Install</p>\n" + title + heading

    runpy.run_path(str(basic / "markdown_class.py"))
    menu, html = capsys.readouterr().out.split(title)
    assert menu == "1 Release notes\n2 Install\n"
    assert "# a comment" in html and html.endswith(heading)

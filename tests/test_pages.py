"""Exercise the deployed site with the optional docs group installed."""

import json
import os
import re
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

import pytest


def _production_output(tmp_path: Path) -> Path:
    # CI must validate the exact directory about to be uploaded.
    if "PATITAS_PAGES_OUTPUT" in os.environ:
        return Path(os.environ["PATITAS_PAGES_OUTPUT"])
    if find_spec("bengal") is None:
        pytest.skip("local production builds require the docs dependency group")
    root = Path(__file__).resolve().parents[1]
    site = tmp_path / "site"
    for folder in ("content", "config", "templates"):
        shutil.copytree(root / "site" / folder, site / folder)
    shutil.copytree(root / "src" / "patitas", tmp_path / "src" / "patitas")
    subprocess.run(
        [sys.executable, "-m", "bengal", "build", "--environment", "production", "--strict"],
        cwd=site,
        check=True,
        timeout=120,
    )

    return site / "public"


def _missing_html(public: Path) -> list[Path]:
    # Bengal can emit Markdown and a JSON search index even when HTML rendering fails.
    expected = {public / "index.html", public / "docs/index.html", public / "api/index.html"}
    expected.update(page.with_suffix(".html") for page in public.rglob("index.md"))
    return sorted(
        page.relative_to(public)
        for page in expected
        if not page.is_file() or not page.stat().st_size
    )


def test_rejects_json_homepage_and_incomplete_guide(tmp_path: Path):
    (tmp_path / "index.json").write_text("{}")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/index.md").write_text("# Guide")
    (tmp_path / "api").mkdir()
    (tmp_path / "api/index.html").touch()
    assert _missing_html(tmp_path) == [
        Path("api/index.html"),
        Path("docs/index.html"),
        Path("index.html"),
    ]


def test_production_build_emits_html_for_guides_and_dated_releases(tmp_path: Path):
    public = _production_output(tmp_path)
    assert not _missing_html(public)
    assert "Why Use Patitas" in (public / "index.html").read_text(encoding="utf-8")
    assert "Get Started" in (public / "docs/get-started/index.html").read_text(encoding="utf-8")
    release = (public / "releases/0.5.0/index.html").read_text(encoding="utf-8")
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', release, re.S)
    articles = [json.loads(block) for block in blocks]
    article = next(item for item in articles if item["@type"] == "TechArticle")
    assert article["datePublished"].startswith("2026-12-13")

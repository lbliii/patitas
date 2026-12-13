"""Exercise the deployed site with the optional docs group installed."""

import json
import re
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

import pytest


@pytest.mark.skipif(find_spec("bengal") is None, reason="requires the docs dependency group")
def test_production_build_emits_html_for_guides_and_dated_releases(tmp_path: Path):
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

    # The generator can exit successfully with only JSON and Markdown for a route.
    public = site / "public"
    missing = [
        page.relative_to(public)
        for page in public.rglob("index.md")
        if not page.with_suffix(".html").is_file()
    ]
    assert not missing
    assert "Why Use Patitas" in (public / "index.html").read_text(encoding="utf-8")
    assert "Get Started" in (public / "docs/get-started/index.html").read_text(encoding="utf-8")
    release = (public / "releases/0.5.0/index.html").read_text(encoding="utf-8")
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', release, re.S)
    articles = [json.loads(block) for block in blocks]
    article = next(item for item in articles if item["@type"] == "TechArticle")
    assert article["datePublished"].startswith("2026-12-13")

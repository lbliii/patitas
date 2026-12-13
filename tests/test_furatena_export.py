"""The optional publisher check must fail before any Markdown is written."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("furatena")
ROOT = Path(__file__).parents[1]


def run(script, source, *args):
    return subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / script),
            source,
            "--mount",
            "manual",
            "--edition",
            "v1",
            *args,
        ],
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join([str(ROOT / "src"), os.environ.get("PYTHONPATH", "")]),
        },
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_checked_export_recomputes_snapshots_even_when_the_block_did_not_change(tmp_path):
    root, bundle, dest = (tmp_path / name for name in ("root", "bundle", "dest"))
    root.mkdir()
    (root / "_index.md").write_text(":::{child-cards}\n:::\n")
    child = root / "child.md"
    child.write_text("---\ntitle: Before\n---\n# Child\n")
    generated = run("export_snapshots.py", root, "-o", bundle)
    assert generated.returncode == 0, generated.stderr
    child.write_text("---\ntitle: After\n---\n# Child\n")
    stale = run("export_furatena.py", root, "--snapshots", bundle, "-o", dest)
    assert stale.returncode == 1 and "stale" in stale.stderr and not dest.exists()
    fresh = run("export_furatena.py", root, "-o", dest)
    assert fresh.returncode == 0, fresh.stderr
    assert "[After](child.md)" in (dest / "_index.md").read_text()
    assert "Before" not in (dest / "_index.md").read_text()


def test_anchor_and_generated_endpoint_checks_preflight_the_whole_tree(tmp_path):
    root, public, dest = (tmp_path / name for name in ("root", "public", "out"))
    root.mkdir()
    (public / "guide").mkdir(parents=True)
    (root / "guide.md").write_text("## `auth_spec`\n\n## `auth_spec`\n")
    link = "[Help](/manual/guide/?lang=en#auth_spec-1)"
    index = root / "_index.md"
    index.write_text(f"{link}\n\n[Graph](/manual/catalog.json?x=1)\n")
    html = public / "guide/index.html"
    html.write_text('<h2 id="auth_spec">First</h2>')
    (public / "export.manifest.json").write_text(
        json.dumps(
            {
                "target": "static",
                "base_path": "/manual",
                "artifacts": [{"path": "catalog.json", "bytes": 2}],
            }
        )
    )
    args = ("export_furatena.py", root, "--base-path", "/manual", "--public", public, "-o", dest)
    bad = run(*args)
    assert bad.returncode == 1 and not dest.exists()
    assert "_index.md:1:" in bad.stderr and "missing heading anchor" in bad.stderr
    assert "catalog.json" in bad.stderr and "missing or unsafe artifact" in bad.stderr
    html.write_text('<h2 id="auth_spec-1">Second</h2>')
    artifact = public / "catalog.json"
    artifact.write_text('{"stale":true}')
    stale = run(*args)
    assert (
        stale.returncode == 1 and "stale generated endpoint" in stale.stderr and not dest.exists()
    )
    artifact.write_text("{}")
    index.write_text("[Escaped](/manual/%2e%2e/catalog.json)\n")
    escaped = run(*args)
    assert escaped.returncode == 1 and "outside" in escaped.stderr and not dest.exists()
    index.write_text(f"{link}\n\n[Graph](/manual/catalog.json?x=1)\n")
    good = run(*args)
    assert good.returncode == 0, good.stderr
    assert (dest / "_index.md").read_text() == (
        "[Help](guide.md?lang=en#auth_spec-1)\n\n[Graph](/manual/catalog.json?x=1)\n"
    )


def test_heading_punctuation_and_inline_code_use_publisher_slugs(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    dest = tmp_path / "out"
    text = (
        "[Colors](#color-depth--fallback)\n\n"
        "[Limits](#per-worker-limits-the-aggregate-is-limit--workers)\n\n"
        "## Color Depth & Fallback\n\n"
        "## Per-Worker Limits: the aggregate is `limit x workers`\n"
    )
    page = root / "page.md"
    page.write_text(text)
    failed = run("export_furatena.py", root, "-o", dest)
    assert failed.returncode == 1 and not dest.exists()
    assert failed.stderr.count("missing heading anchor") == 2
    page.write_text(
        text.replace("depth--fallback", "depth-fallback").replace(
            "limit--workers", "limit-x-workers"
        )
    )
    good = run("export_furatena.py", root, "-o", dest)
    assert good.returncode == 0, good.stderr

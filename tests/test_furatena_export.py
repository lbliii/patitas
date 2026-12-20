"""The optional publisher check must fail before any Markdown is written."""

import hashlib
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


def record(name, data):
    return {
        "path": name,
        "bytes": len(data),
        "fingerprint": "sha256:" + hashlib.sha256(data).hexdigest(),
    }


def stamp(root, public):
    """Make the synthetic endpoint fixture describe this exact local app."""
    from furatena.catalog.static_provenance import static_build_inputs

    app = root.parent / "site"
    app.mkdir(exist_ok=True)
    (app / "docs.yaml").write_text(
        "mounts:\n  - id: manual\n    content_root: ../root\n    default: true\n"
    )
    path = public / "export.manifest.json"
    manifest = json.loads(path.read_text())
    manifest["fingerprints"] = {"build": static_build_inputs(app, base_path="/manual", site_url="")}
    path.write_text(json.dumps(manifest))
    return app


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
                "artifacts": [record("catalog.json", b"{}")],
            }
        )
    )
    app = stamp(root, public)
    args = (
        "export_furatena.py",
        root,
        "--base-path",
        "/manual",
        "--public",
        public,
        "--app-root",
        app,
        "-o",
        dest,
    )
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
    stamp(root, public)
    escaped = run(*args)
    assert escaped.returncode == 1 and "outside" in escaped.stderr and not dest.exists()
    index.write_text(f"{link}\n\n[Graph](/manual/catalog.json?x=1)\n")
    stamp(root, public)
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


@pytest.fixture
def provider(tmp_path):
    root, public, out = (tmp_path / name for name in ("root", "public", "out"))
    (root / "docs").mkdir(parents=True)
    (root / "docs/guide.md").write_text("[Graph](/manual/catalog.json?x=1#v1)\n")
    files = {
        "catalog.json": b'{"v":1}',
        "llms.txt": b"- [Docs](/manual/llms/docs.txt)\n",
        "llms/docs.txt": b"## Install\n",
        "objects.inv": b"\x00\xff\x01",
        "static/a b.svg": b"<svg/>",
        "unused.json": b"{}",
    }
    for name, payload in files.items():
        path = public / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    manifest = {
        "target": "static",
        "base_path": "/manual",
        "artifacts": [record(k, v) for k, v in files.items()],
    }
    (public / "export.manifest.json").write_text(json.dumps(manifest))
    stamp(root, public)
    return root, public, out


def checked(provider, *args):
    root, public, out = provider
    return run(
        "export_furatena.py",
        root,
        "--base-path",
        "/manual",
        "--public",
        public,
        "--app-root",
        root.parent / "site",
        "-o",
        out,
        *args,
    )


def test_release_feed_option_is_part_of_the_verified_build(provider):
    from furatena.catalog.static_provenance import static_build_inputs

    root, public, out = provider
    app = root.parent / "site"
    path = public / "export.manifest.json"
    manifest = json.loads(path.read_text())
    manifest["fingerprints"]["build"] = static_build_inputs(
        app, base_path="/manual", site_url="", release_feed=True
    )
    path.write_text(json.dumps(manifest))
    stale = checked(provider, "--bundle")
    assert stale.returncode == 1 and "options" in stale.stderr and not out.exists()

    manifest["release_feed"] = "false"
    path.write_text(json.dumps(manifest))
    invalid = checked(provider, "--bundle")
    assert invalid.returncode == 1 and "invalid release feed option" in invalid.stderr
    assert not out.exists()

    manifest["release_feed"] = True
    path.write_text(json.dumps(manifest))
    fresh = checked(provider, "--bundle")
    assert fresh.returncode == 0, fresh.stderr
    assert (out / "_furatena/catalog.json").read_bytes() == (public / "catalog.json").read_bytes()


@pytest.mark.parametrize("flags", [(), ("--bundle",)])
def test_reject_same_size_substitution_before_writing(provider, flags):
    _, public, out = provider
    (public / "catalog.json").write_bytes(b'{"v":2}')
    result = checked(provider, *flags)
    assert result.returncode == 1 and not out.exists()
    assert "SHA-256" in result.stderr and "guide.md:1" in result.stderr


def test_bundle_relocates_real_links_and_includes_verified_mount_indexes(provider):
    root, public, out = provider
    (root / "_index.md").write_text("[Catalog](/manual/catalog.json)\n")
    with (root / "docs/guide.md").open("a") as stream:
        stream.write("""
![Logo](/manual/static/a%20b.svg)
[AI][index]
[Inventory](/manual/objects.inv "Search")
[Web](https://example.org/manual/catalog.json)
`[Example](/manual/catalog.json)`

[index]: </manual/llms.txt>

```md
[Graph](/manual/catalog.json)
```
""")
    stamp(root, public)
    result = checked(provider, "--bundle")
    assert result.returncode == 0, result.stderr
    text = (out / "docs/guide.md").read_text()
    assert "[Graph](../_furatena/catalog.json?x=1#v1)" in text
    assert "![Logo](../_furatena/static/a%20b.svg)" in text
    assert "[index]: <../_furatena/llms.txt>" in text
    assert '[Inventory](../_furatena/objects.inv "Search")' in text
    assert "[Web](https://example.org/manual/catalog.json)" in text
    assert "`[Example](/manual/catalog.json)`" in text
    assert "```md\n[Graph](/manual/catalog.json)\n```" in text
    assert (out / "_index.md").read_text() == "[Catalog](_furatena/catalog.json)\n"
    folder = out / "_furatena"
    names = ["catalog.json", "llms.txt", "llms/docs.txt", "objects.inv", "static/a b.svg"]
    expected = ""
    for name in sorted(names):
        payload = (public / name).read_bytes()
        assert (folder / name).read_bytes() == payload
        expected += f"{hashlib.sha256(payload).hexdigest()}  {name}\n"
    assert (folder / "SHA256SUMS").read_text() == expected
    assert "](llms/docs.txt)" in (folder / "index.md").read_text()
    assert not (folder / "unused.json").exists()
    assert not (folder / "export.manifest.json").exists()


@pytest.mark.parametrize(
    "problem", ["no-digest", "duplicate", "symlink", "reserved", "stale-child", "unlisted-asset"]
)
def test_bundle_fails_closed_for_incomplete_or_ambiguous_inputs(provider, problem):
    root, public, out = provider
    path = public / "export.manifest.json"
    data = json.loads(path.read_text())
    if problem == "no-digest":
        data["artifacts"][0].pop("fingerprint")
    elif problem == "duplicate":
        data["artifacts"].append(data["artifacts"][0])
    elif problem == "symlink":
        original = public / "catalog.json"
        original.rename(public / "other.json")
        original.symlink_to(public / "other.json")
    elif problem == "reserved":
        (root / "_furatena").mkdir()
        (root / "_furatena/index.md").write_text("Authored page")
    elif problem == "stale-child":
        (root / "_index.md").write_text("[AI](/manual/llms.txt)")
        (public / "llms/docs.txt").write_bytes(b"## Corrupt\n")
    elif problem == "unlisted-asset":
        (root / "_index.md").write_text("![Logo](/manual/static/a%20b.svg)")
        data["artifacts"] = [item for item in data["artifacts"] if item["path"] != "static/a b.svg"]
    path.write_text(json.dumps(data))
    stamp(root, public)
    result = checked(provider, "--bundle")
    assert result.returncode in (1, 2) and not out.exists()
    assert "unrecognized arguments" not in result.stderr


def test_reserved_bundle_index_cannot_be_a_directory(provider):
    root, public, out = provider
    name = "index.md/data.json"
    (root / "_index.md").write_text(f"[Data](/manual/{name})")
    (public / name).parent.mkdir()
    (public / name).write_bytes(b"{}")
    path = public / "export.manifest.json"
    manifest = json.loads(path.read_text())
    manifest["artifacts"].append(record(name, b"{}"))
    path.write_text(json.dumps(manifest))
    stamp(root, public)
    result = checked(provider, "--bundle")
    assert result.returncode == 1 and "reserved" in result.stderr
    assert not out.exists()


@pytest.mark.parametrize(
    "change", ["source", "config", "lock", "mount", "legacy", "options", "epoch"]
)
def test_matching_old_public_tree_is_rejected_before_writing(provider, change, monkeypatch):
    root, public, out = provider
    app = root.parent / "site"
    path = public / "export.manifest.json"
    manifest = json.loads(path.read_text())
    if change == "source":
        (root / "extra.md").write_text("# New page")
    elif change == "config":
        config = app / "docs.yaml"
        config.write_text(config.read_text() + "site:\n  name: New identity\n")
    elif change == "lock":
        (app / "uv.lock").write_text("version = 1\n")
    elif change == "mount":
        config = app / "docs.yaml"
        config.write_text(config.read_text().replace("id: manual", "id: other"))
    elif change == "legacy":
        del manifest["fingerprints"]["build"]
    elif change == "options":
        manifest["site_url"] = "https://different.example"
    else:
        monkeypatch.setenv("SOURCE_DATE_EPOCH", "1600000000")
    path.write_text(json.dumps(manifest))
    result = checked(provider, "--bundle")
    assert result.returncode == 1 and not out.exists(), result.stderr
    assert "provenance" in result.stderr and "fura build --full" in result.stderr


def test_unrelated_public_tree_cannot_be_reused_even_without_bundling(provider):
    root, public, out = provider
    other = root.parent / "other"
    other.mkdir()
    (other / "guide.md").write_text("[Graph](/manual/catalog.json)")
    result = checked((other, public, out))
    assert result.returncode == 1 and "mount" in result.stderr and not out.exists()


def test_repeated_offline_exports_are_byte_identical(provider):
    root, public, first = provider
    second = root.parent / "another"
    result = checked(provider, "--bundle")
    assert result.returncode == 0, result.stderr
    page = root / "docs/guide.md"
    os.utime(page, (1800000000, 1800000000))
    result = checked((root, public, second), "--bundle")
    assert result.returncode == 0, result.stderr

    def tree(folder):
        return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}

    assert tree(first) == tree(second)

"""Run the portable Markdown contract against reviewed public documentation trees."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "scripts/export_repositories.json"
PEERS = {
    "chirp",
    "furatena",
    "kida",
    "milo-cli",
    "plume",
    "pounce",
    "rosettes",
    "zoomies",
}
STATIC = {"chirp", "furatena", "kida", "pounce"}


class GateError(Exception):
    """A checked input or output failed the export contract."""


def revisions(path=PINS):
    pins = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(pins, dict) or set(pins) != PEERS:
        raise GateError("repository inventory differs from the expected stack")
    for name, revision in pins.items():
        if not isinstance(revision, str) or not re.fullmatch("[0-9a-f]{40}", revision):
            raise GateError(f"{name} needs a full commit SHA")
    return pins


def fetch(workspace, pins, candidate=None):
    workspace.mkdir()
    for name, revision in pins.items():
        repo = workspace / name
        if name == "furatena" and candidate:
            revision = subprocess.check_output(
                ["git", "-C", candidate, "rev-parse", "HEAD"], text=True
            ).strip()
            subprocess.run(
                ["git", "clone", "--quiet", "--no-hardlinks", candidate, repo], check=True
            )
            verify_checkout(repo, revision)
            continue
        print(f"Fetching {name} at {revision}", flush=True)
        subprocess.run(["git", "init", "--quiet", repo], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                repo,
                "fetch",
                "--quiet",
                "--depth=1",
                "--no-tags",
                f"https://github.com/lbliii/{name}.git",
                revision,
            ],
            check=True,
            timeout=120,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        subprocess.run(["git", "-C", repo, "checkout", "--quiet", "--detach", revision], check=True)
        verify_checkout(repo, revision)


def verify_checkout(repo, revision):
    head = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
    if head != revision:
        raise GateError(f"{repo.name} checkout does not match the reviewed revision")
    if subprocess.check_output(["git", "-C", repo, "status", "--porcelain"]):
        raise GateError(f"{repo.name} checkout has local changes")


def run(*args, env=None):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True, timeout=300, env=env)


def tree(folder):
    if not folder.is_dir():
        raise GateError(f"missing output tree {folder.name}")
    result = {}
    for path in folder.rglob("*"):
        if path.is_symlink():
            raise GateError(f"unexpected output symlink in {folder.name}")
        if path.is_file():
            result[path.relative_to(folder).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    if not result:
        raise GateError(f"empty output tree {folder.name}")
    return result


def same(label, expected, actual):
    if expected != actual:
        keys = sorted(
            k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k)
        )
        raise GateError(f"{label} differs at {keys[:5]}")


def verify_pages(source, output, names):
    from markdown_it import MarkdownIt

    reader = MarkdownIt("commonmark")

    def fences(path):
        return [
            (t.info, t.content)
            for t in reader.parse(path.read_text(encoding="utf-8"))
            if t.type == "fence"
        ]

    exported = tree(output)
    if set(exported) != names:
        raise GateError(f"Markdown inventory changed: {sorted(set(exported) ^ names)[:5]}")
    for name in sorted(names):
        if fences(source / name) != fences(output / name):
            raise GateError(f"code fence order, language or bytes changed in {name}")
    return exported


def repository(repo, folder):
    raw = subprocess.check_output(["git", "-C", repo, "ls-files", "-z", "--", "README.md", "docs"])
    names = {os.fsdecode(name) for name in raw.split(b"\0") if name.endswith(b".md")}
    if "README.md" not in names:
        raise GateError("missing tracked README.md")
    run("scripts/export_repository.py", repo, "--strict", "-o", folder)
    verify_pages(repo, folder, names)
    return len(names)


def verify_offline(hosted, offline):
    from markdown_it import MarkdownIt

    reader = MarkdownIt("commonmark")

    def links(path):
        for block in reader.parse(path.read_text(encoding="utf-8")):
            for token in block.children or ():
                if token.type in ("link_open", "image"):
                    yield urlsplit(
                        str(token.attrGet("href" if token.type == "link_open" else "src") or "")
                    )

    copies = offline / "_furatena"
    for page in hosted.rglob("*.md"):
        local = offline / page.relative_to(hosted)
        for before, after in zip(links(page), links(local), strict=True):
            if before.scheme or before.netloc or not before.path.startswith("/"):
                if before != after:
                    raise GateError(f"unrelated link changed in {page.name}")
                continue
            target = (local.parent / unquote(after.path)).resolve()
            if (
                after.scheme
                or after.netloc
                or after.path.startswith("/")
                or (before.query, before.fragment) != (after.query, after.fragment)
                or not target.is_relative_to(copies)
                or not target.is_file()
                or not unquote(before.path).endswith("/" + target.relative_to(copies).as_posix())
            ):
                raise GateError(f"broken offline destination in {page.name}")
    if copies.exists():
        payloads = tree(copies)
        if not {"SHA256SUMS", "index.md"} <= payloads.keys():
            raise GateError("missing checksum list or offline index")
        sums = (copies / "SHA256SUMS").read_text(encoding="utf-8")
        del payloads["SHA256SUMS"], payloads["index.md"]
        indexed = {
            unquote(link.path)
            for link in links(copies / "index.md")
            if not link.scheme and not link.netloc
        }
        if indexed != set(payloads):
            raise GateError("offline index does not cover the bundled files")
        if not payloads or sums != "".join(
            f"{digest}  {name}\n" for name, digest in sorted(payloads.items())
        ):
            raise GateError("offline checksums do not match bundled files")


def static_build(app, mount, folder):
    public = folder / "public"
    prefix = "" if mount == "furatena" else "/" + mount
    folder.mkdir()
    # The build writes its catalog under FURA_OUTPUT_ROOT/frozen, next to the public site.
    run(
        "-c",
        "from furatena.cli.main import main; main()",
        "--app-root",
        app,
        "build",
        "--full",
        "--base-path",
        prefix,
        "--base-url",
        "https://lbliii.github.io" + prefix,
        public,
        env={**os.environ, "FURA_OUTPUT_ROOT": str(folder)},
    )
    manifest = json.loads((public / "export.manifest.json").read_bytes())
    if not manifest["fingerprints"].get("build"):
        raise GateError("missing build provenance")
    for item in manifest["artifacts"]:
        digest = item.get("fingerprint")
        if item["path"].endswith((".json", ".txt", ".xml", ".inv")) and not digest:
            raise GateError(f"missing static fingerprint for {item['path']}")
        if (
            digest
            and digest
            != "sha256:" + hashlib.sha256((public / item["path"]).read_bytes()).hexdigest()
        ):
            raise GateError(f"stale static file {item['path']}")
    return ["--app-root", app, "--public", public]


def site(source, mount, folder, app=None):
    folder.mkdir()
    glossary = source.parent / "data/glossary.yaml"
    if source.parent.name == "content":
        glossary = source.parent.parent / "data/glossary.yaml"
    if mount == "rosettes":
        staged = folder / "staged"
        run("scripts/stage_autodoc.py", source.parent, "-o", staged)
        source = staged
    args = [source, "--mount", mount, "--edition", "current"]
    if glossary.is_file():
        args.extend(["--glossary", glossary])
    snapshots = folder / "snapshots"
    run("scripts/export_snapshots.py", *args, "--strict", "-o", snapshots)
    run("scripts/export_snapshots.py", *args, "--check", snapshots)
    prefix = "/" + mount
    strict = folder / "strict"
    run(
        "-m",
        "patitas.export",
        source,
        "--strict",
        "--base-path",
        prefix,
        "--resolutions",
        snapshots / "resolutions.json",
        "-o",
        strict,
    )
    names = {p.relative_to(source).as_posix() for p in source.rglob("*.md")}
    expected = verify_pages(source, strict, names)
    checked = ["scripts/export_furatena.py", *args, "--base-path", prefix, "--snapshots", snapshots]
    public = static_build(app, mount, folder / "first") if app else []
    hosted = folder / "hosted"
    run(*checked, *public, "-o", hosted)
    same("strict and checked Markdown", expected, tree(hosted))
    offline = folder / "offline"
    run(*checked, *public, "--bundle", "-o", offline)
    verify_offline(hosted, offline)
    if not app:
        same("standalone offline Markdown", expected, tree(offline))
    if app:
        repeat = static_build(app, mount, folder / "second")
        same("static manifests", tree_manifest(folder / "first"), tree_manifest(folder / "second"))
        run(*checked, *repeat, "--bundle", "-o", folder / "repeat")
        same("repeated offline bundles", tree(offline), tree(folder / "repeat"))
    return len(names)


def tree_manifest(folder):
    return json.loads((folder / "public/export.manifest.json").read_bytes())


def check(workspace, output):
    repos = {name: workspace / name for name in PEERS}
    repos["patitas"] = ROOT
    for name, repo in sorted(repos.items()):
        print(f"Checking {name}", flush=True)
        guides = repository(repo, output / f"{name}-guides")
        app = repo / ("app" if name == "furatena" else "site")
        source = repo / "content/furatena" if name == "furatena" else app / "content"
        pages = site(source, name, output / name, app if name in STATIC else None)
        print(f"{name} verified {guides} internal files and {pages} site pages", flush=True)

    # The bundled Chirp tree has diverged from the standalone site. Build it
    # with Chirp's configuration and API sources, never the standalone catalog.
    print("Checking bundled Chirp", flush=True)
    mirror = output / "mirror"
    mirror.mkdir()
    subprocess.run(
        ["git", "-C", repos["chirp"], "checkout-index", "--all", f"--prefix={mirror}/"],
        check=True,
    )
    content = mirror / "site/content"
    content.rename(mirror / "standalone-content")
    shutil.copytree(repos["furatena"] / "content/chirp", content)
    pages = site(content, "chirp", output / "bundled", mirror / "site")
    print(f"Bundled Chirp verified {pages} pages", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--furatena", type=Path, help="Test the commit in this Furatena checkout instead of the pin"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="portable-stack-") as tmp:
        folder = Path(tmp).resolve()
        workspace = folder / "repos"
        fetch(workspace, revisions(), args.furatena)
        provider = workspace / "furatena"
        env = os.environ.copy()
        env.pop("UV_PROJECT_ENVIRONMENT", None)
        subprocess.run(
            [
                "uv",
                "sync",
                "--project",
                provider,
                "--python",
                sys.executable,
                "--locked",
                "--no-dev",
            ],
            env=env,
            check=True,
        )
        libs = subprocess.check_output(
            [
                provider / ".venv/bin/python",
                "-c",
                'import sysconfig; print(sysconfig.get_path("purelib"))',
            ],
            text=True,
        ).strip()
        os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), str(provider / "src"), libs])
        os.environ["SOURCE_DATE_EPOCH"] = "1700000000"
        # Only the temporary peer checkouts can predate inline mounts and
        # the current theme bounds. Migrate those sites with the actual
        # provider. The later Chirp mirror reads from its temporary index.
        for name in sorted(STATIC - {"patitas", "furatena"}):
            repo = workspace / name
            subprocess.run(
                [provider / ".venv/bin/fura", "--app-root", repo / "site", "migrate", "--config"],
                check=True,
                env=env,
            )
            subprocess.run(["git", "-C", repo, "add", "-A", "site"], check=True)
        check(workspace, folder)


if __name__ == "__main__":
    try:
        main()
    except (GateError, OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))

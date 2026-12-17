"""Exercise the gate offline, including failures a successful CLI can hide."""

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gate", ROOT / "scripts/check_stack_exports.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def test_ci_checks_the_complete_pinned_stack_without_publishing():
    workflow = yaml.safe_load((ROOT / ".github/workflows/portable-markdown.yml").read_text())
    assert set(workflow.get("on") or workflow[True]) >= {
        "pull_request",
        "push",
        "merge_group",
        "workflow_dispatch",
    }
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["stack"]
    assert "if" not in job and "continue-on-error" not in job
    steps = job["steps"]
    assert steps[0]["with"]["persist-credentials"] is False
    assert steps[-1]["run"].endswith("python scripts/check_stack_exports.py")
    assert all("upload-artifact" not in step.get("uses", "") for step in steps)
    pins = gate.revisions()
    assert len(pins) == 8 and "patitas" not in pins
    assert "chirp-ui" not in pins
    assert workflow["jobs"]["furatena"]["steps"][1]["with"]["ref"] == pins["furatena"]


@pytest.mark.parametrize("problem", ["missing", "unexpected", "branch", "abbreviated"])
def test_checkout_list_fails_closed(tmp_path, problem):
    data = gate.revisions()
    if problem == "missing":
        del data["kida"]
    elif problem == "unexpected":
        data["../other"] = "a" * 40
    else:
        data["plume"] = "main" if problem == "branch" else "7234abc"
    path = tmp_path / "pins.json"
    path.write_text(json.dumps(data))
    with pytest.raises(gate.GateError):
        gate.revisions(path)


def test_provider_candidate_uses_exact_commit_and_rejects_mixed_checkouts(tmp_path):
    candidate = tmp_path / "candidate"
    subprocess.run(["git", "init", "-q", candidate], check=True)
    (candidate / "README.md").write_text("committed")
    subprocess.run(["git", "add", "."], cwd=candidate, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=CI",
            "-c",
            "user.email=test@example.org",
            "commit",
            "-qm",
            "fixture",
        ],
        cwd=candidate,
        check=True,
    )
    (candidate / "README.md").write_text("not committed")
    workspace = tmp_path / "workspace"
    gate.fetch(workspace, {"furatena": "f" * 40}, candidate)
    repo = workspace / "furatena"
    assert (repo / "README.md").read_text() == "committed"
    with pytest.raises(gate.GateError, match="revision"):
        gate.verify_checkout(repo, "f" * 40)
    (repo / "README.md").write_text("local change")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=candidate, text=True).strip()
    with pytest.raises(gate.GateError, match="local changes"):
        gate.verify_checkout(repo, head)


@pytest.mark.parametrize("damage", ["missing", "code", "language", "order"])
def test_exit_zero_cannot_hide_lost_pages_or_code(tmp_path, damage):
    source, output = tmp_path / "source", tmp_path / "result"
    source.mkdir()
    output.mkdir()
    first = "```py\nprint('hello')\n```\n"
    second = "```sh\ntrue\n```\n"
    for folder in (source, output):
        (folder / "index.md").write_text(first + second)
        (folder / "other.md").write_text("Page")
    names = {"index.md", "other.md"}
    gate.verify_pages(source, output, names)
    if damage == "missing":
        (output / "other.md").unlink()
    else:
        edits = {
            "code": first.replace("hello", "world") + second,
            "language": first.replace("py", "js") + second,
            "order": second + first,
        }
        (output / "index.md").write_text(edits[damage])
    with pytest.raises(gate.GateError):
        gate.verify_pages(source, output, names)


@pytest.mark.parametrize(
    "damage", ["query", "fragment", "external", "hosted", "bytes", "index", "checksums"]
)
def test_broken_offline_handoff_is_detected(tmp_path, damage):
    hosted, offline = tmp_path / "hosted", tmp_path / "offline"
    copies = offline / "_furatena"
    copies.mkdir(parents=True)
    hosted.mkdir()
    content = "[Graph](/manual/catalog.json?q=1#api) [Web](https://example.org)"
    (hosted / "guide.md").write_text(content)
    local = content.replace("/manual/", "_furatena/")
    (offline / "guide.md").write_text(local)
    (copies / "catalog.json").write_bytes(b"{}")
    (copies / "index.md").write_text("[Graph](catalog.json)")
    sums = copies / "SHA256SUMS"
    sums.write_text(hashlib.sha256(b"{}").hexdigest() + "  catalog.json\n")
    gate.verify_offline(hosted, offline)
    if damage == "bytes":
        (copies / "catalog.json").write_bytes(b"[]")
    elif damage == "index":
        (copies / "index.md").write_text("[Wrong](elsewhere.json)")
    elif damage == "checksums":
        sums.unlink()
    else:
        edits = {
            "query": local.replace("q=1", "q=2"),
            "fragment": local.replace("#api", "#top"),
            "external": local.replace(".org", ".net"),
            "hosted": content,
        }
        (offline / "guide.md").write_text(edits[damage])
    with pytest.raises(gate.GateError):
        gate.verify_offline(hosted, offline)


def test_repeated_output_must_match_by_path_and_content(tmp_path):
    (tmp_path / "index.md").write_text("one")
    baseline = gate.tree(tmp_path)
    (tmp_path / "index.md").write_text("two")
    with pytest.raises(gate.GateError, match=r"index\.md"):
        gate.same("repeated export", baseline, gate.tree(tmp_path))


@pytest.mark.parametrize("issue", ["provenance", "missing", "stale"])
def test_generated_outputs_cannot_silently_lose_integrity_checks(tmp_path, monkeypatch, issue):
    def fake_export(*args, **kwargs):
        public = args[-1]
        public.mkdir()
        (public / "catalog.json").write_bytes(b"{}")
        artifact = {"path": "catalog.json"}
        if issue != "missing":
            artifact["fingerprint"] = "sha256:" + hashlib.sha256(b"[]").hexdigest()
        manifest = {
            "fingerprints": {} if issue == "provenance" else {"build": {"schema": "v1"}},
            "artifacts": [artifact],
        }
        (public / "export.manifest.json").write_text(json.dumps(manifest))

    monkeypatch.setattr(gate, "run", fake_export)
    with pytest.raises(gate.GateError, match=issue):
        gate.static_build(tmp_path, "chirp", tmp_path / "first")

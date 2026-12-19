"""Patitas plugin: exercise the actual worker and Stop protocol without a model."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/patitas-verify"
SCRIPT = PLUGIN / "hooks/verify.py"
FIXTURE = ROOT / "tests/fixtures/commonmark_spec_0_31_2.json"


def configure(root, **data):
    (root / ".patitas-verify.json").write_text(json.dumps(data), encoding="utf-8")


def run(cwd, *, retry=False, hook=True):
    env = {**os.environ, "PATH": str(Path(sys.executable).parent) + os.pathsep + os.defpath}
    if hook:
        manifest = json.loads((PLUGIN / "hooks/hooks.json").read_text())
        command = manifest["hooks"]["Stop"][0]["hooks"][0]["command"]
        return subprocess.run(
            command,
            shell=True,
            input=json.dumps(
                {"hook_event_name": "Stop", "cwd": str(cwd), "stop_hook_active": retry}
            ),
            cwd=cwd,
            env={**env, "CLAUDE_PLUGIN_ROOT": str(PLUGIN)},
            capture_output=True,
            text=True,
            check=False,
            timeout=25,
        )
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--root", str(cwd)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=25,
    )


def test_both_marketplaces_point_to_the_plugin():
    codex = json.loads((PLUGIN / "plugin.json").read_text())
    claude = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text())
    codex_market = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
    claude_market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    assert codex["name"] == claude["name"] == "patitas-verify"
    assert codex["version"] == claude["version"]
    assert (PLUGIN / codex["extensions"]["com.openai"]["hooks"]).is_file()
    assert (ROOT / codex_market["plugins"][0]["source"]["path"]).resolve() == PLUGIN
    assert (ROOT / claude_market["plugins"][0]["source"]).resolve() == PLUGIN
    assert (PLUGIN / "skills/verify-patitas/SKILL.md").is_file()


def test_no_opt_in_is_silent_and_manual_run_fails(tmp_path):
    result = run(tmp_path)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
    assert run(tmp_path, hook=False).returncode == 1


def test_content_check_and_bounded_retry(tmp_path):
    repo = tmp_path / "git project"
    repo.mkdir()
    (repo / ".git").mkdir()
    child = repo / "docs"
    child.mkdir()
    guide = child / "quick start.md"
    source = "# Guides\n\n## Start here\n\nLiteral [unmatched brackets and a hard break.  \nNext.\n"
    guide.write_text(source)
    configure(repo, files=["docs/quick start.md"])
    assert run(child).returncode == 0
    assert "checks passed: 1 Markdown" in run(repo, hook=False).stdout
    # Both findings are legal Markdown; they violate the two selected rules.
    changed = source.replace("## Start", "### Start") + "\n[](https://private.invalid/opaque)\n"
    guide.write_text(changed)
    result = run(child)
    assert result.returncode == 2
    assert "docs/quick start.md:" in result.stderr
    assert "[heading-increment]" in result.stderr and "[no-empty-link]" in result.stderr
    assert "private.invalid" not in result.stderr
    retry = run(child, retry=True)
    assert retry.returncode == 0
    assert "still did not pass" in json.loads(retry.stdout)["systemMessage"]
    assert run(repo, hook=False).returncode == 1
    assert guide.read_text() == changed


def test_installed_parser_runs_exact_commonmark_fixture(tmp_path):
    fixture = tmp_path / "commonmark.json"
    shutil.copyfile(FIXTURE, fixture)
    configure(tmp_path, commonmark=fixture.name)
    result = run(tmp_path, hook=False)
    assert result.returncode == 0, result.stderr
    assert "652 CommonMark examples" in result.stdout
    bad = json.loads(fixture.read_text())
    bad[0]["html"] = "<p>different expected output</p>\n"
    fixture.write_text(json.dumps(bad), encoding="utf-8")
    result = run(tmp_path)
    assert result.returncode == 2
    assert "1 of 652 differ. First case IDs: [1]" in result.stderr


@pytest.mark.parametrize("path", ("../outside.md", "/absolute.md", "linked.md"))
def test_path_validation(tmp_path, path):
    config_root = tmp_path / "workspace"
    config_root.mkdir()
    external = tmp_path / "outside.md"
    external.write_text("# Outside\n")
    (config_root / "linked.md").symlink_to(external)
    configure(config_root, files=[path])
    result = run(config_root)
    assert result.returncode == 2
    assert "project" in result.stderr

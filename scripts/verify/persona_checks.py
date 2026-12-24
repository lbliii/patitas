#!/usr/bin/env python3
"""Deterministic persona checks for the verify-patitas skill.

Usage (from the patitas repo root, after uv sync --group dev):

    PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py author
    PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py integrator
    PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py security
    PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py downstream \
        --furatena /Users/lbeezr/Developer/furatena --chirp /Users/lbeezr/Developer/chirp

Each run writes evidence to .verify-artifacts/<persona>/<run-id>/ (report.json,
report.md, driver output, pytest logs) and exits non-zero if any check fails.
Patitas is a library, so no server is started and no port is used. Temporary
fixture directories and downstream worktrees are removed in finally blocks;
evidence stays.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PYTHON = REPO / ".venv" / "bin" / "python"
UV = shutil.which("uv") or "/opt/homebrew/bin/uv"


class Report:
    def __init__(self, persona: str, out: Path) -> None:
        self.persona = persona
        self.out = out
        self.checks: list[dict] = []
        self.notes: list[str] = []
        out.mkdir(parents=True, exist_ok=True)

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        self.checks.append({"name": name, "ok": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
        return bool(ok)

    def save(self, name: str, text: str) -> None:
        (self.out / name).write_text(text)

    def finish(self, sha: str) -> int:
        failed = [c for c in self.checks if not c["ok"]]
        data = {
            "persona": self.persona,
            "commit": sha,
            "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "passed": len(self.checks) - len(failed),
            "failed": len(failed),
            "checks": self.checks,
            "notes": self.notes,
        }
        (self.out / "report.json").write_text(json.dumps(data, indent=2) + "\n")
        lines = [
            f"# verify-patitas: {self.persona}",
            "",
            f"- commit: {sha}",
            f"- result: {'PASS' if not failed else 'FAIL'} "
            f"({data['passed']} passed, {data['failed']} failed)",
            "",
            "| Check | Result | Detail |",
            "|---|---|---|",
        ]
        for c in self.checks:
            detail = c["detail"].replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {c['name']} | {'PASS' if c['ok'] else 'FAIL'} | {detail} |")
        if self.notes:
            lines += ["", "## Notes", ""] + [f"- {n}" for n in self.notes]
        (self.out / "report.md").write_text("\n".join(lines) + "\n")
        print(f"evidence: {self.out}")
        return 1 if failed else 0


def git_sha() -> str:
    return subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True
    ).stdout.strip()


def env_base() -> dict[str, str]:
    return dict(os.environ, PYTHON_GIL="0", NO_COLOR="1", PYTHONPATH=str(REPO / "src"))


def run(cmd: list[str], cwd: Path, timeout: int = 900) -> tuple[int, str, str]:
    p = subprocess.run(
        cmd, cwd=cwd, env=env_base(), capture_output=True, text=True, timeout=timeout
    )
    return p.returncode, p.stdout, p.stderr


def snippet(text: str, n: int = 220) -> str:
    return " ".join(text.split())[:n]


def pytest_summary(stdout: str, rc: int) -> str:
    for line in reversed(stdout.splitlines()):
        if re.search(r"\d+ (passed|failed|error)", line):
            return line.strip("= ")
    dots = "".join(
        line.split()[0] for line in stdout.splitlines() if re.match(r"^[.FEsxX]+\s+\[", line)
    )
    if dots:
        return (
            f"{dots.count('.')} passed, {dots.count('F') + dots.count('E')} failed, "
            f"{dots.count('s')} skipped (counted from progress output)"
        )
    return f"exit {rc}"


def pytest_run(paths: list[str], log: Path, extra: list[str] | None = None) -> tuple[int, str]:
    rc, out, err = run(
        [str(PYTHON), "-m", "pytest", "-q", "-p", "no:cacheprovider", *(extra or []), *paths],
        cwd=REPO,
    )
    log.write_text(out + err)
    return rc, pytest_summary(out, rc)


def driver(rep: Report, code: str, name: str) -> dict:
    """Run a Python driver against this checkout's src/ and return its JSON result."""
    p = subprocess.run(
        [str(PYTHON), "-c", code],
        cwd=rep.out,
        env=env_base(),
        capture_output=True,
        text=True,
        timeout=600,
    )
    rep.save(name + ".txt", p.stdout + "\n--- stderr ---\n" + p.stderr)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {"_error": snippet(p.stderr or p.stdout, 400)}


# ------------------------------------------------------------ document author
AUTHOR_DRIVER = r"""
import json, sys, tempfile
from pathlib import Path
import patitas
from patitas import parse, render, Markdown, lint

r = {
    "patitas_file": patitas.__file__,
    "version": patitas.__version__,
    "gil_enabled": sys._is_gil_enabled(),
}
def cap(fn):
    try:
        return fn()
    except Exception as e:
        return f"EXC {type(e).__name__}: {e}"

doc = "# Title\n\nHello **world** and *em* with inline code.\n\n- a\n- b\n\n> quote\n\n[link](https://example.com)\n"
r["basic"] = cap(lambda: render(parse(doc)))
r["md_call"] = cap(lambda: Markdown()(doc))
r["table_plugin"] = cap(lambda: Markdown(plugins=["table"])("| a | b |\n|---|---|\n| 1 | 2 |\n"))
r["table_default"] = cap(lambda: render(parse("| a | b |\n|---|---|\n| 1 | 2 |\n")))
r["strike"] = cap(lambda: Markdown(plugins=["strikethrough"])("~~gone~~\n"))
r["task"] = cap(lambda: Markdown(plugins=["task_lists"])("- [x] done\n- [ ] todo\n"))
r["directive"] = cap(lambda: Markdown()(":::" + chr(123) + "note" + chr(125) + "\nHeads up\n:::\n"))
r["commonmark_profile"] = cap(lambda: Markdown(profile="commonmark")("# h\n"))
r["highlight_on"] = cap(
    lambda: Markdown(highlight=True)("~~~python\ndef f():\n    return 1\n~~~\n")
)
r["highlight_off"] = cap(
    lambda: Markdown(highlight=False)("~~~python\ndef f():\n    return 1\n~~~\n")
)
try:
    import rosettes
    r["rosettes"] = rosettes.__file__
except Exception as e:
    r["rosettes"] = f"missing: {e}"
r["frontmatter"] = cap(lambda: list(patitas.parse_frontmatter("---\ntitle: T\n---\n# Body\n")))
r["lint"] = cap(lambda: [str(d) for d in lint(parse("# A\n\n### C\n"))])

tmp = Path(tempfile.mkdtemp(prefix="verify-patitas-author-"))
try:
    src = tmp / "doc.md"
    src.write_text(doc)
    r["file_roundtrip"] = cap(lambda: render(parse(src.read_text())) == r["basic"])
finally:
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
r["tmp_removed"] = not tmp.exists()
print(json.dumps(r, default=str))
"""


def persona_author(rep: Report) -> None:
    r = driver(rep, AUTHOR_DRIVER, "author-api")
    rep.check(
        "patitas imports from this checkout with the GIL off",
        str(REPO / "src") in str(r.get("patitas_file")) and r.get("gil_enabled") is False,
        f"{r.get('patitas_file')} {r.get('version')} gil_enabled={r.get('gil_enabled')} "
        f"{r.get('_error', '')}",
    )
    b = str(r.get("basic", ""))
    rep.check(
        "headings, emphasis, lists, quotes, and links render to HTML",
        '<h1 id="title">Title</h1>' in b
        and "<strong>world</strong>" in b
        and "<em>em</em>" in b
        and "<li>a</li>" in b
        and "<blockquote>" in b
        and '<a href="https://example.com">link</a>' in b,
        snippet(b),
    )
    rep.check("Markdown() callable matches parse + render", r.get("md_call") == r.get("basic"), "")
    rep.check(
        "table plugin renders a GFM table",
        "<table>" in str(r.get("table_plugin")),
        snippet(str(r.get("table_plugin"))),
    )
    rep.notes.append(
        f"Default (no table plugin) table output: {snippet(str(r.get('table_default')), 120)!r}"
    )
    rep.check(
        "strikethrough plugin renders <del>",
        "<del>gone</del>" in str(r.get("strike")),
        snippet(str(r.get("strike"))),
    )
    rep.check(
        "task list plugin renders checkboxes",
        'type="checkbox"' in str(r.get("task")),
        snippet(str(r.get("task"))),
    )
    rep.check(
        "admonition directive renders",
        "admonition" in str(r.get("directive")),
        snippet(str(r.get("directive"))),
    )
    rep.check(
        "commonmark profile renders a heading",
        "<h1>h</h1>" in str(r.get("commonmark_profile")),
        snippet(str(r.get("commonmark_profile"))),
    )
    rep.check(
        "syntax extra (rosettes) is installed",
        not str(r.get("rosettes", "")).startswith("missing"),
        str(r.get("rosettes")),
    )
    rep.check(
        "highlight=True highlights a python fence with rosettes",
        "rosettes" in str(r.get("highlight_on")) and "syntax-" in str(r.get("highlight_on")),
        snippet(str(r.get("highlight_on"))),
    )
    rep.check(
        "highlight=False keeps a plain language-tagged code block",
        'class="language-python"' in str(r.get("highlight_off"))
        and "syntax-" not in str(r.get("highlight_off")),
        snippet(str(r.get("highlight_off"))),
    )
    rep.check(
        "frontmatter parses",
        "title" in str(r.get("frontmatter")),
        snippet(str(r.get("frontmatter"))),
    )
    rep.check(
        "lint reports a skipped heading level",
        str(r.get("lint")) != "[]",
        snippet(str(r.get("lint"))),
    )
    rep.check(
        "reading Markdown from a file renders the same HTML", r.get("file_roundtrip") is True, ""
    )
    rep.check("author fixture directory cleaned up", r.get("tmp_removed") is True, "")
    rc, summary = pytest_run(
        [
            "tests/test_commonmark_spec.py",
            "tests/test_gfm_spec.py",
            "tests/test_renderer.py",
            "tests/test_directives.py",
            "tests/test_highlighter_initialization.py",
            "tests/test_linting.py",
            "tests/test_frontmatter.py",
        ],
        rep.out / "author-pytest.txt",
    )
    rep.check(
        "author-facing suites pass "
        "(CommonMark, GFM, renderer, directives, highlighting, lint, frontmatter)",
        rc == 0,
        summary,
    )


# ------------------------------------------------------- framework integrator
INTEGRATOR_DRIVER = r"""
import json, sys, threading
import patitas
from patitas import parse, render, Markdown, DictParseCache, parse_incremental, to_json, from_json

r = {"gil_enabled": sys._is_gil_enabled()}
src = "# Doc\n\nParagraph with **bold** and [a](https://e.x).\n\n- one\n- two\n"
r["api"] = render(parse(src))
cache = DictParseCache()
parse(src, cache=cache)
r["cache_after_first"] = len(cache._data)
parse(src, cache=cache)
r["cache_after_second"] = len(cache._data)
r["cache_same_document"] = parse(src, cache=cache) == parse(src)
r["json_roundtrip"] = from_json(to_json(parse(src))) == parse(src)
try:
    inc = parse_incremental(src, None, None) if False else None
    r["incremental_available"] = callable(parse_incremental)
except Exception as e:
    r["incremental_available"] = repr(e)

shared = Markdown(plugins=["table"])
expected = shared(src + "\n| a |\n|---|\n| 1 |\n")
errors, mismatches = [], 0
lock = threading.Lock()
def work(i):
    global mismatches
    try:
        for j in range(150):
            out = shared(src + "\n| a |\n|---|\n| 1 |\n")
            if out != expected:
                with lock:
                    mismatches += 1
            other = render(parse(f"# T{i}\n\n{'x' * (j % 50)}\n"))
            if f'id="t{i}"' not in other:
                with lock:
                    mismatches += 1
    except Exception as e:
        errors.append(repr(e))
threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
r["thread_errors"] = errors
r["thread_mismatches"] = mismatches
print(json.dumps(r, default=str))
"""


def persona_integrator(rep: Report) -> None:
    r = driver(rep, INTEGRATOR_DRIVER, "integrator-api")
    rep.check(
        "running free-threaded (GIL disabled)",
        r.get("gil_enabled") is False,
        f"gil_enabled={r.get('gil_enabled')} {r.get('_error', '')}",
    )
    rep.check(
        "public parse/render API works",
        '<h1 id="doc">Doc</h1>' in str(r.get("api")),
        snippet(str(r.get("api"))),
    )
    rep.check("AST JSON serialization round-trips", r.get("json_roundtrip") is True, "")
    rep.check(
        "parse_incremental is exposed",
        r.get("incremental_available") is True,
        str(r.get("incremental_available")),
    )
    rep.check(
        "DictParseCache stores a parsed document once and returns the same AST",
        r.get("cache_after_first") == 1
        and r.get("cache_after_second") == 1
        and r.get("cache_same_document") is True,
        f"after_first={r.get('cache_after_first')} after_second={r.get('cache_after_second')} "
        f"same={r.get('cache_same_document')}",
    )
    rep.check(
        "8 threads x 150 parses on shared Markdown instances are consistent",
        r.get("thread_errors") == [] and r.get("thread_mismatches") == 0,
        f"errors={r.get('thread_errors')} mismatches={r.get('thread_mismatches')}",
    )
    rc, summary = pytest_run(
        [
            "tests/test_api.py",
            "tests/test_public_api.py",
            "tests/test_plugin_integration.py",
            "tests/test_plugin_thread_safety.py",
            "tests/test_parse_cache.py",
            "tests/test_incremental.py",
            "tests/test_config.py",
            "tests/test_profile_contract.py",
        ],
        rep.out / "integrator-pytest.txt",
    )
    rep.check(
        "integrator suites pass "
        "(API, public API, plugins, plugin thread safety, cache, incremental, config, profiles)",
        rc == 0,
        summary,
    )


# ---------------------------------------------------------- security reviewer
SECURITY_DRIVER = r"""
import json, time
from patitas import parse, render, sanitize
from patitas.sanitize import web_safe

r = {}
hostile = ("<script>alert(1)</script>\n\n<div onclick=x>raw</div>\n\n"
           "[x](javascript:alert(1))\n\n![i](javascript:alert(2))\n\n[d](data:text/html;base64,PHNjcmlwdD4=)\n\n"
           "[ok](https://example.com)\n")
r["default"] = render(parse(hostile))
r["sanitized"] = render(sanitize(parse(hostile), policy=web_safe))
timings = {}
base = "hello world paragraph. " * 1000
t = time.perf_counter(); render(parse(base)); timings["plain_23kb"] = time.perf_counter() - t
for label, s in {
    "brackets_16000": "[" * 16000,
    "stars_16000": "*" * 16000,
    "link_open_2000": "[a](" * 2000,
    "link_open_3000": "[a](" * 3000,
    "blockquote_markers_500": "> " * 500,
}.items():
    t = time.perf_counter()
    try:
        render(parse(s))
        timings[label] = time.perf_counter() - t
    except Exception as e:
        timings[label] = time.perf_counter() - t
        r["status_" + label] = f"{type(e).__name__}: {str(e).splitlines()[0][:120]}"
    else:
        r["status_" + label] = "ok"
r["timings"] = timings
print(json.dumps(r))
"""

ADVERSARIAL_BUDGET_S = 10.0


def persona_security(rep: Report) -> None:
    r = driver(rep, SECURITY_DRIVER, "security-api")
    d = str(r.get("default", ""))
    s = str(r.get("sanitized", ""))
    rep.notes.append(
        "Default render passes raw HTML and javascript:/data: URLs through, "
        "as docs/security.md documents."
    )
    rep.check(
        "default render passes raw HTML through (documented CommonMark behavior)",
        ("<script>alert(1)</" + "script>") in d and "<div onclick=x>" in d,
        snippet(d),
    )
    rep.check(
        "sanitize(web_safe) removes raw HTML",
        "<script" not in s and "onclick" not in s and bool(s),
        snippet(s),
    )
    rep.check(
        "sanitize(web_safe) removes javascript: and data: URLs",
        "javascript:" not in s and "data:text/html" not in s,
        snippet(s),
    )
    rep.check(
        "sanitize(web_safe) keeps safe https links", 'href="https://example.com"' in s, snippet(s)
    )
    t = r.get("timings", {})
    for label in [
        "brackets_16000",
        "stars_16000",
        "link_open_2000",
        "link_open_3000",
        "blockquote_markers_500",
    ]:
        v = t.get(label)
        status = r.get("status_" + label, "")
        rep.check(
            f"pathological input {label} finishes within {ADVERSARIAL_BUDGET_S:.0f}s "
            "(or raises a documented error)",
            isinstance(v, float)
            and v < ADVERSARIAL_BUDGET_S
            and (status == "ok" or status.startswith("ParseError")),
            f"{v:.3f}s {status}" if isinstance(v, float) else f"{v} {status} {r.get('_error', '')}",
        )
    rep.notes.append("Timings (s): " + json.dumps({k: round(v, 3) for k, v in t.items()}))
    rc, summary = pytest_run(
        [
            "tests/test_sanitize.py",
            "tests/test_security_perf.py",
            "tests/test_adversarial_input.py",
            "tests/test_renderer_llm.py",
        ],
        rep.out / "security-pytest.txt",
    )
    rep.check(
        "security suites pass (sanitize, security perf, adversarial input, LLM renderer)",
        rc == 0,
        summary,
    )


# --------------------------------------------------------------- downstream
def furatena_ci_fast_tests(furatena: Path) -> list[str]:
    text = (furatena / "Makefile").read_text()
    m = re.search(r"^ci-fast:.*?(?=^[^\s\t#]|\Z)", text, re.S | re.M)
    block = m.group(0) if m else ""
    paths = [
        tok if (tok.endswith(".py") or tok == "tests/stewards") else tok + ".py"
        for tok in re.findall(r"tests/[A-Za-z0-9_/]+", block)
    ]
    return sorted(set(paths))


def default_ref(repo: Path) -> str:
    """Prefer upstream/main (chirp's origin is a fork), else origin/main."""
    for ref in ("upstream/main", "origin/main"):
        p = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--verify", "--short", ref],
            capture_output=True,
            text=True,
        )
        if p.returncode == 0:
            return ref
    raise SystemExit(f"no upstream/main or origin/main in {repo}")


def downstream_run(rep: Report, name: str, repo: Path, test_cmd: list[str] | None) -> None:
    tmp = Path(tempfile.mkdtemp(prefix=f"verify-patitas-{name}-"))
    wt = tmp / name
    added = False
    try:
        ref = default_ref(repo)
        sha = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--short", ref], capture_output=True, text=True
        ).stdout.strip()
        p = subprocess.run(
            ["git", "-C", str(repo), "worktree", "add", "--detach", str(wt), ref],
            capture_output=True,
            text=True,
        )
        added = p.returncode == 0
        if not rep.check(
            f"{name}: temporary worktree of {ref} created", added, p.stderr.strip()[-200:]
        ):
            return
        p = subprocess.run(
            [UV, "sync", "--group", "dev"],
            cwd=wt,
            env=env_base(),
            capture_output=True,
            text=True,
            timeout=900,
        )
        if p.returncode != 0:
            rep.check(f"{name}: uv sync --group dev", False, snippet(p.stderr, 300))
            return
        p = subprocess.run(
            [UV, "pip", "install", "--python", ".venv/bin/python", "--no-deps", "-e", str(REPO)],
            cwd=wt,
            env=env_base(),
            capture_output=True,
            text=True,
            timeout=600,
        )
        if p.returncode != 0:
            rep.check(f"{name}: install this patitas checkout", False, snippet(p.stderr, 300))
            return
        _, out, err = run(
            [
                ".venv/bin/python",
                "-c",
                "import patitas, sys; "
                "print(patitas.__file__, patitas.__version__, sys._is_gil_enabled())",
            ],
            wt,
        )
        rep.check(
            f"{name}: environment imports patitas from this checkout",
            str(REPO) in out,
            out.strip() or snippet(err),
        )
        if test_cmd is None:
            tests = furatena_ci_fast_tests(wt)
            test_cmd = [
                "uv",
                "run",
                "--no-sync",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                "-m",
                "not browser",
                *tests,
            ]
            label = f"{name} ci-fast pytest ({len(tests)} paths)"
        else:
            label = f"{name} test suite"
        env = env_base()
        env.pop("PYTHONPATH", None)
        t0 = time.time()
        p = subprocess.run(test_cmd, cwd=wt, env=env, capture_output=True, text=True, timeout=2400)
        rep.save(f"{name}-tests.txt", p.stdout + p.stderr)
        rep.check(
            f"{label} passes against this patitas",
            p.returncode == 0,
            f"{name} {ref} {sha}: {pytest_summary(p.stdout, p.returncode)}, "
            f"{time.time() - t0:.0f}s",
        )
    finally:
        if added:
            subprocess.run(
                ["git", "-C", str(repo), "worktree", "remove", "--force", str(wt)],
                capture_output=True,
            )
        shutil.rmtree(tmp, ignore_errors=True)
        rep.check(f"{name}: temporary worktree cleaned up", not tmp.exists(), str(tmp))


def persona_downstream(rep: Report, chirp: Path | None, furatena: Path | None) -> None:
    rc, summary = pytest_run(
        [
            "tests/test_public_api.py",
            "tests/test_export_contract.py",
            "tests/test_furatena_export.py",
            "tests/test_stack_export.py",
        ],
        rep.out / "patitas-contract-tests.txt",
    )
    rep.check("patitas public API and export contract suites pass", rc == 0, summary)
    if furatena is None:
        rep.notes.append("Furatena downstream run skipped (no --furatena path given).")
    else:
        downstream_run(rep, "furatena", furatena, None)
    if chirp is None:
        rep.notes.append("Chirp downstream run skipped (no --chirp path given).")
    else:
        downstream_run(
            rep,
            "chirp",
            chirp,
            [
                "uv",
                "run",
                "--no-sync",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                "--tb=short",
                "-m",
                "not slow",
            ],
        )


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("persona", choices=["author", "integrator", "security", "downstream"])
    ap.add_argument(
        "--chirp", type=Path, default=None, help="path to a Chirp checkout (downstream only)"
    )
    ap.add_argument(
        "--furatena", type=Path, default=None, help="path to a Furatena checkout (downstream only)"
    )
    ap.add_argument("--run-id", default=dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    out = a.out or REPO / ".verify-artifacts" / a.persona / a.run_id
    rep = Report(a.persona, out)
    if a.persona == "author":
        persona_author(rep)
    elif a.persona == "integrator":
        persona_integrator(rep)
    elif a.persona == "security":
        persona_security(rep)
    else:
        persona_downstream(rep, a.chirp, a.furatena)
    return rep.finish(git_sha())


if __name__ == "__main__":
    sys.exit(main())

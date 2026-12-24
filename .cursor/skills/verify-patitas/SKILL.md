---
name: verify-patitas
description: End-to-end verification of Patitas (pure-Python Markdown parser) across four personas - document author, framework integrator, security reviewer, and downstream consumer (Furatena and Chirp). Use before merging changes to parsing, rendering, plugins, directives, highlighting, sanitization, caching, concurrency, export, or the public API.
---

# Verify Patitas

Project-local verification skill for Patitas, organized by persona. Each persona has two layers:

1. **Deterministic pass/fail checks:** real Python API calls against this checkout's src/patitas, the repo's own pytest suites, and downstream test suites run against this checkout. All driven by one helper script.
2. **Advisory critique rubric:** what that persona would find confusing, slow, unsafe, or broken. Reported as commentary, never a silent merge blocker.

The personas come from the code: Markdown authors using Markdown(), plugins, directives, and highlighting (renderers/, plugins/, directives/, highlighting.py); integrators embedding parse(), render(), caches, and incremental parsing (cache.py, incremental.py, config.py); security reviewers of sanitize.py and pathological inputs (docs/security.md); and downstream packages that depend on patitas (Furatena pins patitas[syntax]>=0.7.3; Chirp uses patitas[syntax]>=0.7.0).

This skill is for verifying changes to Patitas itself. The separate plugins/patitas-verify plugin checks Markdown content in other projects and is unrelated.

## Persona skills (nested)

- **Document author (Markdown in, HTML out, plugins, directives, syntax highlighting, lint):** [author/SKILL.md](author/SKILL.md) - proven end to end.
- **Framework integrator (API, cache, incremental parsing, serialization, thread safety with the GIL off):** [integrator/SKILL.md](integrator/SKILL.md) - proven end to end.
- **Security reviewer (raw HTML, URL sanitization, pathological inputs):** [security/SKILL.md](security/SKILL.md) - proven end to end.
- **Downstream consumer (public API and export contracts, Furatena ci-fast and Chirp suites against this patitas):** [downstream/SKILL.md](downstream/SKILL.md) - proven end to end.

Feature map index: [features/README.md](features/README.md).

## Merge bar

- **BLOCKER (holds merge):** any deterministic check fails; CommonMark rendering changes unexpectedly; highlight=True stops highlighting when rosettes is installed; sanitize(web_safe) stops removing raw HTML or javascript:/data: URLs, or drops safe links; a pathological input exceeds its time budget or crashes with an undocumented error; threaded parsing produces inconsistent output; public API or downstream (Furatena, Chirp) failures caused by the change.
- **FOLLOW-UP (do not hold merge):** advisory critique findings, and failures already present on origin/main. Compare downstream failures with the same downstream suite run against origin/main's patitas before blaming the branch.

## Launch

- **Environment:** Python 3.14t. In a fresh worktree run uv sync --group dev --python 3.14t (plain uv sync can pick a non-free-threaded interpreter when PYTHON_GIL=0 is set). For highlighting checks install the syntax extra: uv pip install 'rosettes>=0.2.1'. The helper sets PYTHON_GIL=0 for every subprocess.
- **No server:** Patitas is a library, so verification starts no server and uses no port. Never touch port 8140 or processes you did not start.
- **Fixtures:** Markdown fixtures are strings or files in temporary directories created by the helper; tracked files are never edited.

## Doctor

~~~sh
PYTHON_GIL=0 uv run --no-sync python -c "import sys, patitas; print(patitas.__file__, patitas.__version__, sys._is_gil_enabled())"   # this checkout's src/patitas, 0.7.x, False
PYTHON_GIL=0 uv run --no-sync python -c "import rosettes; print(rosettes.__file__)"   # needed for highlighting checks
git rev-parse --short HEAD
~~~

## Drive

~~~sh
make verify-personas                         # author, integrator, security, downstream (patitas contract suites only)
make verify-personas FURATENA=/Users/lbeezr/Developer/furatena CHIRP=/Users/lbeezr/Developer/chirp   # plus downstream suites
# or one persona:
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py author
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py integrator
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py security
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py downstream --furatena <furatena checkout> --chirp <chirp checkout>
~~~

Exit code 0 means every deterministic check passed. Then apply the persona's critique rubric to the evidence.

## Evidence

- .verify-artifacts/<persona>/<run-id>/ (gitignored): report.md, report.json, driver output (*-api.txt), and pytest logs.
- Proof standards: drive the public Python API, capture inputs and resulting HTML or errors, check side effects (sanitized output, timings, cache size), and keep evidence after cleanup.

## Cleanup

- The helper removes its temporary fixture directories and downstream worktrees in finally blocks (git worktree remove --force on the temporary path only). The author persona asserts its fixture directory is gone. Evidence stays.
- Never kill by process name. Never modify the Furatena or Chirp checkouts.

## Helpers

- scripts/verify/persona_checks.py - executable; --help lists personas and options. --run-id names the evidence directory; --out overrides it.

## Gotchas

- Admonition directives use the braced form :::{note} ... :::, not :::note.
- GFM tables need plugins=["table"]; the default parser renders them as paragraph text.
- Profiles are "commonmark" and "patitas"; "gfm" is rejected.
- tests/test_furatena_export.py skips when furatena is not installed in the Patitas environment; the downstream persona covers Furatena instead.
- Chirp's origin is the fork lbeezr/chirp; the helper prefers upstream/main and falls back to origin/main.
- The benchmarks job's threshold check (test_benchmark_parse_500kb near 1000 ms) failed and passed on rerun several times; see docs/maintenance/BASELINE.md.

## Maintenance loop

Run /maintain-verification-skill periodically to keep the feature map aligned with new plugins, directives, sanitizer policies, export formats, and downstream consumers.

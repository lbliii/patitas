---
name: verify-patitas-downstream
description: Verify Patitas from the downstream consumer persona - Patitas public API and export contract suites, and Furatena's ci-fast and Chirp's test suites run against this Patitas checkout in temporary worktrees.
---

# Verify Patitas - Downstream Consumer Persona

Downstream packages depend on patitas: Furatena pins patitas[syntax]>=0.7.3 and Chirp uses patitas[syntax]>=0.7.0 (as of 2026-12-24). Kida does not depend on patitas.

## Deterministic check (pass/fail gate)

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py downstream --furatena /Users/lbeezr/Developer/furatena --chirp /Users/lbeezr/Developer/chirp --run-id <run-id>
~~~

1. Patitas public API and export contract suites pass.
2. For each downstream path given: create a detached temporary worktree of upstream/main (or origin/main), run uv sync --group dev, install this Patitas checkout editable with uv pip install --no-deps -e, and confirm the downstream environment imports patitas from this checkout.
3. Furatena: the ci-fast pytest paths read from Furatena's Makefile, with -m "not browser". Chirp: uv run --no-sync pytest -m "not slow".
4. Remove the temporary worktrees and assert they are gone.

Without --furatena or --chirp, that downstream is skipped and the report notes the skip.

Evidence: .verify-artifacts/downstream/<run-id>/.

## Advisory critique rubric (report only, not a gate)

- **Upgrade clarity:** does CHANGELOG.md explain behavior changes for downstream maintainers?
- **Export contracts:** do portable Markdown export snapshots change?
- **Pin ranges:** does the change require downstreams to move their patitas pins?

See [../features/downstream.md](../features/downstream.md).

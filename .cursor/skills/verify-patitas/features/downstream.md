# Downstream consumer

A package that depends on patitas, most importantly Furatena and Chirp.

## Sub-features

- Public API in patitas.__all__.
- Portable Markdown export contracts and snapshots.
- Furatena and Chirp test suites as integration checks.

## How to get to it (user POV)

A downstream maintainer upgrades patitas and runs their own tests; a Patitas maintainer checks public API and export contracts before release.

## Driving it with persona_checks.py

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py downstream --furatena /Users/lbeezr/Developer/furatena --chirp /Users/lbeezr/Developer/chirp
~~~

Runs Patitas contract suites, then builds temporary detached downstream worktrees, swaps in this Patitas checkout, and runs their suites.

## Gotchas

- Chirp's origin is the fork lbeezr/chirp; upstream/main is preferred.
- Furatena's ci-fast list is read from its Makefile.
- Downstream environments install their own rosettes; the editable install uses --no-deps.

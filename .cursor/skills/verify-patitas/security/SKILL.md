---
name: verify-patitas-security
description: Verify Patitas from the security reviewer persona - default raw HTML and URL passthrough, sanitize() with web_safe, and pathological inputs that could cause slowdowns or recursion errors.
---

# Verify Patitas - Security Reviewer Persona

A security reviewer checks what HTML untrusted Markdown produces by default, whether the documented sanitizer removes dangerous content, and whether crafted inputs cause excessive CPU or crashes.

## Deterministic check (pass/fail gate)

~~~sh
PYTHON_GIL=0 uv run --no-sync python scripts/verify/persona_checks.py security --run-id <run-id>
~~~

Checks: the default renderer passes raw HTML through (documented CommonMark behavior, recorded as a note); sanitize(web_safe) removes raw HTML and javascript:/data: URLs and keeps safe https links; pathological inputs ("[" * 16000, "*" * 16000, "[a](" * 2000, "[a](" * 3000, "> " * 500) finish within 10 seconds or raise a documented ParseError; security suites pass (sanitize, security perf, adversarial input, LLM renderer). Timings are recorded in the report notes.

Evidence: .verify-artifacts/security/<run-id>/.

## Advisory critique rubric (report only, not a gate)

- **Sanitizer coverage:** are new URL contexts (images, directive options, autolinks) covered by sanitize()?
- **Performance cliffs:** do timings for pathological inputs regress against earlier runs?
- **Known limitations:** are docs/security.md limitations still accurate?
- **Disclosure:** suspected vulnerabilities follow the reporting guidance in docs/security.md.

See [../features/security.md](../features/security.md).

# Security Policy

The detailed security design for Patitas lives in [docs/security.md](docs/security.md): ReDoS resistance, nesting limits, known limitations, output sanitization, and reporting. This file adds a short threat model for contributors and coding agents. It restates existing behavior and does not change any security contract.

## Reporting a vulnerability

Follow the reporting guidance in docs/security.md: do not open a public GitHub issue, email security concerns to the maintainers, and allow time for a fix before public disclosure.

## Threat model for contributors and agent autonomy boundaries

### Assets

- The integrity and safety of HTML that applications render from Markdown, especially when the Markdown comes from untrusted users.
- Availability of services that parse untrusted Markdown (CPU and stack use).
- Release artifacts published to PyPI as patitas.

### Trust boundaries and attacker capabilities

- **Untrusted Markdown content.** Attackers control Markdown that an application renders. The default render() is CommonMark-compliant and passes raw HTML and javascript:/data: URLs through verbatim (docs/security.md). For untrusted output, applications must use sanitize() with a policy such as web_safe, or render_llm(). Observed on a98df37: web_safe removed raw HTML blocks and javascript:/data: links while keeping https links.
- **Pathological inputs.** The lexer avoids catastrophic backtracking, but docs/security.md lists known limitations: the inline bracket scan is O(n^2) on inputs such as "[" * N, deep emphasis delimiter runs can exhaust the stack, and thousands of ">" on one line recurse before the nesting guard. Input-size limits and timeouts are recommended defense-in-depth. Observed locally on a98df37: "[a](" repeated 4000 times took about 2.7 s and 16000 times about 30 s.
- **Nesting depth.** max_nesting_depth (default 100) bounds block-container nesting; exceeding it raises ParseError.
- **Supply chain.** Releases publish from GitHub releases (python-publish.yml). Treat dependency and workflow changes as security-relevant.

### What coding agents may do freely

- Read repository files; run make lint, make ty, the test suite, and make verify-personas.
- Create isolated worktrees and branches, and commit locally.
- Create detached temporary worktrees of downstream checkouts for the downstream persona.

### What requires explicit owner approval

- Pushing to main, force-pushing, merging, tagging, publishing to PyPI, or changing repository or ruleset settings.
- Changing sanitization, URL handling, HTML escaping, nesting limits, or a public security contract.
- Sending external messages, issues, or PRs, including vulnerability reports.

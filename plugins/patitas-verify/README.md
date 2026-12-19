# Patitas Verify

An opt-in Claude Code and Codex plugin for predictable Markdown checks.
It uses the Patitas installation in the client's Python environment. It
doesn't reimplement the parser, install packages, or modify files.

## Install from a checkout

Use macOS or Linux. Make Python 3.14 or newer with Patitas 0.6.0 available
as python3 on the client's PATH. Use the project's environment if Patitas
is installed there. For Patitas development, confirm your environment uses
the editable checkout so the suite exercises your changes, not an old wheel.

- **Claude Code:** run /plugin marketplace add /absolute/path/to/patitas
  and /plugin install patitas-verify@patitas. Reload plugins if needed.
- **Codex:** run codex plugin marketplace add /absolute/path/to/patitas
  and codex plugin add patitas-verify@patitas, then review the hook in /hooks
  and trust it only if you intend to run it.

Installing the plugin doesn't opt a project in. To configure one, create
.patitas-verify.json at the project root:

~~~json
{"files": ["README.md", "docs/guide.md"]}
~~~

The hook checks only these file paths. It flags skipped heading levels
and links with no visible label using Patitas' built-in AST rules. These
are content rules, not invalid Markdown or broken link destinations.
The source and its rendered HTML aren't printed or written.

For a trusted Patitas checkout, you can also run the checked-in CommonMark
0.31.2 corpus using the installed library's commonmark rendering profile:

~~~json
{"commonmark": "tests/fixtures/commonmark_spec_0_31_2.json"}
~~~

Use either key or both. The runner looks only in the current directory or
its parents up to the current Git worktree root. Without a config it does
nothing. Files must be inside the config directory with the appropriate
extension; the runner accepts up to 32 Markdown files and 256 KiB per file.
The checks are read-only, local and model-free. They don't lint publisher
routing/frontmatter, guarantee sanitization, or benchmark parser speed.

A failure allows one correction pass. If the check still fails, it reports
the failure without requesting another retry. Remove the project config
or disable the hook to turn the automatic check off.

For manual runs or CI, use the same check with a strict nonzero exit on
failure, including missing configuration:

~~~sh
python3 -I /absolute/path/to/patitas/plugins/patitas-verify/hooks/verify.py --root "$PWD"
~~~

The quick fixture check only compares the CommonMark profile's rendered HTML.
Run the repository's CommonMark suite for default-profile and API parity,
and separate profile/AST tests and benchmarks as relevant to the change.

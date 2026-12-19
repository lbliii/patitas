"""Run Patitas' built-in content rules on an opted-in project."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

CONFIG = ".patitas-verify.json"
MAX_CONFIG = 8192
MAX_FILES = 32
TIMEOUT = 20
MAX_REPORT = 2800


class VerificationError(Exception):
    pass


def find_config(cwd):
    # In Git, include parents only as far as the nearest worktree or submodule.
    root = next((p for p in (cwd, *cwd.parents) if (p / ".git").exists()), cwd)
    for directory in (cwd, *cwd.parents):
        candidate = directory / CONFIG
        if candidate.is_symlink() or candidate.exists():
            return candidate
        if directory == root:
            break
    return None


def config_files(path):
    if path.is_symlink() or not path.is_file():
        raise VerificationError(f"{CONFIG} must be a regular file, not a symlink.")
    with path.open("rb") as handle:
        raw = handle.read(MAX_CONFIG + 1)
    if len(raw) > MAX_CONFIG:
        raise VerificationError(f"{CONFIG} exceeds {MAX_CONFIG} bytes.")
    data = json.loads(raw)
    if not isinstance(data, dict) or not data or data.keys() - {"files", "commonmark"}:
        raise VerificationError(f"{CONFIG} accepts files and/or commonmark only.")
    names = data.get("files", [])
    if not isinstance(names, list) or len(names) > MAX_FILES or not (names or "commonmark" in data):
        raise VerificationError(f"List 1-{MAX_FILES} Markdown files or a CommonMark fixture.")
    root = path.parent

    def resolve(name, suffix):
        if not isinstance(name, str) or not name or len(name) > 300 or not name.isprintable():
            raise VerificationError("Each file must be a nonempty printable path (max 300 chars).")
        p = Path(name)
        if p.is_absolute() or ".." in p.parts or p.suffix.lower() != suffix:
            raise VerificationError(f"Each {suffix} file must be a project-relative path.")
        resolved = (root / p).resolve()
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise VerificationError(f"{name!r} must resolve to a regular file inside the project.")
        return str(resolved.relative_to(root))

    files = [resolve(name, ".md") for name in names]
    if len(set(files)) != len(files):
        raise VerificationError("Duplicate Markdown file in files.")
    spec = resolve(data["commonmark"], ".json") if "commonmark" in data else None
    return files, spec


def verify(config):
    files, spec = config_files(config)
    args = ([f"--commonmark={spec}"] if spec is not None else []) + ["--", *files]
    probe = Path(__file__).with_name("check_markdown.py")
    try:
        result = subprocess.run(
            [sys.executable, "-I", str(probe), *args],
            cwd=config.parent,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise VerificationError(f"Patitas check exceeded {TIMEOUT} seconds.") from exc
    if result.returncode:
        output = result.stdout or "Patitas checker could not start; use Python 3.14+ with Patitas."
        raise VerificationError(output.strip()[:MAX_REPORT])
    return result.stdout.strip()


def hook():
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict) or payload.get("hook_event_name") != "Stop":
            return 0
        retry = payload.get("stop_hook_active")
        if not isinstance(retry, bool):
            return 0
        cwd = Path(payload["cwd"])
        if not cwd.is_absolute() or not cwd.is_dir():
            return 0
        cwd = cwd.resolve()
    except KeyError, TypeError, ValueError, OSError, RuntimeError:
        return 0
    try:
        config = find_config(cwd)
        if config is not None:
            verify(config)
    except (VerificationError, OSError, ValueError, RuntimeError) as exc:
        note = str(exc)[:MAX_REPORT]
        if retry:
            print(
                json.dumps({"systemMessage": f"Patitas still did not pass after one retry. {note}"})
            )
            return 0
        print(
            f"Patitas content check did not pass. Fix or report the findings.\n{note}",
            file=sys.stderr,
        )
        return 2
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hook", action="store_true", help="Read Stop event from stdin")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project directory for CI")
    args = parser.parse_args()
    if args.hook:
        return hook()
    try:
        if not args.root.is_dir():
            raise VerificationError("--root must name an existing directory.")
        config = find_config(args.root.resolve())
        if config is None:
            raise VerificationError(f"No {CONFIG} found. List the Markdown files to check first.")
        print(verify(config))
    except (VerificationError, OSError, ValueError, RuntimeError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

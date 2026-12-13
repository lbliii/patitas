"""Stage a trusted Furatena site's Markdown and Python API docs in a new local tree."""

import argparse
import posixpath
import shutil
from collections import defaultdict
from pathlib import Path

import yaml


def stage(site: Path, output: Path) -> None:
    """Keep the authored index and add only public, unambiguous module routes."""
    from furatena.catalog.autodoc import generate_autodoc_nodes, load_autodoc_config
    from furatena.catalog.lifecycle import is_public_meta

    site = site.resolve()
    root = site / "content"
    if output.exists():
        raise FileExistsError(output)
    if not root.is_dir() or output.resolve().is_relative_to(root):
        raise ValueError("expected a content root and a separate destination")
    config = site / "config/autodoc.yaml"
    settings = load_autodoc_config(config)
    python = settings.get("python", {})
    if (
        not python.get("source_dirs")
        or not python.get("enabled", True)
        or python.get("include_private")
        or python.get("include_special")
        or settings.get("openapi", {}).get("enabled")
    ):
        raise ValueError("expected a public Python-only autodoc configuration")
    prefix = python.get("output_prefix", "api").strip("/")
    if not prefix or not all(part.replace("-", "_").isidentifier() for part in prefix.split("/")):
        raise ValueError("invalid API route")
    nodes = generate_autodoc_nodes(config, repo_root=site, workers=1)
    index = None
    modules = {}
    children = defaultdict(list)
    for node in nodes:
        if not is_public_meta(node.meta):
            continue
        if node.slug == prefix and index is None:
            index = node
            continue
        if not node.slug.startswith(prefix + "/"):
            raise ValueError("unexpected generated API route")
        parts = node.slug[len(prefix) + 1 :].split("/")
        if not all(part.isidentifier() for part in parts):
            raise ValueError("invalid module route")
        if any(part.startswith("_") for part in parts):
            continue
        if node.slug in modules:
            raise ValueError(f"API route collision at {node.slug}")
        modules[node.slug] = node
        children[node.slug.rpartition("/")[0]].append(node.slug)
    if not index or not modules or any(k != prefix and k not in modules for k in children):
        raise ValueError("incomplete public module inventory")

    sources = {}
    for file in root.rglob("*.md"):
        if file.is_symlink() or not file.is_file():
            raise ValueError("expected regular Markdown files")
        sources[file.relative_to(root).as_posix()] = file
    generated = {}
    for slug, node in [(prefix, index), *sorted(modules.items())]:
        name = slug + "/_index.md"
        if slug + ".md" in sources or slug + "/index.md" in sources:
            raise ValueError(f"API route collision at {slug}")
        if name in sources:
            if slug == prefix:
                continue
            raise ValueError(f"API route collision at {slug}")
        # Rebuild the navigation from the filtered inventory. The provider's
        # default index can reference private modules even with private output off.
        if slug == prefix:
            text = f"# {node.title}\n\n## Modules"
            targets = sorted(modules)
        else:
            text = node.body_md.rstrip()
            targets = sorted(children[slug])
            if targets:
                text += "\n\n## Submodules"
        if targets:
            text += "\n\n" + "\n".join(
                f"- [`{modules[child].title}`]({posixpath.relpath(child, slug)}/_index.md)"
                for child in targets
            )
        generated[name] = text + "\n"

    output.mkdir()
    for name, source in sources.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for name, text in generated.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as stream:
            stream.write(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "site", type=Path, help="Trusted site containing content and config/autodoc.yaml"
    )
    parser.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        stage(args.site, args.output)
    except (ImportError, OSError, ValueError, yaml.YAMLError) as error:
        parser.error(str(error))

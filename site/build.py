"""Build the Patitas Pages site with project-relative URLs and real heading targets."""

import json
import subprocess
import sys
from contextlib import ExitStack
from importlib.resources import files
from pathlib import Path

SITE = Path(__file__).resolve().parent

# Bengal removes the Markdown H1 in favor of a hero. Preserve the original
# heading ID at the top of the document, even for differently titled heroes.
DOC_ANCHOR = (
    '<div class="docs-main">',
    '<div class="docs-main"{% if toc_items and toc_items[0].level == 1 %}'
    ' id="{{ toc_items[0].id }}"{% end %}>',
)
OVERRIDES = {
    "base.html": [
        ('href="{{ rss_href }}"', 'href="{{ rss_href | absolute_url }}"'),
        ("asset_url('site.webmanifest')", "'/site.webmanifest' | absolute_url"),
    ],
    # A share target must be usable outside the current browser origin.
    "partials/page-hero/_macros.html": [
        (
            "page_url = canonical_url(_get_page_url(page))",
            'page_url = "https://lbliii.github.io" ~ canonical_url(_get_page_url(page))',
        )
    ],
    "doc/single.html": [DOC_ANCHOR],
    "doc/list.html": [DOC_ANCHOR],
}


def write_manifest(public: Path) -> None:
    """Point to the actual fingerprinted icons relative to the project root."""
    assets = json.loads((public / "asset-manifest.json").read_text(encoding="utf-8"))["assets"]
    default = public / assets["site.webmanifest"]["output_path"]
    manifest = json.loads(default.read_text(encoding="utf-8"))
    manifest.update(name="Patitas", short_name="Patitas", start_url="./")
    for icon in manifest["icons"]:
        icon["src"] = assets[Path(icon["src"]).name]["output_path"]
    (public / "site.webmanifest").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    # Override only the affected templates while rendering. Never overwrite
    # a local template or silently accept a changed theme layout.
    theme = files("bengal").joinpath("themes/default/templates")
    with ExitStack() as cleanup:
        for name, edits in OVERRIDES.items():
            template = theme.joinpath(name).read_text(encoding="utf-8")
            for original, replacement in edits:
                if template.count(original) != 1:
                    raise RuntimeError(f"Review the Pages template override for {name}")
                template = template.replace(original, replacement)
            target = SITE / "templates" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8") as output:
                cleanup.callback(target.unlink)
                output.write(template)

        subprocess.run(
            [
                sys.executable,
                "-m",
                "bengal",
                "build",
                "--environment",
                "production",
                "--no-incremental",
                "--strict",
            ],
            cwd=SITE,
            check=True,
        )
    write_manifest(SITE / "public")


if __name__ == "__main__":
    main()

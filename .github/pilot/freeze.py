from pathlib import Path

from furatena.catalog.edition_shards import freeze_edition_shards
from furatena.catalog.registry import CatalogRegistry

root = Path.cwd()
app = root / "source"
app.mkdir(exist_ok=True)
config = app / "docs.yaml"
config.write_text("""mounts:
  - id: patitas
    label: Patitas
    default: true
    url_prefix: /patitas
    source:
      provider: git
      repo: https://github.com/lbliii/patitas.git
      ref: v0.7.3
      path: site/content/docs/get-started
    editions:
      source: tags
      count: 1
""")
registry = CatalogRegistry.from_config(config, repo_root=root, app_root=app, autodoc=False)
print(registry.discovered_editions_for("patitas"))
print(freeze_edition_shards(registry, root / "frozen"))

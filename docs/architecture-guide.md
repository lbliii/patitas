# How Patitas works

The lexer tracks source locations. The parser constructs immutable nodes, and renderers consume those nodes. Parsing and output sanitization have different contracts. Enforce the output policy before rendering untrusted input for the intended destination.

## Follow a change

Change the heading level in the README example. Check the node, source location and HTML together. Preserve the explicit raw HTML and URL cases.

Start with the [focused tests](../tests/test_renderer.py) and the [design or integration notes](../docs/security.md).
Exercise the [first example](../README.md) from an installed package as well.

## Publish the guide

Edit public Markdown in [site/content](../site/content). Engineering notes stay outside
the public mount. The [Pages workflow](../.github/workflows/pages.yml) builds the
site in a separate Furatena environment on free-threaded Python 3.14.

Preview the guide from the repository root with the same [publisher versions](../site/publisher.txt)
as CI. Keep the publisher separate from your development environment. API pages
use the source in this checkout.

```sh
export PYTHON_GIL=0
publisher="$(mktemp -d)/publisher"
uv venv --python 3.14t "$publisher"
uv pip install --refresh-package furatena --python "$publisher/bin/python" -r site/publisher.txt
uv pip check --python "$publisher/bin/python"
"$publisher/bin/fura" --app-root site serve --author
```

When changing the homepage banner, preview it at 390, 1650, 2048 and 2560 CSS pixels wide.
Keep `Markdown,` together on the first line and `unfolded.` on the second, clear of the artwork.

Stop the preview and run the following from the same shell for a static build.
A fresh directory keeps prior exports out of the artifact.

```sh
export FURA_OUTPUT_ROOT="$(mktemp -d)"
"$publisher/bin/fura" --app-root site check --content-only --warnings-as-errors
"$publisher/bin/fura" --app-root site export --fresh --release-feed --base-path /patitas --base-url https://lbliii.github.io/patitas
"$publisher/bin/python" site/verify_pages.py
PATITAS_PAGES_OUTPUT="$FURA_OUTPUT_ROOT/pages" uv run --group dev pytest -q tests/test_pages.py
```

Furatena publishes `rss.xml` and adds release dates to article metadata. Keep
`--release-feed` enabled to preserve subscription links and existing item IDs.

Pull requests build and verify the site. Only the main branch can upload and
deploy the staged `$FURA_OUTPUT_ROOT/pages` directory. To update the publisher,
edit [publisher.in](../site/publisher.in) and rerun the compile command at the
top of `site/publisher.txt`.

Before switching, compare the guide, Markdown copy and search entry. Check a
deep link from the prior release. If a route or visibility check fails, restore
the last verified Pages artifact and revert the publishing change.

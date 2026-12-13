# Patitas compact syntax gallery

**Original design review · 13 December 2026 · Patitas maintainers**

**Implementation update** — Linked cards and peer headings for steps and tabs
are now implemented in the Patitas profile. Numbered steps remain a design
comparison. The nested-list regression below records the pre-fix output.
The [regression test](../tests/test_nested_list_blank.py) checks the full
Lucky Cat example against a second reader. The [guide](../site/content/docs/directives/compact.md)
describes the accepted forms. Everything below records the original study.

## Initial recommendation

Try linked cards first. Compare headings for procedures. Hold numbered steps until Patitas preserves the first bullet after a blank line. The Lucky Cat example and its reduced case expose this on the proposed portable output. Keep code tabs, unlinked cards and complex explicit bodies available. A plain list remains a list outside an explicit container. No syntax has been registered.

Only the opt-in Patitas profile would recognize the shorthand. A heading group takes the first direct heading as its level. Only direct peers at that level start another panel or step. A deeper heading stays inside the body. Code and nested directives are opaque. Preserve body headings in the outline and exclude group labels. A shallower heading, mixed child forms, unknown options or invalid quoting need a located diagnostic before conversion. Keep existing explicit syntax for ambiguous content.

## Examples

| Example | Original lines | Candidate lines | Heading alternative | Recommendation |
|---|---:|---:|---:|---|
| Kida · Five linked cards | 36 | 19 | — | Try first |
| Chirp · Lucky Cat trade panel | 299 | 292 | 292 | Compare headings |
| Reader check · Missing first bullet | 4 | 4 | — | Hold numbered steps |
| Chirp · SQL migrations | 40 | 42 | 42 | Compare headings |
| Review · Moving a warning | 40 | 42 | 42 | Stress test |
| Chirp · Two ways to start | 31 | 31 | — | Try with care |
| Chirp · Synced installers | 18 | 18 | — | Keep as written |
| Furatena · Paths through the docs | 35 | 19 | — | Try first |
| Furatena · PDF tabs and disclosure | 16 | 13 | — | Try with care |
| Pounce · Replacing Uvicorn | 30 | 25 | 25 | Compare headings |
| Furatena · Evidence without links | 12 | 12 | — | Keep explicit |
| Furatena · Tabs inside a code sample | 10 | 10 | — | Keep literal |
| Furatena · Nested lists and callouts | 18 | 18 | — | Keep as written |
| Boundary · Headings and code | 13 | 14 | — | Test the boundary |
| Boundary · Quotes and URL suffixes | 7 | 4 | — | Test the boundary |
| Boundary · Ordinary list | 2 | 2 | — | Keep literal |
| Boundary · Broken badge | 4 | 4 | — | Reject this edit |

## Review protocol

Use separate reviewers for the same blinded edit. Show one syntax per trial and rotate presentation order. Record source meaning before and after, affected scope, time, and any miss before showing the key. The trials use deliberate changes to a destination, installer command and warning location. A decorative icon edit is the negative control. No independent results have been collected. Keep the explicit form if it makes any consequential edit easier to identify.

Each paired fixture shares one intended interpretation and one portable target. The malformed badge is a rejection case. These targets are design examples, not exporter output. The Lucky Cat links use project-relative logical routes checked against source pages. Deployments must resolve the actual prefix.

## Source snapshots

- kida `d291b81ad10bcf3ff5f9656eeb745c3c215ab869`
- chirp `47f004f00d52618d42a23402e3c38805c950bce6`
- furatena `b8b57700db75af6d6b664d9230e868503e3914b9`
- pounce `9b2436746c3829507853af37a218ccf456bb72d8`

## Kida · Five linked cards

kida/site/content/docs/_index.md L35–70

**Try first** · Keep badge text and exact destinations.

[Paired fixture](../tests/fixtures/compact/kida.json)

### Original

~~~~markdown
:::{cards}
:columns: 2
:gap: medium

:::{card} Build Typed Components
:icon: layers
:link: /docs/usage/components/
:description: Defs, slots, scoped state, and static call-site validation
:badge: Core
:::{/card}

:::{card} Get Started
:icon: arrow-clockwise
:link: ./get-started/
:description: Install Kida and render your first component
:::{/card}

:::{card} Kida vs Jinja2 Macros
:icon: sidebar
:link: /docs/tutorials/component-comparison/
:description: Compare typed props, named slots, scoping, and validation
:::{/card}

:::{card} Learning Tracks
:icon: book
:link: /tracks/
:description: Goal-oriented journeys — Jinja2 migration, Chirp + Kida, framework integration
:::{/card}

:::{card} API Reference
:icon: bookmark
:link: ./reference/api/
:description: Complete API documentation with examples
:::{/card}

:::{/cards}
~~~~

### Proposal

~~~~markdown
:::{cards}
:columns: 2
:gap: medium

- [Build Typed Components](/docs/usage/components/) {icon=layers badge=Core}
  Defs, slots, scoped state, and static call-site validation

- [Get Started](./get-started/) {icon=arrow-clockwise}
  Install Kida and render your first component

- [Kida vs Jinja2 Macros](/docs/tutorials/component-comparison/) {icon=sidebar}
  Compare typed props, named slots, scoping, and validation

- [Learning Tracks](/tracks/) {icon=book}
  Goal-oriented journeys — Jinja2 migration, Chirp + Kida, framework integration

- [API Reference](./reference/api/) {icon=bookmark}
  Complete API documentation with examples
:::
~~~~

### Portable CommonMark target

~~~~markdown
- [Build Typed Components](/docs/usage/components/) **Core**
  Defs, slots, scoped state, and static call-site validation

- [Get Started](./get-started/)
  Install Kida and render your first component

- [Kida vs Jinja2 Macros](/docs/tutorials/component-comparison/)
  Compare typed props, named slots, scoping, and validation

- [Learning Tracks](/tracks/)
  Goal-oriented journeys — Jinja2 migration, Chirp + Kida, framework integration

- [API Reference](./reference/api/)
  Complete API documentation with examples
~~~~

## Chirp · Lucky Cat trade panel

chirp/site/content/docs/tutorials/lucky-cat-trade-panel.md L28–326

**Compare headings** · Five steps contain nested callouts, Kida templates and a disclosure. Compare code indentation.

[Paired fixture](../tests/fixtures/compact/lucky.json)

### Original

~~~~markdown
::::{steps}

:::{step} Scaffold (~2 min)

```bash
chirp new trade-slice --shell
cd trade-slice
```

The `--shell` flag scaffolds an `app.py` with [[docs/build-apps/ui-extensions/boosted-navigation|boosted navigation]] (`#main` swaps), CSRF, and the secure middleware stack (Session → CSRF → SecurityHeaders) — the same foundation Lucky Cat builds on. It also scaffolds a layout that extends the [[docs/build-apps/ui-extensions/chirp-ui|ChirpUI app shell]].

Wire the ChirpUI runtime so the app serves `chirpui.css`, the ChirpUI filters, and the ChirpUI contract checks. Add this to the scaffolded `app.py`, after `app = App(config=config)`:

```python
from chirp import use_chirp_ui

use_chirp_ui(app)
```

The scaffold does not call `use_chirp_ui(app)` for you. Skip it and an app whose layout extends a ChirpUI layout serves unstyled chrome and trips the `chirpui_runtime` contract check.

Add a tiny simulated market list (Lucky Cat's real feed lives in `feed.py`; we inline the shape for speed):

```python
# markets.py — DOMAIN (teaching stub; Lucky Cat uses SimFeed)
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Market:
    symbol: str
    display_name: str
    quote: str = "$MEOW"

MARKETS = (
    Market("BTC-$MEOW", "Bitcoin"),
    Market("ETH-$MEOW", "Ethereum"),
    Market("SOL-$MEOW", "Solana"),
)
```

Register it once so every mounted page can depend on `markets_list` from `_context.py`. A `_context.py` provider must export a function named **`context`** that returns a dict; Chirp merges that dict into the cascade context. A function with any other name is ignored.

```python
# pages/_context.py
import markets

def context() -> dict:
    return {"markets_list": markets.MARKETS}
```
:::{/step}

:::{step} Markets grid — `GET /` as `Page` (~6 min)

[[docs/build-apps/pages-navigation/filesystem-routing|Filesystem routing]] maps `pages/page.py` → `GET /`. Return a **`Page`** when the response should paint the full app shell (topbar + rail + your content block).

**Handler** (`pages/page.py`):

```python
from chirp import Page

def get(markets_list) -> Page:
    return Page(
        "home/page.html",
        "page_content",
        page_block_name="page_root",
        markets=markets_list,
    )
```

The three positional args to `Page` are the teaching contract:

| Argument | Role |
|----------|------|
| `"home/page.html"` | Template path under `pages/` |
| `"page_content"` | Block swapped into the shell on boosted navigation |
| `page_block_name="page_root"` | Outer wrapper id (`#page-root`) the shell selects |

**Template** (`pages/home/page.html`):

```html
{% block page_root %}
<div id="page-root">
{% block page_content %}
<div class="page">
  <header>
    <h1>Markets</h1>
    <p class="muted">Pick a market, then head to Trade to place an order.</p>
  </header>

  <div id="markets-grid" class="markets-grid">
    {% for m in markets %}
    <a class="market-card" href="/markets/{{ m.symbol }}">
      <span class="market-card__sym">{{ m.symbol }}</span>
      <span class="market-card__name">{{ m.display_name }}</span>
    </a>
    {% end %}
  </div>

  <p><a href="/trade">Open trade panel →</a></p>
</div>
{% end %}
</div>
{% end %}
```

Mount pages last in `app.py`:

```python
app.mount_pages("pages")
```

Run `python app.py` and open `http://127.0.0.1:8000/`. You should see a grid inside the ChirpUI shell. Boosted links swap only `#main`; the rail re-renders server-side from the current path.

:::{note}
In the shipping Lucky Cat example, `GET /` is an **alias** for the curated Markets Home lobby (`pages/page.py` and `pages/markets/page.py` share `lobby.lobby_context` so the two routes never drift). The **`Page` return type and `#markets-grid` id** are the same idea — a bounded card grid as your landing surface. See [`pages/_components/market.html`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/_components/market.html) for the production `market_grid` macro.
:::
:::{/step}

:::{step} Trade room — the order form (~4 min)

Add `pages/trade/page.py` → `GET /trade`. Still a **`Page`**, but now the template owns the form markup the mutation route will re-render.

**Handler** (`pages/trade/page.py`):

```python
import trade_store
from chirp import Page

def get(markets_list) -> Page:
    return Page(
        "trade/page.html",
        "page_content",
        page_block_name="page_root",
        markets=markets_list,
        positions=trade_store.positions(),
        open_order_count=trade_store.open_order_count(),
    )
```

Extract the form body into a **`{% def %}`** so the full-page render and the 422 re-render emit identical markup — Lucky Cat's `order_form_body` in `pages/trade/page.html` is the canonical pattern:

```html
{% def order_form_body(markets=(), form=none, errors=none) %}
{% set f = form ?? {} %}
{% set errs = errors ?? {} %}
<form id="order-form"
      hx-post="{{ url_for('trade.order') }}"
      hx-swap="none"
      hx-disabled-elt="find button">
  {{ csrf_field() }}
  <label>Market
    <select name="symbol">
      {% for m in markets %}
      <option value="{{ m.symbol }}"
        {{ "selected" if m.symbol == (f?["symbol"] ?? "") else "" }}>
        {{ m.symbol }}
      </option>
      {% end %}
    </select>
  </label>
  <label>Size
    <input type="number" name="size" step="any"
           value="{{ f?['size'] ?? '' }}">
    {% if errs?["size"] %}
    <ul class="field-errors">{% for msg in errs["size"] %}<li>{{ msg }}</li>{% end %}</ul>
    {% end %}
  </label>
  <button type="submit">Place order</button>
</form>
{% end %}

{% block page_content %}
<section aria-label="Place order">
  {% block order_form %}
  {{ order_form_body(markets=markets, form=form ?? none, errors=errors ?? none) }}
  {% end %}
</section>
<section aria-label="Positions">
  <h2>Open orders: <span id="open-order-count">{{ open_order_count ?? 0 }}</span></h2>
  <div id="positions">
    {% if positions %}
    <table>...</table>
    {% else %}
    <p class="muted">No positions yet.</p>
    {% end %}
  </div>
</section>
{% end %}
```

Register the mutation route in **`app.py` before `mount_pages`** (Lucky Cat registers all mutations ahead of the filesystem mount so route names resolve cleanly):

```python
@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    ...
```
:::{/step}

:::{step} Invalid order → `ValidationError` (422 in place) (~4 min)

When validation fails, return **`ValidationError(template, block, …)`**. Chirp responds with **422** and re-renders *only* the named block — field errors and submitted values preserved, no navigation.

```python
from chirp import FormAction, Fragment, Request, ValidationError

_TRADE_TEMPLATE = "trade/page.html"

@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    form = await request.form()
    symbol = (form.get("symbol") or "").strip()
    size_raw = (form.get("size") or "").strip()
    values = {"symbol": symbol, "size": size_raw}

    errors, parsed = trade_store.validate_order(symbol, size_raw)
    if errors:
        return ValidationError(
            _TRADE_TEMPLATE,
            "order_form",
            errors=errors,
            form=values,
            markets=markets.MARKETS,
        )

    # success path — next section
```

**Try it:** submit an empty size or an amount larger than your balance. The form stays put; htmx swaps the `order_form` block; the shell chrome does not reload.

The form uses `hx-swap="none"` because **`ValidationError` targets the block directly** — htmx does not need a primary swap target. That matches Lucky Cat's trade form and avoids inheriting the boosted shell's `#main` target.

:::{tip}
The login flow in [`pages/login/page.py`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/login/page.py) uses the same **`ValidationError` → 422** pattern. If form swaps land in the wrong place inside a boosted shell, add an explicit `hx-select="#order-form"` on the form — see [[docs/build-apps/ui-extensions/app-shell|App Shells]].
:::
:::{/step}

:::{step} Clean fill → `FormAction` + multi-target OOB (~4 min)

On success, return **`FormAction(redirect, primary_fragment, *oob_fragments)`**:

- **htmx** — primary fragment swaps the form; OOB fragments (`hx-swap-oob` baked in the template) update distant targets in one response.
- **plain POST (no JS)** — **303** redirect to `redirect` (the no-JS floor).

```python
def _toast(message: str) -> Fragment:
    return Fragment("_components/toast_oob.html", "toast", message=message)

@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    ...
    order = trade_store.try_place_order(symbol, parsed["size"], parsed["fill_price"])
    if order is None:
        return ValidationError(...)  # concurrent balance race — same 422 path

    return FormAction(
        "/trade",
        # Primary swap — reset the form (empty values, no errors).
        Fragment(_TRADE_TEMPLATE, "order_form", markets=markets.MARKETS, form={}, errors=None),
        # OOB twins — each bakes its own id + hx-swap-oob in the template.
        Fragment(_TRADE_TEMPLATE, "positions_oob", positions=trade_store.positions()),
        Fragment(_TRADE_TEMPLATE, "open_order_count_oob",
                 open_order_count=trade_store.open_order_count()),
        _toast(f"Filled buy {order.size:g} {order.symbol}."),
    )
```

Add the OOB fragment blocks at the bottom of `trade/page.html` (Lucky Cat keeps them beside the full-page twins):

```html
{% fragment positions_oob %}
<div id="positions" hx-swap-oob="innerHTML">
  {# same table body as the full-page #positions block #}
</div>
{% endfragment %}

{% fragment open_order_count_oob %}
<span id="open-order-count" hx-swap-oob="innerHTML">{{ open_order_count ?? 0 }}</span>
{% endfragment %}
```

**Try it:** place a small market buy. The form clears, the positions table updates, the open-order badge changes, and a toast appears — one round trip, zero client-side state.

:::{dropdown} Advanced: pushing a live balance signal on fill

A fill in the full example also pushes the new $MEOW balance through a [[docs/build-apps/streaming-updates/signals|live signal]] so the topbar updates over `/_chirp/live` instead of an OOB twin. That is the declare-once / bind-many signal pattern — out of scope for this slice.

The framework primitive is `app.emit(name, value, *, audience_key="")`. Lucky Cat wraps it in a small local `emit_signal(...)` helper (in `examples/chirpui/lucky_cat/app.py`, not importable from `chirp`) that resolves the per-session audience key for you:

```python
# Lucky Cat fan-out: a fill emits the new balance to the visitor's session.
app.emit("balance", new_balance, audience_key=session_key)
```

The OOB set this tutorial reproduces lives in `_fill_fragments()` in that same `app.py`.
:::{/dropdown}
:::{/step}

::::{/steps}
~~~~

### Numbered steps

~~~~markdown
::::{steps}
1. Scaffold (~2 min)

   ```bash
   chirp new trade-slice --shell
   cd trade-slice
   ```

   The `--shell` flag scaffolds an `app.py` with [[docs/build-apps/ui-extensions/boosted-navigation|boosted navigation]] (`#main` swaps), CSRF, and the secure middleware stack (Session → CSRF → SecurityHeaders) — the same foundation Lucky Cat builds on. It also scaffolds a layout that extends the [[docs/build-apps/ui-extensions/chirp-ui|ChirpUI app shell]].

   Wire the ChirpUI runtime so the app serves `chirpui.css`, the ChirpUI filters, and the ChirpUI contract checks. Add this to the scaffolded `app.py`, after `app = App(config=config)`:

   ```python
   from chirp import use_chirp_ui

   use_chirp_ui(app)
   ```

   The scaffold does not call `use_chirp_ui(app)` for you. Skip it and an app whose layout extends a ChirpUI layout serves unstyled chrome and trips the `chirpui_runtime` contract check.

   Add a tiny simulated market list (Lucky Cat's real feed lives in `feed.py`; we inline the shape for speed):

   ```python
   # markets.py — DOMAIN (teaching stub; Lucky Cat uses SimFeed)
   from dataclasses import dataclass

   @dataclass(frozen=True, slots=True)
   class Market:
       symbol: str
       display_name: str
       quote: str = "$MEOW"

   MARKETS = (
       Market("BTC-$MEOW", "Bitcoin"),
       Market("ETH-$MEOW", "Ethereum"),
       Market("SOL-$MEOW", "Solana"),
   )
   ```

   Register it once so every mounted page can depend on `markets_list` from `_context.py`. A `_context.py` provider must export a function named **`context`** that returns a dict; Chirp merges that dict into the cascade context. A function with any other name is ignored.

   ```python
   # pages/_context.py
   import markets

   def context() -> dict:
       return {"markets_list": markets.MARKETS}
   ```

2. Markets grid — `GET /` as `Page` (~6 min)

   [[docs/build-apps/pages-navigation/filesystem-routing|Filesystem routing]] maps `pages/page.py` → `GET /`. Return a **`Page`** when the response should paint the full app shell (topbar + rail + your content block).

   **Handler** (`pages/page.py`):

   ```python
   from chirp import Page

   def get(markets_list) -> Page:
       return Page(
           "home/page.html",
           "page_content",
           page_block_name="page_root",
           markets=markets_list,
       )
   ```

   The three positional args to `Page` are the teaching contract:

   | Argument | Role |
   |----------|------|
   | `"home/page.html"` | Template path under `pages/` |
   | `"page_content"` | Block swapped into the shell on boosted navigation |
   | `page_block_name="page_root"` | Outer wrapper id (`#page-root`) the shell selects |

   **Template** (`pages/home/page.html`):

   ```html
   {% block page_root %}
   <div id="page-root">
   {% block page_content %}
   <div class="page">
     <header>
       <h1>Markets</h1>
       <p class="muted">Pick a market, then head to Trade to place an order.</p>
     </header>

     <div id="markets-grid" class="markets-grid">
       {% for m in markets %}
       <a class="market-card" href="/markets/{{ m.symbol }}">
         <span class="market-card__sym">{{ m.symbol }}</span>
         <span class="market-card__name">{{ m.display_name }}</span>
       </a>
       {% end %}
     </div>

     <p><a href="/trade">Open trade panel →</a></p>
   </div>
   {% end %}
   </div>
   {% end %}
   ```

   Mount pages last in `app.py`:

   ```python
   app.mount_pages("pages")
   ```

   Run `python app.py` and open `http://127.0.0.1:8000/`. You should see a grid inside the ChirpUI shell. Boosted links swap only `#main`; the rail re-renders server-side from the current path.

   :::{note}
   In the shipping Lucky Cat example, `GET /` is an **alias** for the curated Markets Home lobby (`pages/page.py` and `pages/markets/page.py` share `lobby.lobby_context` so the two routes never drift). The **`Page` return type and `#markets-grid` id** are the same idea — a bounded card grid as your landing surface. See [`pages/_components/market.html`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/_components/market.html) for the production `market_grid` macro.
   :::

3. Trade room — the order form (~4 min)

   Add `pages/trade/page.py` → `GET /trade`. Still a **`Page`**, but now the template owns the form markup the mutation route will re-render.

   **Handler** (`pages/trade/page.py`):

   ```python
   import trade_store
   from chirp import Page

   def get(markets_list) -> Page:
       return Page(
           "trade/page.html",
           "page_content",
           page_block_name="page_root",
           markets=markets_list,
           positions=trade_store.positions(),
           open_order_count=trade_store.open_order_count(),
       )
   ```

   Extract the form body into a **`{% def %}`** so the full-page render and the 422 re-render emit identical markup — Lucky Cat's `order_form_body` in `pages/trade/page.html` is the canonical pattern:

   ```html
   {% def order_form_body(markets=(), form=none, errors=none) %}
   {% set f = form ?? {} %}
   {% set errs = errors ?? {} %}
   <form id="order-form"
         hx-post="{{ url_for('trade.order') }}"
         hx-swap="none"
         hx-disabled-elt="find button">
     {{ csrf_field() }}
     <label>Market
       <select name="symbol">
         {% for m in markets %}
         <option value="{{ m.symbol }}"
           {{ "selected" if m.symbol == (f?["symbol"] ?? "") else "" }}>
           {{ m.symbol }}
         </option>
         {% end %}
       </select>
     </label>
     <label>Size
       <input type="number" name="size" step="any"
              value="{{ f?['size'] ?? '' }}">
       {% if errs?["size"] %}
       <ul class="field-errors">{% for msg in errs["size"] %}<li>{{ msg }}</li>{% end %}</ul>
       {% end %}
     </label>
     <button type="submit">Place order</button>
   </form>
   {% end %}

   {% block page_content %}
   <section aria-label="Place order">
     {% block order_form %}
     {{ order_form_body(markets=markets, form=form ?? none, errors=errors ?? none) }}
     {% end %}
   </section>
   <section aria-label="Positions">
     <h2>Open orders: <span id="open-order-count">{{ open_order_count ?? 0 }}</span></h2>
     <div id="positions">
       {% if positions %}
       <table>...</table>
       {% else %}
       <p class="muted">No positions yet.</p>
       {% end %}
     </div>
   </section>
   {% end %}
   ```

   Register the mutation route in **`app.py` before `mount_pages`** (Lucky Cat registers all mutations ahead of the filesystem mount so route names resolve cleanly):

   ```python
   @app.route("/trade/order", methods=["POST"], name="trade.order")
   async def place_order(request: Request):
       ...
   ```

4. Invalid order → `ValidationError` (422 in place) (~4 min)

   When validation fails, return **`ValidationError(template, block, …)`**. Chirp responds with **422** and re-renders *only* the named block — field errors and submitted values preserved, no navigation.

   ```python
   from chirp import FormAction, Fragment, Request, ValidationError

   _TRADE_TEMPLATE = "trade/page.html"

   @app.route("/trade/order", methods=["POST"], name="trade.order")
   async def place_order(request: Request):
       form = await request.form()
       symbol = (form.get("symbol") or "").strip()
       size_raw = (form.get("size") or "").strip()
       values = {"symbol": symbol, "size": size_raw}

       errors, parsed = trade_store.validate_order(symbol, size_raw)
       if errors:
           return ValidationError(
               _TRADE_TEMPLATE,
               "order_form",
               errors=errors,
               form=values,
               markets=markets.MARKETS,
           )

       # success path — next section
   ```

   **Try it:** submit an empty size or an amount larger than your balance. The form stays put; htmx swaps the `order_form` block; the shell chrome does not reload.

   The form uses `hx-swap="none"` because **`ValidationError` targets the block directly** — htmx does not need a primary swap target. That matches Lucky Cat's trade form and avoids inheriting the boosted shell's `#main` target.

   :::{tip}
   The login flow in [`pages/login/page.py`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/login/page.py) uses the same **`ValidationError` → 422** pattern. If form swaps land in the wrong place inside a boosted shell, add an explicit `hx-select="#order-form"` on the form — see [[docs/build-apps/ui-extensions/app-shell|App Shells]].
   :::

5. Clean fill → `FormAction` + multi-target OOB (~4 min)

   On success, return **`FormAction(redirect, primary_fragment, *oob_fragments)`**:

   - **htmx** — primary fragment swaps the form; OOB fragments (`hx-swap-oob` baked in the template) update distant targets in one response.
   - **plain POST (no JS)** — **303** redirect to `redirect` (the no-JS floor).

   ```python
   def _toast(message: str) -> Fragment:
       return Fragment("_components/toast_oob.html", "toast", message=message)

   @app.route("/trade/order", methods=["POST"], name="trade.order")
   async def place_order(request: Request):
       ...
       order = trade_store.try_place_order(symbol, parsed["size"], parsed["fill_price"])
       if order is None:
           return ValidationError(...)  # concurrent balance race — same 422 path

       return FormAction(
           "/trade",
           # Primary swap — reset the form (empty values, no errors).
           Fragment(_TRADE_TEMPLATE, "order_form", markets=markets.MARKETS, form={}, errors=None),
           # OOB twins — each bakes its own id + hx-swap-oob in the template.
           Fragment(_TRADE_TEMPLATE, "positions_oob", positions=trade_store.positions()),
           Fragment(_TRADE_TEMPLATE, "open_order_count_oob",
                    open_order_count=trade_store.open_order_count()),
           _toast(f"Filled buy {order.size:g} {order.symbol}."),
       )
   ```

   Add the OOB fragment blocks at the bottom of `trade/page.html` (Lucky Cat keeps them beside the full-page twins):

   ```html
   {% fragment positions_oob %}
   <div id="positions" hx-swap-oob="innerHTML">
     {# same table body as the full-page #positions block #}
   </div>
   {% endfragment %}

   {% fragment open_order_count_oob %}
   <span id="open-order-count" hx-swap-oob="innerHTML">{{ open_order_count ?? 0 }}</span>
   {% endfragment %}
   ```

   **Try it:** place a small market buy. The form clears, the positions table updates, the open-order badge changes, and a toast appears — one round trip, zero client-side state.

   :::{dropdown} Advanced: pushing a live balance signal on fill

   A fill in the full example also pushes the new $MEOW balance through a [[docs/build-apps/streaming-updates/signals|live signal]] so the topbar updates over `/_chirp/live` instead of an OOB twin. That is the declare-once / bind-many signal pattern — out of scope for this slice.

   The framework primitive is `app.emit(name, value, *, audience_key="")`. Lucky Cat wraps it in a small local `emit_signal(...)` helper (in `examples/chirpui/lucky_cat/app.py`, not importable from `chirp`) that resolves the per-session audience key for you:

   ```python
   # Lucky Cat fan-out: a fill emits the new balance to the visitor's session.
   app.emit("balance", new_balance, audience_key=session_key)
   ```

   The OOB set this tutorial reproduces lives in `_fill_fragments()` in that same `app.py`.
   :::{/dropdown}
::::
~~~~

### Heading alternative

~~~~markdown
::::{steps}
### Scaffold (~2 min)

```bash
chirp new trade-slice --shell
cd trade-slice
```

The `--shell` flag scaffolds an `app.py` with [[docs/build-apps/ui-extensions/boosted-navigation|boosted navigation]] (`#main` swaps), CSRF, and the secure middleware stack (Session → CSRF → SecurityHeaders) — the same foundation Lucky Cat builds on. It also scaffolds a layout that extends the [[docs/build-apps/ui-extensions/chirp-ui|ChirpUI app shell]].

Wire the ChirpUI runtime so the app serves `chirpui.css`, the ChirpUI filters, and the ChirpUI contract checks. Add this to the scaffolded `app.py`, after `app = App(config=config)`:

```python
from chirp import use_chirp_ui

use_chirp_ui(app)
```

The scaffold does not call `use_chirp_ui(app)` for you. Skip it and an app whose layout extends a ChirpUI layout serves unstyled chrome and trips the `chirpui_runtime` contract check.

Add a tiny simulated market list (Lucky Cat's real feed lives in `feed.py`; we inline the shape for speed):

```python
# markets.py — DOMAIN (teaching stub; Lucky Cat uses SimFeed)
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Market:
    symbol: str
    display_name: str
    quote: str = "$MEOW"

MARKETS = (
    Market("BTC-$MEOW", "Bitcoin"),
    Market("ETH-$MEOW", "Ethereum"),
    Market("SOL-$MEOW", "Solana"),
)
```

Register it once so every mounted page can depend on `markets_list` from `_context.py`. A `_context.py` provider must export a function named **`context`** that returns a dict; Chirp merges that dict into the cascade context. A function with any other name is ignored.

```python
# pages/_context.py
import markets

def context() -> dict:
    return {"markets_list": markets.MARKETS}
```

### Markets grid — `GET /` as `Page` (~6 min)

[[docs/build-apps/pages-navigation/filesystem-routing|Filesystem routing]] maps `pages/page.py` → `GET /`. Return a **`Page`** when the response should paint the full app shell (topbar + rail + your content block).

**Handler** (`pages/page.py`):

```python
from chirp import Page

def get(markets_list) -> Page:
    return Page(
        "home/page.html",
        "page_content",
        page_block_name="page_root",
        markets=markets_list,
    )
```

The three positional args to `Page` are the teaching contract:

| Argument | Role |
|----------|------|
| `"home/page.html"` | Template path under `pages/` |
| `"page_content"` | Block swapped into the shell on boosted navigation |
| `page_block_name="page_root"` | Outer wrapper id (`#page-root`) the shell selects |

**Template** (`pages/home/page.html`):

```html
{% block page_root %}
<div id="page-root">
{% block page_content %}
<div class="page">
  <header>
    <h1>Markets</h1>
    <p class="muted">Pick a market, then head to Trade to place an order.</p>
  </header>

  <div id="markets-grid" class="markets-grid">
    {% for m in markets %}
    <a class="market-card" href="/markets/{{ m.symbol }}">
      <span class="market-card__sym">{{ m.symbol }}</span>
      <span class="market-card__name">{{ m.display_name }}</span>
    </a>
    {% end %}
  </div>

  <p><a href="/trade">Open trade panel →</a></p>
</div>
{% end %}
</div>
{% end %}
```

Mount pages last in `app.py`:

```python
app.mount_pages("pages")
```

Run `python app.py` and open `http://127.0.0.1:8000/`. You should see a grid inside the ChirpUI shell. Boosted links swap only `#main`; the rail re-renders server-side from the current path.

:::{note}
In the shipping Lucky Cat example, `GET /` is an **alias** for the curated Markets Home lobby (`pages/page.py` and `pages/markets/page.py` share `lobby.lobby_context` so the two routes never drift). The **`Page` return type and `#markets-grid` id** are the same idea — a bounded card grid as your landing surface. See [`pages/_components/market.html`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/_components/market.html) for the production `market_grid` macro.
:::

### Trade room — the order form (~4 min)

Add `pages/trade/page.py` → `GET /trade`. Still a **`Page`**, but now the template owns the form markup the mutation route will re-render.

**Handler** (`pages/trade/page.py`):

```python
import trade_store
from chirp import Page

def get(markets_list) -> Page:
    return Page(
        "trade/page.html",
        "page_content",
        page_block_name="page_root",
        markets=markets_list,
        positions=trade_store.positions(),
        open_order_count=trade_store.open_order_count(),
    )
```

Extract the form body into a **`{% def %}`** so the full-page render and the 422 re-render emit identical markup — Lucky Cat's `order_form_body` in `pages/trade/page.html` is the canonical pattern:

```html
{% def order_form_body(markets=(), form=none, errors=none) %}
{% set f = form ?? {} %}
{% set errs = errors ?? {} %}
<form id="order-form"
      hx-post="{{ url_for('trade.order') }}"
      hx-swap="none"
      hx-disabled-elt="find button">
  {{ csrf_field() }}
  <label>Market
    <select name="symbol">
      {% for m in markets %}
      <option value="{{ m.symbol }}"
        {{ "selected" if m.symbol == (f?["symbol"] ?? "") else "" }}>
        {{ m.symbol }}
      </option>
      {% end %}
    </select>
  </label>
  <label>Size
    <input type="number" name="size" step="any"
           value="{{ f?['size'] ?? '' }}">
    {% if errs?["size"] %}
    <ul class="field-errors">{% for msg in errs["size"] %}<li>{{ msg }}</li>{% end %}</ul>
    {% end %}
  </label>
  <button type="submit">Place order</button>
</form>
{% end %}

{% block page_content %}
<section aria-label="Place order">
  {% block order_form %}
  {{ order_form_body(markets=markets, form=form ?? none, errors=errors ?? none) }}
  {% end %}
</section>
<section aria-label="Positions">
  <h2>Open orders: <span id="open-order-count">{{ open_order_count ?? 0 }}</span></h2>
  <div id="positions">
    {% if positions %}
    <table>...</table>
    {% else %}
    <p class="muted">No positions yet.</p>
    {% end %}
  </div>
</section>
{% end %}
```

Register the mutation route in **`app.py` before `mount_pages`** (Lucky Cat registers all mutations ahead of the filesystem mount so route names resolve cleanly):

```python
@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    ...
```

### Invalid order → `ValidationError` (422 in place) (~4 min)

When validation fails, return **`ValidationError(template, block, …)`**. Chirp responds with **422** and re-renders *only* the named block — field errors and submitted values preserved, no navigation.

```python
from chirp import FormAction, Fragment, Request, ValidationError

_TRADE_TEMPLATE = "trade/page.html"

@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    form = await request.form()
    symbol = (form.get("symbol") or "").strip()
    size_raw = (form.get("size") or "").strip()
    values = {"symbol": symbol, "size": size_raw}

    errors, parsed = trade_store.validate_order(symbol, size_raw)
    if errors:
        return ValidationError(
            _TRADE_TEMPLATE,
            "order_form",
            errors=errors,
            form=values,
            markets=markets.MARKETS,
        )

    # success path — next section
```

**Try it:** submit an empty size or an amount larger than your balance. The form stays put; htmx swaps the `order_form` block; the shell chrome does not reload.

The form uses `hx-swap="none"` because **`ValidationError` targets the block directly** — htmx does not need a primary swap target. That matches Lucky Cat's trade form and avoids inheriting the boosted shell's `#main` target.

:::{tip}
The login flow in [`pages/login/page.py`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/login/page.py) uses the same **`ValidationError` → 422** pattern. If form swaps land in the wrong place inside a boosted shell, add an explicit `hx-select="#order-form"` on the form — see [[docs/build-apps/ui-extensions/app-shell|App Shells]].
:::

### Clean fill → `FormAction` + multi-target OOB (~4 min)

On success, return **`FormAction(redirect, primary_fragment, *oob_fragments)`**:

- **htmx** — primary fragment swaps the form; OOB fragments (`hx-swap-oob` baked in the template) update distant targets in one response.
- **plain POST (no JS)** — **303** redirect to `redirect` (the no-JS floor).

```python
def _toast(message: str) -> Fragment:
    return Fragment("_components/toast_oob.html", "toast", message=message)

@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    ...
    order = trade_store.try_place_order(symbol, parsed["size"], parsed["fill_price"])
    if order is None:
        return ValidationError(...)  # concurrent balance race — same 422 path

    return FormAction(
        "/trade",
        # Primary swap — reset the form (empty values, no errors).
        Fragment(_TRADE_TEMPLATE, "order_form", markets=markets.MARKETS, form={}, errors=None),
        # OOB twins — each bakes its own id + hx-swap-oob in the template.
        Fragment(_TRADE_TEMPLATE, "positions_oob", positions=trade_store.positions()),
        Fragment(_TRADE_TEMPLATE, "open_order_count_oob",
                 open_order_count=trade_store.open_order_count()),
        _toast(f"Filled buy {order.size:g} {order.symbol}."),
    )
```

Add the OOB fragment blocks at the bottom of `trade/page.html` (Lucky Cat keeps them beside the full-page twins):

```html
{% fragment positions_oob %}
<div id="positions" hx-swap-oob="innerHTML">
  {# same table body as the full-page #positions block #}
</div>
{% endfragment %}

{% fragment open_order_count_oob %}
<span id="open-order-count" hx-swap-oob="innerHTML">{{ open_order_count ?? 0 }}</span>
{% endfragment %}
```

**Try it:** place a small market buy. The form clears, the positions table updates, the open-order badge changes, and a toast appears — one round trip, zero client-side state.

:::{dropdown} Advanced: pushing a live balance signal on fill

A fill in the full example also pushes the new $MEOW balance through a [[docs/build-apps/streaming-updates/signals|live signal]] so the topbar updates over `/_chirp/live` instead of an OOB twin. That is the declare-once / bind-many signal pattern — out of scope for this slice.

The framework primitive is `app.emit(name, value, *, audience_key="")`. Lucky Cat wraps it in a small local `emit_signal(...)` helper (in `examples/chirpui/lucky_cat/app.py`, not importable from `chirp`) that resolves the per-session audience key for you:

```python
# Lucky Cat fan-out: a fill emits the new balance to the visitor's session.
app.emit("balance", new_balance, audience_key=session_key)
```

The OOB set this tutorial reproduces lives in `_fill_fragments()` in that same `app.py`.
:::{/dropdown}
::::{/steps}
~~~~

### Portable CommonMark target

~~~~markdown
1. **Scaffold (~2 min)**

   ```bash
   chirp new trade-slice --shell
   cd trade-slice
   ```

   The `--shell` flag scaffolds an `app.py` with [boosted navigation](/docs/build-apps/ui-extensions/boosted-navigation/) (`#main` swaps), CSRF, and the secure middleware stack (Session → CSRF → SecurityHeaders) — the same foundation Lucky Cat builds on. It also scaffolds a layout that extends the [ChirpUI app shell](/docs/build-apps/ui-extensions/chirp-ui/).

   Wire the ChirpUI runtime so the app serves `chirpui.css`, the ChirpUI filters, and the ChirpUI contract checks. Add this to the scaffolded `app.py`, after `app = App(config=config)`:

   ```python
   from chirp import use_chirp_ui

   use_chirp_ui(app)
   ```

   The scaffold does not call `use_chirp_ui(app)` for you. Skip it and an app whose layout extends a ChirpUI layout serves unstyled chrome and trips the `chirpui_runtime` contract check.

   Add a tiny simulated market list (Lucky Cat's real feed lives in `feed.py`; we inline the shape for speed):

   ```python
   # markets.py — DOMAIN (teaching stub; Lucky Cat uses SimFeed)
   from dataclasses import dataclass

   @dataclass(frozen=True, slots=True)
   class Market:
       symbol: str
       display_name: str
       quote: str = "$MEOW"

   MARKETS = (
       Market("BTC-$MEOW", "Bitcoin"),
       Market("ETH-$MEOW", "Ethereum"),
       Market("SOL-$MEOW", "Solana"),
   )
   ```

   Register it once so every mounted page can depend on `markets_list` from `_context.py`. A `_context.py` provider must export a function named **`context`** that returns a dict; Chirp merges that dict into the cascade context. A function with any other name is ignored.

   ```python
   # pages/_context.py
   import markets

   def context() -> dict:
       return {"markets_list": markets.MARKETS}
   ```

2. **Markets grid — `GET /` as `Page` (~6 min)**

   [Filesystem routing](/docs/build-apps/pages-navigation/filesystem-routing/) maps `pages/page.py` → `GET /`. Return a **`Page`** when the response should paint the full app shell (topbar + rail + your content block).

   **Handler** (`pages/page.py`):

   ```python
   from chirp import Page

   def get(markets_list) -> Page:
       return Page(
           "home/page.html",
           "page_content",
           page_block_name="page_root",
           markets=markets_list,
       )
   ```

   The three positional args to `Page` are the teaching contract:

   | Argument | Role |
   |----------|------|
   | `"home/page.html"` | Template path under `pages/` |
   | `"page_content"` | Block swapped into the shell on boosted navigation |
   | `page_block_name="page_root"` | Outer wrapper id (`#page-root`) the shell selects |

   **Template** (`pages/home/page.html`):

   ```html
   {% block page_root %}
   <div id="page-root">
   {% block page_content %}
   <div class="page">
     <header>
       <h1>Markets</h1>
       <p class="muted">Pick a market, then head to Trade to place an order.</p>
     </header>

     <div id="markets-grid" class="markets-grid">
       {% for m in markets %}
       <a class="market-card" href="/markets/{{ m.symbol }}">
         <span class="market-card__sym">{{ m.symbol }}</span>
         <span class="market-card__name">{{ m.display_name }}</span>
       </a>
       {% end %}
     </div>

     <p><a href="/trade">Open trade panel →</a></p>
   </div>
   {% end %}
   </div>
   {% end %}
   ```

   Mount pages last in `app.py`:

   ```python
   app.mount_pages("pages")
   ```

   Run `python app.py` and open `http://127.0.0.1:8000/`. You should see a grid inside the ChirpUI shell. Boosted links swap only `#main`; the rail re-renders server-side from the current path.

   > **Note**
   >
   > In the shipping Lucky Cat example, `GET /` is an **alias** for the curated Markets Home lobby (`pages/page.py` and `pages/markets/page.py` share `lobby.lobby_context` so the two routes never drift). The **`Page` return type and `#markets-grid` id** are the same idea — a bounded card grid as your landing surface. See [`pages/_components/market.html`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/_components/market.html) for the production `market_grid` macro.

3. **Trade room — the order form (~4 min)**

   Add `pages/trade/page.py` → `GET /trade`. Still a **`Page`**, but now the template owns the form markup the mutation route will re-render.

   **Handler** (`pages/trade/page.py`):

   ```python
   import trade_store
   from chirp import Page

   def get(markets_list) -> Page:
       return Page(
           "trade/page.html",
           "page_content",
           page_block_name="page_root",
           markets=markets_list,
           positions=trade_store.positions(),
           open_order_count=trade_store.open_order_count(),
       )
   ```

   Extract the form body into a **`{% def %}`** so the full-page render and the 422 re-render emit identical markup — Lucky Cat's `order_form_body` in `pages/trade/page.html` is the canonical pattern:

   ```html
   {% def order_form_body(markets=(), form=none, errors=none) %}
   {% set f = form ?? {} %}
   {% set errs = errors ?? {} %}
   <form id="order-form"
         hx-post="{{ url_for('trade.order') }}"
         hx-swap="none"
         hx-disabled-elt="find button">
     {{ csrf_field() }}
     <label>Market
       <select name="symbol">
         {% for m in markets %}
         <option value="{{ m.symbol }}"
           {{ "selected" if m.symbol == (f?["symbol"] ?? "") else "" }}>
           {{ m.symbol }}
         </option>
         {% end %}
       </select>
     </label>
     <label>Size
       <input type="number" name="size" step="any"
              value="{{ f?['size'] ?? '' }}">
       {% if errs?["size"] %}
       <ul class="field-errors">{% for msg in errs["size"] %}<li>{{ msg }}</li>{% end %}</ul>
       {% end %}
     </label>
     <button type="submit">Place order</button>
   </form>
   {% end %}

   {% block page_content %}
   <section aria-label="Place order">
     {% block order_form %}
     {{ order_form_body(markets=markets, form=form ?? none, errors=errors ?? none) }}
     {% end %}
   </section>
   <section aria-label="Positions">
     <h2>Open orders: <span id="open-order-count">{{ open_order_count ?? 0 }}</span></h2>
     <div id="positions">
       {% if positions %}
       <table>...</table>
       {% else %}
       <p class="muted">No positions yet.</p>
       {% end %}
     </div>
   </section>
   {% end %}
   ```

   Register the mutation route in **`app.py` before `mount_pages`** (Lucky Cat registers all mutations ahead of the filesystem mount so route names resolve cleanly):

   ```python
   @app.route("/trade/order", methods=["POST"], name="trade.order")
   async def place_order(request: Request):
       ...
   ```

4. **Invalid order → `ValidationError` (422 in place) (~4 min)**

   When validation fails, return **`ValidationError(template, block, …)`**. Chirp responds with **422** and re-renders *only* the named block — field errors and submitted values preserved, no navigation.

   ```python
   from chirp import FormAction, Fragment, Request, ValidationError

   _TRADE_TEMPLATE = "trade/page.html"

   @app.route("/trade/order", methods=["POST"], name="trade.order")
   async def place_order(request: Request):
       form = await request.form()
       symbol = (form.get("symbol") or "").strip()
       size_raw = (form.get("size") or "").strip()
       values = {"symbol": symbol, "size": size_raw}

       errors, parsed = trade_store.validate_order(symbol, size_raw)
       if errors:
           return ValidationError(
               _TRADE_TEMPLATE,
               "order_form",
               errors=errors,
               form=values,
               markets=markets.MARKETS,
           )

       # success path — next section
   ```

   **Try it:** submit an empty size or an amount larger than your balance. The form stays put; htmx swaps the `order_form` block; the shell chrome does not reload.

   The form uses `hx-swap="none"` because **`ValidationError` targets the block directly** — htmx does not need a primary swap target. That matches Lucky Cat's trade form and avoids inheriting the boosted shell's `#main` target.

   > **Tip**
   >
   > The login flow in [`pages/login/page.py`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/login/page.py) uses the same **`ValidationError` → 422** pattern. If form swaps land in the wrong place inside a boosted shell, add an explicit `hx-select="#order-form"` on the form — see [App Shells](/docs/build-apps/ui-extensions/app-shell/).

5. **Clean fill → `FormAction` + multi-target OOB (~4 min)**

   On success, return **`FormAction(redirect, primary_fragment, *oob_fragments)`**:

   - **htmx** — primary fragment swaps the form; OOB fragments (`hx-swap-oob` baked in the template) update distant targets in one response.
   - **plain POST (no JS)** — **303** redirect to `redirect` (the no-JS floor).

   ```python
   def _toast(message: str) -> Fragment:
       return Fragment("_components/toast_oob.html", "toast", message=message)

   @app.route("/trade/order", methods=["POST"], name="trade.order")
   async def place_order(request: Request):
       ...
       order = trade_store.try_place_order(symbol, parsed["size"], parsed["fill_price"])
       if order is None:
           return ValidationError(...)  # concurrent balance race — same 422 path

       return FormAction(
           "/trade",
           # Primary swap — reset the form (empty values, no errors).
           Fragment(_TRADE_TEMPLATE, "order_form", markets=markets.MARKETS, form={}, errors=None),
           # OOB twins — each bakes its own id + hx-swap-oob in the template.
           Fragment(_TRADE_TEMPLATE, "positions_oob", positions=trade_store.positions()),
           Fragment(_TRADE_TEMPLATE, "open_order_count_oob",
                    open_order_count=trade_store.open_order_count()),
           _toast(f"Filled buy {order.size:g} {order.symbol}."),
       )
   ```

   Add the OOB fragment blocks at the bottom of `trade/page.html` (Lucky Cat keeps them beside the full-page twins):

   ```html
   {% fragment positions_oob %}
   <div id="positions" hx-swap-oob="innerHTML">
     {# same table body as the full-page #positions block #}
   </div>
   {% endfragment %}

   {% fragment open_order_count_oob %}
   <span id="open-order-count" hx-swap-oob="innerHTML">{{ open_order_count ?? 0 }}</span>
   {% endfragment %}
   ```

   **Try it:** place a small market buy. The form clears, the positions table updates, the open-order badge changes, and a toast appears — one round trip, zero client-side state.

   **Advanced: pushing a live balance signal on fill**

   A fill in the full example also pushes the new $MEOW balance through a [live signal](/docs/build-apps/streaming-updates/signals/) so the topbar updates over `/_chirp/live` instead of an OOB twin. That is the declare-once / bind-many signal pattern — out of scope for this slice.

   The framework primitive is `app.emit(name, value, *, audience_key="")`. Lucky Cat wraps it in a small local `emit_signal(...)` helper (in `examples/chirpui/lucky_cat/app.py`, not importable from `chirp`) that resolves the per-session audience key for you:

   ```python
   # Lucky Cat fan-out: a fill emits the new balance to the visitor's session.
   app.emit("balance", new_balance, audience_key=session_key)
   ```

   The OOB set this tutorial reproduces lives in `_fill_fragments()` in that same `app.py`.
~~~~

**Open reader disagreement.** The first bullet merges into the preceding paragraph in Patitas. Keep the nested list intact.

### Alternative portable target with numbered headings

Both readers agreed on this separate target. The outline gains a heading per step. The surrounding document must supply an appropriate heading level.

~~~~markdown
### 1. Scaffold (~2 min)

```bash
chirp new trade-slice --shell
cd trade-slice
```

The `--shell` flag scaffolds an `app.py` with [boosted navigation](/docs/build-apps/ui-extensions/boosted-navigation/) (`#main` swaps), CSRF, and the secure middleware stack (Session → CSRF → SecurityHeaders) — the same foundation Lucky Cat builds on. It also scaffolds a layout that extends the [ChirpUI app shell](/docs/build-apps/ui-extensions/chirp-ui/).

Wire the ChirpUI runtime so the app serves `chirpui.css`, the ChirpUI filters, and the ChirpUI contract checks. Add this to the scaffolded `app.py`, after `app = App(config=config)`:

```python
from chirp import use_chirp_ui

use_chirp_ui(app)
```

The scaffold does not call `use_chirp_ui(app)` for you. Skip it and an app whose layout extends a ChirpUI layout serves unstyled chrome and trips the `chirpui_runtime` contract check.

Add a tiny simulated market list (Lucky Cat's real feed lives in `feed.py`; we inline the shape for speed):

```python
# markets.py — DOMAIN (teaching stub; Lucky Cat uses SimFeed)
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Market:
    symbol: str
    display_name: str
    quote: str = "$MEOW"

MARKETS = (
    Market("BTC-$MEOW", "Bitcoin"),
    Market("ETH-$MEOW", "Ethereum"),
    Market("SOL-$MEOW", "Solana"),
)
```

Register it once so every mounted page can depend on `markets_list` from `_context.py`. A `_context.py` provider must export a function named **`context`** that returns a dict; Chirp merges that dict into the cascade context. A function with any other name is ignored.

```python
# pages/_context.py
import markets

def context() -> dict:
    return {"markets_list": markets.MARKETS}
```

### 2. Markets grid — `GET /` as `Page` (~6 min)

[Filesystem routing](/docs/build-apps/pages-navigation/filesystem-routing/) maps `pages/page.py` → `GET /`. Return a **`Page`** when the response should paint the full app shell (topbar + rail + your content block).

**Handler** (`pages/page.py`):

```python
from chirp import Page

def get(markets_list) -> Page:
    return Page(
        "home/page.html",
        "page_content",
        page_block_name="page_root",
        markets=markets_list,
    )
```

The three positional args to `Page` are the teaching contract:

| Argument | Role |
|----------|------|
| `"home/page.html"` | Template path under `pages/` |
| `"page_content"` | Block swapped into the shell on boosted navigation |
| `page_block_name="page_root"` | Outer wrapper id (`#page-root`) the shell selects |

**Template** (`pages/home/page.html`):

```html
{% block page_root %}
<div id="page-root">
{% block page_content %}
<div class="page">
  <header>
    <h1>Markets</h1>
    <p class="muted">Pick a market, then head to Trade to place an order.</p>
  </header>

  <div id="markets-grid" class="markets-grid">
    {% for m in markets %}
    <a class="market-card" href="/markets/{{ m.symbol }}">
      <span class="market-card__sym">{{ m.symbol }}</span>
      <span class="market-card__name">{{ m.display_name }}</span>
    </a>
    {% end %}
  </div>

  <p><a href="/trade">Open trade panel →</a></p>
</div>
{% end %}
</div>
{% end %}
```

Mount pages last in `app.py`:

```python
app.mount_pages("pages")
```

Run `python app.py` and open `http://127.0.0.1:8000/`. You should see a grid inside the ChirpUI shell. Boosted links swap only `#main`; the rail re-renders server-side from the current path.

> **Note**
>
> In the shipping Lucky Cat example, `GET /` is an **alias** for the curated Markets Home lobby (`pages/page.py` and `pages/markets/page.py` share `lobby.lobby_context` so the two routes never drift). The **`Page` return type and `#markets-grid` id** are the same idea — a bounded card grid as your landing surface. See [`pages/_components/market.html`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/_components/market.html) for the production `market_grid` macro.

### 3. Trade room — the order form (~4 min)

Add `pages/trade/page.py` → `GET /trade`. Still a **`Page`**, but now the template owns the form markup the mutation route will re-render.

**Handler** (`pages/trade/page.py`):

```python
import trade_store
from chirp import Page

def get(markets_list) -> Page:
    return Page(
        "trade/page.html",
        "page_content",
        page_block_name="page_root",
        markets=markets_list,
        positions=trade_store.positions(),
        open_order_count=trade_store.open_order_count(),
    )
```

Extract the form body into a **`{% def %}`** so the full-page render and the 422 re-render emit identical markup — Lucky Cat's `order_form_body` in `pages/trade/page.html` is the canonical pattern:

```html
{% def order_form_body(markets=(), form=none, errors=none) %}
{% set f = form ?? {} %}
{% set errs = errors ?? {} %}
<form id="order-form"
      hx-post="{{ url_for('trade.order') }}"
      hx-swap="none"
      hx-disabled-elt="find button">
  {{ csrf_field() }}
  <label>Market
    <select name="symbol">
      {% for m in markets %}
      <option value="{{ m.symbol }}"
        {{ "selected" if m.symbol == (f?["symbol"] ?? "") else "" }}>
        {{ m.symbol }}
      </option>
      {% end %}
    </select>
  </label>
  <label>Size
    <input type="number" name="size" step="any"
           value="{{ f?['size'] ?? '' }}">
    {% if errs?["size"] %}
    <ul class="field-errors">{% for msg in errs["size"] %}<li>{{ msg }}</li>{% end %}</ul>
    {% end %}
  </label>
  <button type="submit">Place order</button>
</form>
{% end %}

{% block page_content %}
<section aria-label="Place order">
  {% block order_form %}
  {{ order_form_body(markets=markets, form=form ?? none, errors=errors ?? none) }}
  {% end %}
</section>
<section aria-label="Positions">
  <h2>Open orders: <span id="open-order-count">{{ open_order_count ?? 0 }}</span></h2>
  <div id="positions">
    {% if positions %}
    <table>...</table>
    {% else %}
    <p class="muted">No positions yet.</p>
    {% end %}
  </div>
</section>
{% end %}
```

Register the mutation route in **`app.py` before `mount_pages`** (Lucky Cat registers all mutations ahead of the filesystem mount so route names resolve cleanly):

```python
@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    ...
```

### 4. Invalid order → `ValidationError` (422 in place) (~4 min)

When validation fails, return **`ValidationError(template, block, …)`**. Chirp responds with **422** and re-renders *only* the named block — field errors and submitted values preserved, no navigation.

```python
from chirp import FormAction, Fragment, Request, ValidationError

_TRADE_TEMPLATE = "trade/page.html"

@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    form = await request.form()
    symbol = (form.get("symbol") or "").strip()
    size_raw = (form.get("size") or "").strip()
    values = {"symbol": symbol, "size": size_raw}

    errors, parsed = trade_store.validate_order(symbol, size_raw)
    if errors:
        return ValidationError(
            _TRADE_TEMPLATE,
            "order_form",
            errors=errors,
            form=values,
            markets=markets.MARKETS,
        )

    # success path — next section
```

**Try it:** submit an empty size or an amount larger than your balance. The form stays put; htmx swaps the `order_form` block; the shell chrome does not reload.

The form uses `hx-swap="none"` because **`ValidationError` targets the block directly** — htmx does not need a primary swap target. That matches Lucky Cat's trade form and avoids inheriting the boosted shell's `#main` target.

> **Tip**
>
> The login flow in [`pages/login/page.py`](https://github.com/lbliii/chirp/blob/main/examples/chirpui/lucky_cat/pages/login/page.py) uses the same **`ValidationError` → 422** pattern. If form swaps land in the wrong place inside a boosted shell, add an explicit `hx-select="#order-form"` on the form — see [App Shells](/docs/build-apps/ui-extensions/app-shell/).

### 5. Clean fill → `FormAction` + multi-target OOB (~4 min)

On success, return **`FormAction(redirect, primary_fragment, *oob_fragments)`**:

- **htmx** — primary fragment swaps the form; OOB fragments (`hx-swap-oob` baked in the template) update distant targets in one response.
- **plain POST (no JS)** — **303** redirect to `redirect` (the no-JS floor).

```python
def _toast(message: str) -> Fragment:
    return Fragment("_components/toast_oob.html", "toast", message=message)

@app.route("/trade/order", methods=["POST"], name="trade.order")
async def place_order(request: Request):
    ...
    order = trade_store.try_place_order(symbol, parsed["size"], parsed["fill_price"])
    if order is None:
        return ValidationError(...)  # concurrent balance race — same 422 path

    return FormAction(
        "/trade",
        # Primary swap — reset the form (empty values, no errors).
        Fragment(_TRADE_TEMPLATE, "order_form", markets=markets.MARKETS, form={}, errors=None),
        # OOB twins — each bakes its own id + hx-swap-oob in the template.
        Fragment(_TRADE_TEMPLATE, "positions_oob", positions=trade_store.positions()),
        Fragment(_TRADE_TEMPLATE, "open_order_count_oob",
                 open_order_count=trade_store.open_order_count()),
        _toast(f"Filled buy {order.size:g} {order.symbol}."),
    )
```

Add the OOB fragment blocks at the bottom of `trade/page.html` (Lucky Cat keeps them beside the full-page twins):

```html
{% fragment positions_oob %}
<div id="positions" hx-swap-oob="innerHTML">
  {# same table body as the full-page #positions block #}
</div>
{% endfragment %}

{% fragment open_order_count_oob %}
<span id="open-order-count" hx-swap-oob="innerHTML">{{ open_order_count ?? 0 }}</span>
{% endfragment %}
```

**Try it:** place a small market buy. The form clears, the positions table updates, the open-order badge changes, and a toast appears — one round trip, zero client-side state.

**Advanced: pushing a live balance signal on fill**

A fill in the full example also pushes the new $MEOW balance through a [live signal](/docs/build-apps/streaming-updates/signals/) so the topbar updates over `/_chirp/live` instead of an OOB twin. That is the declare-once / bind-many signal pattern — out of scope for this slice.

The framework primitive is `app.emit(name, value, *, audience_key="")`. Lucky Cat wraps it in a small local `emit_signal(...)` helper (in `examples/chirpui/lucky_cat/app.py`, not importable from `chirp`) that resolves the per-session audience key for you:

```python
# Lucky Cat fan-out: a fill emits the new balance to the visitor's session.
app.emit("balance", new_balance, audience_key=session_key)
```

The OOB set this tutorial reproduces lives in `_fill_fragments()` in that same `app.py`.
~~~~

## Reader check · Missing first bullet

Constructed · Reduced from Lucky Cat step 5

**Hold numbered steps** · Both readers receive the same input. Patitas absorbs the first bullet into the step label.

[Paired fixture](../tests/fixtures/compact/nested.json)

### Review baseline

~~~~markdown
1. Step

   - first
   - second
~~~~

### Portable CommonMark target

~~~~markdown
1. Step

   - first
   - second
~~~~

**Open reader disagreement.** The first bullet merges into the preceding paragraph in Patitas. Keep the nested list intact.

### Patitas strict

~~~~markdown
<ol>
<li>
<p>Step
first</p>
<ul>
<li>second</li>
</ul>
</li>
</ol>
~~~~

### markdown-it-py CommonMark

~~~~markdown
<ol>
<li>
<p>Step</p>
<ul>
<li>first</li>
<li>second</li>
</ul>
</li>
</ol>
~~~~

## Chirp · SQL migrations

chirp/site/content/docs/build-apps/forms-data/database.md L288–327

**Compare headings** · The transaction warning follows all three steps. Reindenting every code line buys little.

[Paired fixture](../tests/fixtures/compact/migrations.json)

### Original

~~~~markdown
::::{steps}
:::{step} Create numbered `.sql` files
Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

```sql
-- migrations/001_create_users.sql
CREATE TABLE users (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
```
:::{/step}
:::{step} Point the app at the directory
Pending migrations run automatically on startup, oldest first.

```python
app = App(db="sqlite:///app.db", migrations="migrations/")
```

Or run them yourself from a script with `migrate()`:

```python
from chirp.data import Database, migrate

db = Database("sqlite:///app.db")
await db.connect()
result = await migrate(db, "migrations/")
print(result.summary)
# "Applied 2 migration(s): 001_create_users, 002_add_email_index"
```
:::{/step}
:::{step} Let Chirp track what ran
Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.
:::{/step}
::::{/steps}

:::{warning}
Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.
:::
~~~~

### Numbered steps

~~~~markdown
::::{steps}
1. Create numbered `.sql` files

   Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

   ```sql
   -- migrations/001_create_users.sql
   CREATE TABLE users (
       id    INTEGER PRIMARY KEY AUTOINCREMENT,
       name  TEXT NOT NULL,
       email TEXT NOT NULL UNIQUE
   )
   ```

2. Point the app at the directory

   Pending migrations run automatically on startup, oldest first.

   ```python
   app = App(db="sqlite:///app.db", migrations="migrations/")
   ```

   Or run them yourself from a script with `migrate()`:

   ```python
   from chirp.data import Database, migrate

   db = Database("sqlite:///app.db")
   await db.connect()
   result = await migrate(db, "migrations/")
   print(result.summary)
   # "Applied 2 migration(s): 001_create_users, 002_add_email_index"
   ```

3. Let Chirp track what ran

   Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.
::::

:::{warning}
Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.
:::
~~~~

### Heading alternative

~~~~markdown
::::{steps}
### Create numbered `.sql` files

Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

```sql
-- migrations/001_create_users.sql
CREATE TABLE users (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
```

### Point the app at the directory

Pending migrations run automatically on startup, oldest first.

```python
app = App(db="sqlite:///app.db", migrations="migrations/")
```

Or run them yourself from a script with `migrate()`:

```python
from chirp.data import Database, migrate

db = Database("sqlite:///app.db")
await db.connect()
result = await migrate(db, "migrations/")
print(result.summary)
# "Applied 2 migration(s): 001_create_users, 002_add_email_index"
```

### Let Chirp track what ran

Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.
::::{/steps}

:::{warning}
Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.
:::
~~~~

### Portable CommonMark target

~~~~markdown
1. **Create numbered `.sql` files**

   Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

   ```sql
   -- migrations/001_create_users.sql
   CREATE TABLE users (
       id    INTEGER PRIMARY KEY AUTOINCREMENT,
       name  TEXT NOT NULL,
       email TEXT NOT NULL UNIQUE
   )
   ```

2. **Point the app at the directory**

   Pending migrations run automatically on startup, oldest first.

   ```python
   app = App(db="sqlite:///app.db", migrations="migrations/")
   ```

   Or run them yourself from a script with `migrate()`:

   ```python
   from chirp.data import Database, migrate

   db = Database("sqlite:///app.db")
   await db.connect()
   result = await migrate(db, "migrations/")
   print(result.summary)
   # "Applied 2 migration(s): 001_create_users, 002_add_email_index"
   ```

3. **Let Chirp track what ran**

   Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.

> **Warning**
>
> Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.
~~~~

### Alternative portable target with numbered headings

Both readers agreed on this separate target. The outline gains a heading per step. The surrounding document must supply an appropriate heading level.

~~~~markdown
### 1. Create numbered `.sql` files

Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

```sql
-- migrations/001_create_users.sql
CREATE TABLE users (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
```

### 2. Point the app at the directory

Pending migrations run automatically on startup, oldest first.

```python
app = App(db="sqlite:///app.db", migrations="migrations/")
```

Or run them yourself from a script with `migrate()`:

```python
from chirp.data import Database, migrate

db = Database("sqlite:///app.db")
await db.connect()
result = await migrate(db, "migrations/")
print(result.summary)
# "Applied 2 migration(s): 001_create_users, 002_add_email_index"
```

### 3. Let Chirp track what ran

Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.

> **Warning**
>
> Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.
~~~~

## Review · Moving a warning

Derived from chirp/site/content/docs/build-apps/forms-data/database.md L288–327

**Stress test** · Derived from the migration page. The warning starts inside step 1.

[Paired fixture](../tests/fixtures/compact/scope.json)

### Review baseline

~~~~markdown
::::{steps}
:::{step} Create numbered `.sql` files
Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

```sql
-- migrations/001_create_users.sql
CREATE TABLE users (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
```

:::{warning}
Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.
:::
:::{/step}
:::{step} Point the app at the directory
Pending migrations run automatically on startup, oldest first.

```python
app = App(db="sqlite:///app.db", migrations="migrations/")
```

Or run them yourself from a script with `migrate()`:

```python
from chirp.data import Database, migrate

db = Database("sqlite:///app.db")
await db.connect()
result = await migrate(db, "migrations/")
print(result.summary)
# "Applied 2 migration(s): 001_create_users, 002_add_email_index"
```
:::{/step}
:::{step} Let Chirp track what ran
Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.
:::{/step}
::::{/steps}
~~~~

### Numbered steps

~~~~markdown
::::{steps}
1. Create numbered `.sql` files

   Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

   ```sql
   -- migrations/001_create_users.sql
   CREATE TABLE users (
       id    INTEGER PRIMARY KEY AUTOINCREMENT,
       name  TEXT NOT NULL,
       email TEXT NOT NULL UNIQUE
   )
   ```

   :::{warning}
   Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.
   :::

2. Point the app at the directory

   Pending migrations run automatically on startup, oldest first.

   ```python
   app = App(db="sqlite:///app.db", migrations="migrations/")
   ```

   Or run them yourself from a script with `migrate()`:

   ```python
   from chirp.data import Database, migrate

   db = Database("sqlite:///app.db")
   await db.connect()
   result = await migrate(db, "migrations/")
   print(result.summary)
   # "Applied 2 migration(s): 001_create_users, 002_add_email_index"
   ```

3. Let Chirp track what ran

   Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.
::::
~~~~

### Heading alternative

~~~~markdown
::::{steps}
### Create numbered `.sql` files

Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

```sql
-- migrations/001_create_users.sql
CREATE TABLE users (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
```

:::{warning}
Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.
:::

### Point the app at the directory

Pending migrations run automatically on startup, oldest first.

```python
app = App(db="sqlite:///app.db", migrations="migrations/")
```

Or run them yourself from a script with `migrate()`:

```python
from chirp.data import Database, migrate

db = Database("sqlite:///app.db")
await db.connect()
result = await migrate(db, "migrations/")
print(result.summary)
# "Applied 2 migration(s): 001_create_users, 002_add_email_index"
```

### Let Chirp track what ran

Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.
::::{/steps}
~~~~

### Portable CommonMark target

~~~~markdown
1. **Create numbered `.sql` files**

   Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

   ```sql
   -- migrations/001_create_users.sql
   CREATE TABLE users (
       id    INTEGER PRIMARY KEY AUTOINCREMENT,
       name  TEXT NOT NULL,
       email TEXT NOT NULL UNIQUE
   )
   ```

   > **Warning**
   >
   > Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.

2. **Point the app at the directory**

   Pending migrations run automatically on startup, oldest first.

   ```python
   app = App(db="sqlite:///app.db", migrations="migrations/")
   ```

   Or run them yourself from a script with `migrate()`:

   ```python
   from chirp.data import Database, migrate

   db = Database("sqlite:///app.db")
   await db.connect()
   result = await migrate(db, "migrations/")
   print(result.summary)
   # "Applied 2 migration(s): 001_create_users, 002_add_email_index"
   ```

3. **Let Chirp track what ran**

   Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.
~~~~

### Alternative portable target with numbered headings

Both readers agreed on this separate target. The outline gains a heading per step. The surrounding document must supply an appropriate heading level.

~~~~markdown
### 1. Create numbered `.sql` files

Name files `NNN_description.sql`, where `NNN` is a zero-padded version number. Each file is plain SQL run as a single statement.

```sql
-- migrations/001_create_users.sql
CREATE TABLE users (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
```

> **Warning**
>
> Do not write `BEGIN`, `COMMIT`, or `ROLLBACK` in a migration file. Chirp wraps each migration in its own transaction and owns the boundary; a manual statement breaks that contract.

### 2. Point the app at the directory

Pending migrations run automatically on startup, oldest first.

```python
app = App(db="sqlite:///app.db", migrations="migrations/")
```

Or run them yourself from a script with `migrate()`:

```python
from chirp.data import Database, migrate

db = Database("sqlite:///app.db")
await db.connect()
result = await migrate(db, "migrations/")
print(result.summary)
# "Applied 2 migration(s): 001_create_users, 002_add_email_index"
```

### 3. Let Chirp track what ran

Applied migrations are recorded in a `_chirp_migrations` table. Each migration runs in its own transaction — if one fails, it rolls back without affecting the migrations before it. Running `migrate()` again only applies new files, so it is safe to call on every startup.
~~~~

## Chirp · Two ways to start

chirp/site/content/docs/get-started/quickstart.md L33–63

**Try with care** · Only peer headings split panels. The Python and shell blocks stay intact.

[Paired fixture](../tests/fixtures/compact/scaffold.json)

### Original

~~~~markdown
:::{tab-set}
:::{tab-item} Scaffold (chirp new)
```bash
chirp new myapp
cd myapp
python app.py
```

The scaffold ships with auth, sessions, CSRF, and security headers already wired.
Log in with `admin` / `password` and open `http://127.0.0.1:8000/dashboard`.
:::{/tab-item}

:::{tab-item} By hand
Create a file called `app.py`:

```python
from chirp import App

app = App()

@app.route("/")
def index():
    return "Hello, World!"

app.run()
```

Run it with `python app.py` and open `http://127.0.0.1:8000`. A handler returns
a value; a plain string becomes an HTML response.
:::{/tab-item}
:::{/tab-set}
~~~~

### Proposal

~~~~markdown
:::{tabs}
### Scaffold (chirp new)

```bash
chirp new myapp
cd myapp
python app.py
```

The scaffold ships with auth, sessions, CSRF, and security headers already wired.
Log in with `admin` / `password` and open `http://127.0.0.1:8000/dashboard`.

### By hand

Create a file called `app.py`:

```python
from chirp import App

app = App()

@app.route("/")
def index():
    return "Hello, World!"

app.run()
```

Run it with `python app.py` and open `http://127.0.0.1:8000`. A handler returns
a value; a plain string becomes an HTML response.
:::
~~~~

### Portable CommonMark target

~~~~markdown
**Scaffold (chirp new)**

```bash
chirp new myapp
cd myapp
python app.py
```

The scaffold ships with auth, sessions, CSRF, and security headers already wired.
Log in with `admin` / `password` and open `http://127.0.0.1:8000/dashboard`.

**By hand**

Create a file called `app.py`:

```python
from chirp import App

app = App()

@app.route("/")
def index():
    return "Hello, World!"

app.run()
```

Run it with `python app.py` and open `http://127.0.0.1:8000`. A handler returns
a value; a plain string becomes an HTML response.
~~~~

## Chirp · Synced installers

chirp/site/content/docs/get-started/installation.md L32–49

**Keep as written** · Fence titles already name the tabs. Keep the install sync group.

[Paired fixture](../tests/fixtures/compact/install.json)

### Original

~~~~markdown
::::{code-tabs}
:sync: install

```bash title="uv"
uv add bengal-chirp
```

```bash title="pip"
pip install bengal-chirp
```

```bash title="From source"
git clone https://github.com/lbliii/chirp.git
cd chirp
uv sync --group dev
```

::::
~~~~

### Portable CommonMark target

~~~~markdown
**uv**

```bash title="uv"
uv add bengal-chirp
```

**pip**

```bash title="pip"
pip install bengal-chirp
```

**From source**

```bash title="From source"
git clone https://github.com/lbliii/chirp.git
cd chirp
uv sync --group dev
```
~~~~

## Furatena · Paths through the docs

furatena/content/furatena/docs/_index.md L41–75

**Try first** · One sentence per body. Richer bodies stay explicit.

[Paired fixture](../tests/fixtures/compact/routes.json)

### Original

~~~~markdown
:::{cards}
:columns: 2
:gap: medium

:::{card} Adopt
:icon: book-open
:link: /docs/get-started/
Install Furatena, edit your first page, and choose a starter path.
:::{/card}

:::{card} Author
:icon: pencil
:link: /docs/authoring/
Write technical content, compose collections, and apply the existing theme system.
:::{/card}

:::{card} Publish
:icon: rocket
:link: /docs/operations/
Freeze, export, validate, and deploy browser and machine-readable artifacts.
:::{/card}

:::{card} Operate
:icon: check-circle
:link: /docs/operations/serve-and-author/
Run local authoring, CI quality gates, telemetry, and recovery.
:::{/card}

:::{card} Integrate
:icon: code
:link: /docs/operations/consume-agent-outputs/
Use agent artifacts, retrieval, MCP, catalog contracts, and platform reference.
:::{/card}

:::{/cards}
~~~~

### Proposal

~~~~markdown
:::{cards}
:columns: 2
:gap: medium

- [Adopt](/docs/get-started/) {icon=book-open}
  Install Furatena, edit your first page, and choose a starter path.

- [Author](/docs/authoring/) {icon=pencil}
  Write technical content, compose collections, and apply the existing theme system.

- [Publish](/docs/operations/) {icon=rocket}
  Freeze, export, validate, and deploy browser and machine-readable artifacts.

- [Operate](/docs/operations/serve-and-author/) {icon=check-circle}
  Run local authoring, CI quality gates, telemetry, and recovery.

- [Integrate](/docs/operations/consume-agent-outputs/) {icon=code}
  Use agent artifacts, retrieval, MCP, catalog contracts, and platform reference.
:::
~~~~

### Portable CommonMark target

~~~~markdown
- [Adopt](/docs/get-started/)
  Install Furatena, edit your first page, and choose a starter path.

- [Author](/docs/authoring/)
  Write technical content, compose collections, and apply the existing theme system.

- [Publish](/docs/operations/)
  Freeze, export, validate, and deploy browser and machine-readable artifacts.

- [Operate](/docs/operations/serve-and-author/)
  Run local authoring, CI quality gates, telemetry, and recovery.

- [Integrate](/docs/operations/consume-agent-outputs/)
  Use agent artifacts, retrieval, MCP, catalog contracts, and platform reference.
~~~~

## Furatena · PDF tabs and disclosure

furatena/content/furatena/proof/pdf-stress.md L181–196

**Try with care** · The proof rule applies to both channels. Close the tabs before the disclosure.

[Paired fixture](../tests/fixtures/compact/pdf.json)

### Original

~~~~markdown
:::::{tabs}
::::{tab} Browser head

Chromium prints the hosted semantic page with tags and an outline enabled.

::::{/tab}
::::{tab} Native head

The native page, collection, and site scopes are generated from the same catalog.

::::{/tab}
:::::{/tabs}

:::{dropdown} Inspect the proof rule
Every PDF, every raster page, and the verifier report are uploaded together.
:::
~~~~

### Proposal

~~~~markdown
:::{tabs}
### Browser head

Chromium prints the hosted semantic page with tags and an outline enabled.

### Native head

The native page, collection, and site scopes are generated from the same catalog.
:::

:::{dropdown} Inspect the proof rule
Every PDF, every raster page, and the verifier report are uploaded together.
:::
~~~~

### Portable CommonMark target

~~~~markdown
**Browser head**

Chromium prints the hosted semantic page with tags and an outline enabled.

**Native head**

The native page, collection, and site scopes are generated from the same catalog.

**Inspect the proof rule**

Every PDF, every raster page, and the verifier report are uploaded together.
~~~~

## Pounce · Replacing Uvicorn

pounce/site/content/docs/tutorials/migrate-from-uvicorn.md L96–125

**Compare headings** · The before and after commands share step 2. The shell comments are literal.

[Paired fixture](../tests/fixtures/compact/pounce.json)

### Original

~~~~markdown
:::{steps}
:::{step} Install Pounce

```bash
uv add bengal-pounce
```

:::{/step}
:::{step} Replace the run command

```bash
# Before
uvicorn myapp:app --host 0.0.0.0 --workers 4

# After
pounce serve --app myapp:app --host 0.0.0.0 --workers 4
```

:::{/step}
:::{step} Update Dockerfile / systemd

Update deployment configs if applicable.

:::{/step}
:::{step} Test your application

Pounce serves standard ASGI, so any compliant app works without code changes.

:::{/step}
:::{/steps}
~~~~

### Numbered steps

~~~~markdown
::::{steps}
1. Install Pounce

   ```bash
   uv add bengal-pounce
   ```

2. Replace the run command

   ```bash
   # Before
   uvicorn myapp:app --host 0.0.0.0 --workers 4

   # After
   pounce serve --app myapp:app --host 0.0.0.0 --workers 4
   ```

3. Update Dockerfile / systemd

   Update deployment configs if applicable.

4. Test your application

   Pounce serves standard ASGI, so any compliant app works without code changes.
::::
~~~~

### Heading alternative

~~~~markdown
::::{steps}
### Install Pounce

```bash
uv add bengal-pounce
```

### Replace the run command

```bash
# Before
uvicorn myapp:app --host 0.0.0.0 --workers 4

# After
pounce serve --app myapp:app --host 0.0.0.0 --workers 4
```

### Update Dockerfile / systemd

Update deployment configs if applicable.

### Test your application

Pounce serves standard ASGI, so any compliant app works without code changes.
::::{/steps}
~~~~

### Portable CommonMark target

~~~~markdown
1. **Install Pounce**

   ```bash
   uv add bengal-pounce
   ```

2. **Replace the run command**

   ```bash
   # Before
   uvicorn myapp:app --host 0.0.0.0 --workers 4

   # After
   pounce serve --app myapp:app --host 0.0.0.0 --workers 4
   ```

3. **Update Dockerfile / systemd**

   Update deployment configs if applicable.

4. **Test your application**

   Pounce serves standard ASGI, so any compliant app works without code changes.
~~~~

### Alternative portable target with numbered headings

Both readers agreed on this separate target. The outline gains a heading per step. The surrounding document must supply an appropriate heading level.

~~~~markdown
### 1. Install Pounce

```bash
uv add bengal-pounce
```

### 2. Replace the run command

```bash
# Before
uvicorn myapp:app --host 0.0.0.0 --workers 4

# After
pounce serve --app myapp:app --host 0.0.0.0 --workers 4
```

### 3. Update Dockerfile / systemd

Update deployment configs if applicable.

### 4. Test your application

Pounce serves standard ASGI, so any compliant app works without code changes.
~~~~

## Furatena · Evidence without links

furatena/content/furatena/proof/pdf-stress.md L200–211

**Keep explicit** · Neither card has a destination. Do not invent a link or an empty URL.

[Paired fixture](../tests/fixtures/compact/no-link.json)

### Original

~~~~markdown
:::{cards}
:::{card} Structural evidence

Metadata, outlines, annotations, tags, extracted text, and structure-tree diagnostics.

:::{/card}
:::{card} Visual evidence

Raster metrics for backgrounds, low-contrast pages, clipping, and blank final sheets.

:::{/card}
:::{/cards}
~~~~

### Portable CommonMark target

~~~~markdown
- **Structural evidence**
  Metadata, outlines, annotations, tags, extracted text, and structure-tree diagnostics.

- **Visual evidence**
  Raster metrics for backgrounds, low-contrast pages, clipping, and blank final sheets.
~~~~

## Furatena · Tabs inside a code sample

furatena/content/furatena/docs/reference/components.md L106–115

**Keep literal** · The outer Markdown fence makes every inner directive part of the example.

[Paired fixture](../tests/fixtures/compact/literal.json)

### Original

~~~~markdown
```markdown
::::{tabs}
:::{tab} Live preview
Run `fura serve --author` to inspect edits as you make them.
:::{/tab}
:::{tab} Static export
Run `fura freeze`, then `fura export` to see what readers receive.
:::{/tab}
::::{/tabs}
```
~~~~

### Portable CommonMark target

~~~~markdown
```markdown
::::{tabs}
:::{tab} Live preview
Run `fura serve --author` to inspect edits as you make them.
:::{/tab}
:::{tab} Static export
Run `fura freeze`, then `fura export` to see what readers receive.
:::{/tab}
::::{/tabs}
```
~~~~

## Furatena · Nested lists and callouts

furatena/content/furatena/proof/pdf-stress.md L148–165

**Keep as written** · The warning and tip are peers of the full list. Neither belongs to item 3.

[Paired fixture](../tests/fixtures/compact/callouts.json)

### Original

~~~~markdown
1. Generate every head from the same catalog fixture.
2. Preserve nested meaning.
   - Inspect structure, not only extracted text.
   - Rasterize every page, not only the cover.
     - Flag dark backgrounds.
     - Flag low-ink text-bearing pages.
     - Flag content touching the page edge.
3. Keep all evidence together as one workflow artifact.

:::{warning}
The protected canary must never appear in public browser, page, collection, or site PDF
artifacts. A verifier that only checks the happy-path sentinel is incomplete.
:::

:::{tip}
The proof report is machine-readable JSON, while the short Markdown table is optimized for
pull-request review.
:::
~~~~

### Portable CommonMark target

~~~~markdown
1. Generate every head from the same catalog fixture.
2. Preserve nested meaning.
   - Inspect structure, not only extracted text.
   - Rasterize every page, not only the cover.
     - Flag dark backgrounds.
     - Flag low-ink text-bearing pages.
     - Flag content touching the page edge.
3. Keep all evidence together as one workflow artifact.

> **Warning**
>
> The protected canary must never appear in public browser, page, collection, or site PDF
> artifacts. A verifier that only checks the happy-path sentinel is incomplete.

> **Tip**
>
> The proof report is machine-readable JSON, while the short Markdown table is optimized for
> pull-request review.
~~~~

## Boundary · Headings and code

Constructed · Heading depth and literal delimiters

**Test the boundary** · Only the two level-three headings start tabs. The subheading and code remain in Install.

[Paired fixture](../tests/fixtures/compact/depth.json)

### Review baseline

~~~~markdown
::::{tabs}
:::{tab} Install
#### Before running

```sh
### This is a comment
run setup
```
:::{/tab}
:::{tab} Check
Inspect the output.
:::{/tab}
::::{/tabs}
~~~~

### Proposal

~~~~markdown
::::{tabs}
### Install

#### Before running

```sh
### This is a comment
run setup
```

### Check

Inspect the output.
::::{/tabs}
~~~~

### Portable CommonMark target

~~~~markdown
**Install**

#### Before running

```sh
### This is a comment
run setup
```

**Check**

Inspect the output.
~~~~

## Boundary · Quotes and URL suffixes

Constructed · Quoted options and URL suffixes

**Test the boundary** · Keep the whole URL and the quoted badge. The punctuation inside the badge is content.

[Paired fixture](../tests/fixtures/compact/escape.json)

### Review baseline

~~~~markdown
:::{cards}
:::{card} Install
:link: /guide/?lang=en&mode=fast#install
:badge: Editor "Pro"
:description: Choose your package manager.
:::{/card}
:::
~~~~

### Proposal

~~~~markdown
:::{cards}
- [Install](/guide/?lang=en&mode=fast#install) {badge="Editor \"Pro\""}
  Choose your package manager.
:::
~~~~

### Portable CommonMark target

~~~~markdown
- [Install](/guide/?lang=en&mode=fast#install) **Editor "Pro"**
  Choose your package manager.
~~~~

## Boundary · Ordinary list

Constructed · Ordinary Markdown outside cards

**Keep literal** · Outside cards the braces are reader-visible text. No global attribute parser.

[Paired fixture](../tests/fixtures/compact/outside.json)

### Review baseline

~~~~markdown
- [Install](/guide/?lang=en&mode=fast#install) {badge="Editor \"Pro\""}
  Choose your package manager.
~~~~

### Portable CommonMark target

~~~~markdown
- [Install](/guide/?lang=en&mode=fast#install) {badge="Editor \"Pro\""}
  Choose your package manager.
~~~~

## Boundary · Broken badge

Constructed · Missing closing quote

**Reject this edit** · The quoted badge never closes. Preserve the source and report the opening quote.

[Paired fixture](../tests/fixtures/compact/invalid.json)

### Valid candidate

~~~~markdown
:::{cards}
- [Install](/guide/?lang=en&mode=fast#install) {badge="Editor \"Pro\""}
  Choose your package manager.
:::
~~~~

### Invalid edit

~~~~markdown
:::{cards}
- [Install](/guide/?lang=en&mode=fast#install) {badge="Editor \"Pro\"}
  Choose your package manager.
:::
~~~~

### Portable CommonMark target

No strict output. Report the unclosed badge value at line 2, column 55.

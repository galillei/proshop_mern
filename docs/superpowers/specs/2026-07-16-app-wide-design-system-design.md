# App-wide DESIGN.md token + component layer

> Date: 2026-07-16
> Status: Approved (ready for implementation plan)

## Goal

Apply the `DESIGN.md` "Feature Flags Console" monochrome-ink design system to
**every screen** of the proshop_mern app (storefront + admin), using a
**token + component layer** approach: introduce the DESIGN.md CSS custom
properties app-wide and restyle the real react-bootstrap classes to match.
Markup stays on react-bootstrap — no per-screen rewrites.

The already-built `FeatureListScreen` (feature dashboard) is the reference
implementation and is left untouched.

## Decisions

- **Scope:** entire app — storefront (Home, Product, Cart, checkout,
  Login/Register, Profile) AND admin (user/product/order lists, edit forms).
- **Approach:** token + component layer. Keep react-bootstrap markup; restyle
  its classes globally.
- **Dark mode:** ship both light and dark token sets in CSS (dark ready to
  enable later), but **no UI toggle** — app renders light only for now.
- **Rating stars:** rendered in **ink** (`--text-primary`), per DESIGN.md's
  "colour reserved for status only" rule.

## Architecture

One new global stylesheet: `frontend/src/theme.css`.

Imported in `frontend/src/index.js` **after** `bootstrap.min.css` and
`index.css`, so its rules win the cascade without `!important` where possible.

`theme.css` responsibilities:

1. `@import` the two Google fonts (Space Grotesk, Geist Mono) — DESIGN.md §2 URLs.
2. Declare DESIGN.md **semantic tokens** (§10) on `:root`; dark set under `.dark`.
3. Base page styles: `body` → `--bg-page` bg, `--text-primary` ink,
   Space Grotesk stack, antialiased. A `.mono` helper for Geist Mono
   (feature keys, prices, IDs, dates where appropriate).

`FeatureListScreen.css` is **not modified** — its `--ff-*` tokens are scoped to
`.ff-dash` and do not collide with the global `--*` tokens on `:root`.
(Unifying the two token sets is explicitly out of scope.)

## Token set (from DESIGN.md §10)

Light on `:root`, dark on `.dark`. Exact values copied verbatim from DESIGN.md:

- Ink & surfaces: `--bg-page`, `--bg-surface`, `--bg-subtle`, `--bg-hover`,
  `--track`, `--text-primary`, `--text-secondary`, `--text-tertiary`,
  `--border`, `--border-strong`.
- Accent: `--accent`, `--accent-hover`, `--accent-active`, `--accent-fg`,
  `--accent-weak`.
- Status: `--enabled-*`, `--testing-*`, `--disabled-*`, `--error-*`.
- Numeric: `--radius-sm:6px`, `--radius-md:10px`, `--radius-lg:14px`,
  `--gap-md:16px`.

## Component mapping (bootstrap class → DESIGN.md pattern)

| Bootstrap element | Restyle to |
|---|---|
| `.navbar` (Header) | `--bg-surface`, hairline `--border` bottom, ink text/links (replaces current dark bar). Brand + links in `--text-primary`; hover `--text-secondary`. |
| `.dropdown-menu` / `.dropdown-item` | surface + `--border`, radius `--radius-md`, hover `--bg-hover`. |
| `.btn-primary`, `.btn-dark` | `--accent` bg / `--accent-fg` text, radius `--radius-md`, hover `--accent-hover`, active `--accent-active`. |
| `.btn-light`, `.btn-secondary`, `.btn-outline-*` | Secondary pattern: `--bg-surface` + `1px --border-strong`, `--text-primary`. |
| `.btn-success` | enabled tokens; `.btn-danger` → error tokens. |
| `.btn:disabled` / `.disabled` | opacity 0.4, not-allowed. |
| `.form-control`, `.form-select`, `textarea` | `--bg-surface` + `1px --border-strong`, radius `--radius-md`; focus → 2px `--accent` ring (no bootstrap blue glow). Placeholder `--text-tertiary`. |
| `.form-check-input` | ink accent when checked, `--border-strong` outline. |
| `.card` | `--bg-surface`, `1px --border`, radius `--radius-lg`, no shadow. |
| `.list-group-item` | `--bg-surface`, hairline `--border` dividers, `--text-primary`. |
| `.table` (admin lists) | DESIGN.md §6 table card: `thead` `--bg-subtle`, hairline row borders, `--bg-hover` row hover, remove bootstrap striping/heavy borders. |
| `.badge` | status badge tokens (dot optional; at minimum bg/fg/border per status). |
| `.pagination .page-link` | ink text, hairline `--border`, active → `--accent`/`--accent-fg`, radius. |
| `.alert` (Message component variants) | map `success→enabled`, `danger→error`, `info→testing`, `warning→disabled` bg/border/fg. |
| Headings (`h1`–`h3`) | DESIGN.md type scale (H1 28/700/-0.6px etc.), `--text-primary`. |
| `a` | `--accent` / `--text-primary`, hover `--text-secondary`. |
| `.rating` stars | `--text-primary` (ink), per "colour for status only". |
| Loader spinner | `--accent` border color. |
| Carousel caption/controls | ink on surface; keep layout. |

## Files touched

- **New:** `frontend/src/theme.css`
- **Edit:** `frontend/src/index.js` (add `import './theme.css'` after bootstrap/index).
- **Edit (minimal, only if a class override can't reach it):** `Header.js`,
  `Rating.js`, `Loader.js` — prefer CSS-only; touch JSX only where a bootstrap
  variant prop (e.g. navbar `bg='dark' variant='dark'`) blocks the restyle.

## Out of scope

- No markup rewrites of screens to the FeatureListScreen JSX pattern.
- No dark-mode toggle UI.
- No unifying `--ff-*` tokens with the new global tokens.
- No new dependencies.

## Success criteria

- Every route renders in the monochrome ink system: page canvas `--bg-page`,
  ink text, Space Grotesk, no bootstrap blue/gray defaults visible.
- Buttons, forms, tables, cards, badges, pagination, alerts match §6/§7 patterns.
- Focus states show the 2px accent ring; no bootstrap blue focus glow remains.
- Status colour appears only on badges/alerts/status buttons — everything else ink.
- `npm run build` (frontend) succeeds; `cd frontend && npm test` passes.
- FeatureListScreen still renders identically (unchanged).

## Verification

- Build the frontend and load key routes (`/`, `/product/:id`, `/cart`,
  `/login`, `/admin/userlist`, `/admin/productlist`, `/admin/featuredashboard`)
  to confirm the ink system applies and the feature dashboard is unchanged.

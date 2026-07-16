# App-wide Design System (Feature Flags Console) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Apply the DESIGN.md "Feature Flags Console" monochrome-ink design system to all 16 pages of proshop_mern by introducing one global token + component stylesheet that restyles the existing react-bootstrap classes — no per-screen markup rewrites.

**Architecture:** A single new stylesheet `frontend/src/theme.css` declares the DESIGN.md CSS custom properties on `:root` (dark set under `.dark`, shipped but not toggled) and restyles bootstrap component classes (`.btn`, `.form-control`, `.card`, `.table`, `.badge`, `.alert`, `.pagination`, navbar, dropdowns) to the ink patterns. It is imported in `index.js` **after** `bootstrap.min.css` and `index.css` so it wins the cascade with minimal `!important`. Three components (`Header.js`, `Rating.js`, `Loader.js`) get tiny JSX/prop edits only where a bootstrap variant prop blocks a CSS-only restyle. The already-built `FeatureListScreen` (page 16) is the reference and is left untouched.

**Tech Stack:** React 16 (CRA), react-bootstrap, plain CSS custom properties. No new dependencies. No Tailwind/shadcn.

## Global Constraints

- **No new dependencies** — CSS + minimal JSX prop edits only.
- **No markup rewrites** of storefront/admin screens to the FeatureListScreen JSX pattern.
- **No dark-mode toggle UI** — ship both light and dark token sets, render light only.
- **Colour reserved for status only** — everything else is ink. Rating stars render in `--text-primary` (ink), not yellow.
- **No shadows** — depth from the 3 background levels + hairline borders (§5).
- **Use semantic token names in code — never raw hex** (except inside `theme.css` `:root`/`.dark` where the values are declared, copied verbatim from DESIGN.md §10).
- **Spacing on the 4/8/16/24/32 grid**; radii `--radius-sm:6px / --radius-md:10px / --radius-lg:14px`; badges/toggles `999px`.
- **`FeatureListScreen.css` is never modified** — its `--ff-*` tokens are scoped to `.ff-dash` and must not be unified with the global tokens.
- **Fonts:** Space Grotesk (UI), Geist Mono (`.mono` — keys, prices, IDs, dates).
- Focus states show a **2px accent ring**; no bootstrap blue focus glow may remain.
- Respect `prefers-reduced-motion` (§8); transitions ≤ 150ms for hover/border/background.

## Testing approach (read before starting)

This is a global CSS restyle with **no unit-testable logic** — there is nothing to assert with Jest, and the repo currently has **zero test files**. Do not fabricate unit tests for CSS. The per-task cycle is instead:

1. Append the task's clearly-labeled section to `theme.css` (or make its JSX edit).
2. **Hard gate:** `cd frontend && npm run build` exits 0.
3. **Visual check:** the task lists exact route(s) to load and exact things to confirm.
4. Commit.

The existing test runner must still exit clean; the canonical command (safe with no tests) is:

```bash
cd frontend && CI=true npm test -- --watchAll=false --passWithNoTests
```

To visually verify, run the dev server once (`npm run dev` from repo root, frontend on `:3000`) and keep it running across tasks; each task names the routes to open. Admin routes need the seeded admin login (`admin@example.com` / `123456`); auth routes need any user login.

---

### Task 1: Create the token + base layer and wire it in

**Files:**
- Create: `frontend/src/theme.css`
- Modify: `frontend/src/index.js:6` (add import after `./index.css`)

**Interfaces:**
- Produces: the file `frontend/src/theme.css` and all semantic tokens on `:root` (`--bg-page`, `--bg-surface`, `--bg-subtle`, `--bg-hover`, `--track`, `--text-primary`, `--text-secondary`, `--text-tertiary`, `--border`, `--border-strong`, `--accent`, `--accent-hover`, `--accent-active`, `--accent-fg`, `--accent-weak`, all `--enabled-*`/`--testing-*`/`--disabled-*`/`--error-*`, `--radius-sm/md/lg`, `--gap-md`, `--font-ui`, `--font-mono`) plus a `.mono` helper. Every later task consumes these token names.

- [ ] **Step 1: Create `frontend/src/theme.css` with fonts, tokens, and base page styles**

```css
/* theme.css — DESIGN.md "Feature Flags Console" design system, app-wide.
   Tokens copied verbatim from DESIGN.md §10. Imported after bootstrap + index.css. */
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap');

:root {
  /* ink & surfaces */
  --bg-page: #FAFAF9;      --bg-surface: #FFFFFF;     --bg-subtle: #F4F4F2;
  --bg-hover: #F0F0EE;     --track: #E9E9E6;
  --text-primary: #1A1A1D; --text-secondary: #6B6B6B; --text-tertiary: #9A9A97;
  --border: #1717171F;     --border-strong: #17171733;
  /* accent (ink) */
  --accent: #1A1A1D;       --accent-hover: #33333A;   --accent-active: #000000;
  --accent-fg: #FFFFFF;    --accent-weak: #1717170F;
  /* status */
  --enabled-fg: #1E7A46;  --enabled-bg: #EAF6EE;  --enabled-border: #C6E7D2;  --enabled-dot: #2FA968;
  --testing-fg: #1B5FC4;  --testing-bg: #E9F1FE;  --testing-border: #C6DCFB;  --testing-dot: #3B82F6;
  --disabled-fg: #6B6B6B; --disabled-bg: #F1F1EF; --disabled-border: #1717171A; --disabled-dot: #A8A8A5;
  --error-fg: #B4321F;    --error-bg: #FBEDEA;    --error-border: #F0CFC8;
  /* numeric */
  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 14px; --gap-md: 16px;
  /* fonts */
  --font-ui: 'Space Grotesk', system-ui, -apple-system, sans-serif;
  --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}

.dark {
  --bg-page: #0B0B0C;      --bg-surface: #151517;     --bg-subtle: #1C1C1F;
  --bg-hover: #212124;     --track: #2A2A2D;
  --text-primary: #F4F4F2; --text-secondary: #A4A4A6; --text-tertiary: #6E6E70;
  --border: #FFFFFF14;     --border-strong: #FFFFFF29;
  --accent: #F4F4F2;       --accent-hover: #E4E4E1;   --accent-active: #FFFFFF;
  --accent-fg: #131315;    --accent-weak: #FFFFFF12;
  --enabled-fg: #7DE0A6;  --enabled-bg: #10231A;  --enabled-border: #1F4531;  --enabled-dot: #34D399;
  --testing-fg: #8FBBFF;  --testing-bg: #0F1B30;  --testing-border: #21396A;  --testing-dot: #60A5FA;
  --disabled-fg: #9A9A9C; --disabled-bg: #1C1C1F; --disabled-border: #FFFFFF14; --disabled-dot: #67676A;
  --error-fg: #F1948A;    --error-bg: #2A1512;    --error-border: #4A241E;
}

/* base page canvas */
body {
  background: var(--bg-page);
  color: var(--text-primary);
  font-family: var(--font-ui);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.mono { font-family: var(--font-mono); }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

- [ ] **Step 2: Import `theme.css` in `index.js` after `index.css`**

Modify `frontend/src/index.js` so the import block reads (theme.css MUST come after both bootstrap and index.css):

```js
import './bootstrap.min.css'
import './index.css'
import './theme.css'
import App from './App'
```

- [ ] **Step 3: Build to verify the file compiles and the font import resolves**

Run: `cd frontend && npm run build`
Expected: exits 0, "Compiled successfully" (a bundle-size warning is fine).

- [ ] **Step 4: Visual check — page canvas + font**

Load `http://localhost:3000/`. Confirm: page background is warm off-white `#FAFAF9` (not pure white/gray), body text is near-black ink, and the font is Space Grotesk (geometric, not Times/system default).

- [ ] **Step 5: Commit**

```bash
git add frontend/src/theme.css frontend/src/index.js
git commit -m "feat(design): add app-wide theme.css tokens + base layer"
```

---

### Task 2: Header / navbar + dropdowns

**Files:**
- Modify: `frontend/src/components/Header.js:21` (navbar variant + class)
- Modify: `frontend/src/theme.css` (append navbar + dropdown section)

**Interfaces:**
- Consumes: tokens from Task 1.
- Produces: `.app-navbar` class contract used by the CSS block below.

- [ ] **Step 1: Swap the dark navbar variant for a light one with a hook class**

In `frontend/src/components/Header.js`, change line 21 from:

```jsx
<Navbar bg='dark' variant='dark' expand='lg' collapseOnSelect>
```

to:

```jsx
<Navbar variant='light' expand='lg' collapseOnSelect className='app-navbar'>
```

(Removing `bg='dark' variant='dark'` drops the `.bg-dark`/`.navbar-dark` classes whose baked-in white link colors would otherwise fight the CSS.)

- [ ] **Step 2: Append the navbar + dropdown section to `theme.css`**

```css
/* ---- Header / navbar + dropdowns ---- */
.app-navbar {
  background: var(--bg-surface) !important;
  border-bottom: 1px solid var(--border);
  padding: 12px 0;
}
.app-navbar .navbar-brand {
  color: var(--text-primary) !important;
  font-weight: 700;
  letter-spacing: -0.3px;
}
.app-navbar .nav-link {
  color: var(--text-primary) !important;
  transition: color 150ms ease;
}
.app-navbar .nav-link:hover { color: var(--text-secondary) !important; }
.app-navbar .navbar-toggler { border-color: var(--border-strong); }

.dropdown-menu {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: none;
}
.dropdown-item { color: var(--text-primary); }
.dropdown-item:hover,
.dropdown-item:focus { background: var(--bg-hover); color: var(--text-primary); }
```

- [ ] **Step 3: Build**

Run: `cd frontend && npm run build`
Expected: exits 0.

- [ ] **Step 4: Visual check — navbar on every route**

Load `/`. Confirm: the top bar is a white surface with a hairline bottom border (not a dark bar), "ProShop" brand and Cart/Sign In links are ink, links dim to gray on hover. Log in as admin and open the "Admin" dropdown — menu is a white surface with hairline border, items ink, hover fills `--bg-hover`.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/Header.js frontend/src/theme.css
git commit -m "feat(design): restyle navbar + dropdowns to ink surface"
```

---

### Task 3: Typography (headings, body, links)

**Files:**
- Modify: `frontend/src/theme.css` (append typography section)

**Interfaces:**
- Consumes: tokens from Task 1. `theme.css` loads after `index.css`, so these rules override `index.css`'s `h1/h2/h3` sizes.

- [ ] **Step 1: Append the typography section to `theme.css`** (scale from DESIGN.md §2)

```css
/* ---- Typography ---- */
h1, .h1 {
  font-size: 28px; line-height: 1.15; letter-spacing: -0.6px;
  font-weight: 700; color: var(--text-primary);
}
h2, .h2 {
  font-size: 18px; line-height: 1.35; letter-spacing: -0.2px;
  font-weight: 600; color: var(--text-primary);
}
h3, .h3 {
  font-size: 16px; line-height: 1.35; letter-spacing: -0.3px;
  font-weight: 600; color: var(--text-primary);
}
p, .text-body { line-height: 1.6; }
small, .small { font-size: 14px; color: var(--text-secondary); }
a { color: var(--text-primary); text-decoration: none; }
a:hover { color: var(--text-secondary); text-decoration: none; }
```

- [ ] **Step 2: Build**

Run: `cd frontend && npm run build`
Expected: exits 0.

- [ ] **Step 3: Visual check — headings + links**

Load `/` (product grid) and `/cart`. Confirm: the "Latest Products" / "Shopping Cart" H1 is tight ~28px ink Space Grotesk (not the old 1.8rem), product-title links are ink and turn gray on hover with no underline.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/theme.css
git commit -m "feat(design): apply ink type scale to headings, body, links"
```

---

### Task 4: Buttons

**Files:**
- Modify: `frontend/src/theme.css` (append buttons section)

**Interfaces:**
- Consumes: tokens from Task 1.

- [ ] **Step 1: Append the buttons section to `theme.css`** (DESIGN.md §6 buttons, §7 states)

```css
/* ---- Buttons ---- */
.btn {
  font-family: var(--font-ui);
  font-size: 14px; font-weight: 600;
  border-radius: var(--radius-md);
  border: 1px solid transparent;
  transition: background 150ms ease, border-color 150ms ease, color 150ms ease;
}
/* primary / dark -> ink accent */
.btn-primary, .btn-dark {
  background: var(--accent); color: var(--accent-fg); border-color: var(--accent);
}
.btn-primary:hover, .btn-dark:hover {
  background: var(--accent-hover); border-color: var(--accent-hover); color: var(--accent-fg);
}
.btn-primary:active, .btn-dark:active,
.btn-primary:not(:disabled):not(.disabled):active,
.btn-dark:not(:disabled):not(.disabled):active {
  background: var(--accent-active); border-color: var(--accent-active); color: var(--accent-fg);
}
/* secondary / light / outline -> surface + hairline */
.btn-light, .btn-secondary,
.btn-outline-primary, .btn-outline-secondary, .btn-outline-dark, .btn-outline-light {
  background: var(--bg-surface); color: var(--text-primary); border: 1px solid var(--border-strong);
}
.btn-light:hover, .btn-secondary:hover,
.btn-outline-primary:hover, .btn-outline-secondary:hover,
.btn-outline-dark:hover, .btn-outline-light:hover {
  background: var(--bg-hover); color: var(--text-primary); border-color: var(--border-strong);
}
/* status buttons keep status colour */
.btn-success { background: var(--enabled-bg); color: var(--enabled-fg); border-color: var(--enabled-border); }
.btn-danger  { background: var(--error-bg);   color: var(--error-fg);   border-color: var(--error-border); }
/* focus ring — kill the bootstrap blue glow */
.btn:focus, .btn:focus-visible, .btn.focus {
  outline: 2px solid var(--accent); outline-offset: 2px; box-shadow: none;
}
.btn:disabled, .btn.disabled { opacity: 0.4; cursor: not-allowed; }
```

- [ ] **Step 2: Build**

Run: `cd frontend && npm run build`
Expected: exits 0.

- [ ] **Step 3: Visual check — buttons across variants**

Load `/product/<any id>` (the "Add To Cart" primary button → ink fill, `--accent-fg` text, gray hover, no blue focus glow — Tab to it to see the 2px ring). Load `/admin/productlist` (the "＋ Create Product" and pencil/edit vs trash/delete buttons: edit = ink/surface, delete `.btn-danger` = error tokens). Confirm a disabled "Add To Cart" (out-of-stock product) shows opacity 0.4.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/theme.css
git commit -m "feat(design): restyle buttons to ink + status patterns with 2px focus ring"
```

---

### Task 5: Forms, inputs, checkboxes

**Files:**
- Modify: `frontend/src/theme.css` (append forms section)

**Interfaces:**
- Consumes: tokens from Task 1.

- [ ] **Step 1: Append the forms section to `theme.css`** (DESIGN.md §6 inputs, §7 states)

```css
/* ---- Forms / inputs ---- */
.form-control, .form-select, textarea, select.form-control {
  background: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-md);
  padding: 8px 16px;
  transition: border-color 150ms ease, outline-color 150ms ease;
}
.form-control::placeholder { color: var(--text-tertiary); }
.form-control:focus, .form-select:focus, textarea:focus, select.form-control:focus {
  background: var(--bg-surface);
  color: var(--text-primary);
  border-color: var(--accent);
  outline: 2px solid var(--accent);
  outline-offset: 0;
  box-shadow: none;
}
.form-label, label { color: var(--text-primary); font-weight: 500; }
/* native check/radio ink */
.form-check-input, input[type='checkbox'], input[type='radio'] { accent-color: var(--accent); }
.form-check-input:checked { background-color: var(--accent); border-color: var(--accent); }
.form-check-input:focus { border-color: var(--accent); box-shadow: none; outline: 2px solid var(--accent); outline-offset: 2px; }
```

- [ ] **Step 2: Build**

Run: `cd frontend && npm run build`
Expected: exits 0.

- [ ] **Step 3: Visual check — inputs + focus + checkbox**

Load `/login`. Confirm: email/password inputs are white surface with a hairline `--border-strong`, placeholder text is `--text-tertiary`; clicking an input shows a 2px ink ring (no blue glow). Load `/shipping` (auth) and confirm the "Save address" checkbox renders with an ink check when toggled. Load `/admin/product/<id>/edit` and confirm textareas/selects match.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/theme.css
git commit -m "feat(design): restyle inputs, selects, checkboxes with ink focus ring"
```

---

### Task 6: Surfaces — cards, list groups, tables

**Files:**
- Modify: `frontend/src/theme.css` (append surfaces section)

**Interfaces:**
- Consumes: tokens from Task 1.

- [ ] **Step 1: Append the surfaces section to `theme.css`** (DESIGN.md §5 levels, §6 table card)

```css
/* ---- Cards, list groups, tables ---- */
.card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: none;
}
.card-body, .card-header, .card-footer { background: transparent; border-color: var(--border); }

.list-group-item {
  background: var(--bg-surface);
  color: var(--text-primary);
  border-color: var(--border);
}

.table { color: var(--text-primary); border-color: var(--border); margin-bottom: 0; }
.table thead th {
  background: var(--bg-subtle);
  color: var(--text-secondary);
  font-size: 11px; font-weight: 600; letter-spacing: 0.6px; text-transform: uppercase;
  border-color: var(--border); border-bottom: 1px solid var(--border);
  padding: 12px 24px; vertical-align: middle;
}
.table td, .table th { border-color: var(--border); padding: 16px 24px; vertical-align: middle; }
/* kill bootstrap striping + heavy borders */
.table-striped tbody tr:nth-of-type(odd) { background: var(--bg-surface); }
.table-bordered, .table-bordered td, .table-bordered th { border-color: var(--border); }
.table-hover tbody tr { transition: background 100ms ease; }
.table-hover tbody tr:hover { background: var(--bg-hover); }
.table-responsive { border: 1px solid var(--border); border-radius: var(--radius-lg); overflow: hidden; }
```

- [ ] **Step 2: Build**

Run: `cd frontend && npm run build`
Expected: exits 0.

- [ ] **Step 3: Visual check — cards + tables**

Load `/` (product cards: white surface, hairline border, 14px radius, **no shadow**). Load `/admin/userlist` and `/admin/orderlist`: table sits in a rounded hairline container, header row is `--bg-subtle` with an 11px uppercase overline, rows have hairline dividers and fill `--bg-hover` on hover, no zebra striping. Load `/placeorder` (auth) — the order-summary list group is a clean ink surface.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/theme.css
git commit -m "feat(design): restyle cards, list groups, tables to ink surface system"
```

---

### Task 7: Status surfaces — badges, alerts (Message), pagination

**Files:**
- Modify: `frontend/src/theme.css` (append status section)

**Interfaces:**
- Consumes: tokens from Task 1. Covers the `Message` component (react-bootstrap `Alert`) and `Paginate` component (react-bootstrap `Pagination`).

- [ ] **Step 1: Append the status section to `theme.css`** (DESIGN.md §1 status scales, §6 badge)

```css
/* ---- Badges ---- */
.badge {
  border-radius: 999px;
  font-family: var(--font-ui);
  font-size: 12px; font-weight: 500;
  padding: 4px 12px;
  border: 1px solid transparent;
}
.badge-success, .badge.bg-success { background: var(--enabled-bg); color: var(--enabled-fg); border-color: var(--enabled-border); }
.badge-danger,  .badge.bg-danger  { background: var(--error-bg);   color: var(--error-fg);   border-color: var(--error-border); }
.badge-info,    .badge.bg-info    { background: var(--testing-bg); color: var(--testing-fg); border-color: var(--testing-border); }
.badge-secondary, .badge.bg-secondary,
.badge-warning, .badge.bg-warning { background: var(--disabled-bg); color: var(--disabled-fg); border-color: var(--disabled-border); }

/* ---- Alerts (Message component) ---- */
.alert { border-radius: var(--radius-md); border-width: 1px; border-style: solid; }
.alert-success { background: var(--enabled-bg);  color: var(--enabled-fg);  border-color: var(--enabled-border); }
.alert-danger  { background: var(--error-bg);    color: var(--error-fg);    border-color: var(--error-border); }
.alert-info    { background: var(--testing-bg);  color: var(--testing-fg);  border-color: var(--testing-border); }
.alert-warning { background: var(--disabled-bg); color: var(--disabled-fg); border-color: var(--disabled-border); }

/* ---- Pagination ---- */
.pagination { gap: 4px; }
.pagination .page-link {
  color: var(--text-primary);
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  transition: background 100ms ease;
}
.pagination .page-link:hover { background: var(--bg-hover); color: var(--text-primary); }
.pagination .page-item.active .page-link {
  background: var(--accent); border-color: var(--accent); color: var(--accent-fg);
}
.pagination .page-link:focus { box-shadow: none; outline: 2px solid var(--accent); outline-offset: 2px; }
```

- [ ] **Step 2: Build**

Run: `cd frontend && npm run build`
Expected: exits 0.

- [ ] **Step 3: Visual check — badges, alerts, pagination**

Load `/login` and submit bad credentials → the `Message variant='danger'` alert renders in error tokens (soft red bg, hairline, ink-red text), not bootstrap red. Load `/order/<id>` (auth) → "Paid"/"Delivered" success alerts use enabled (green) tokens, "Not Paid" danger uses error tokens. Load `/` with enough products for pagination (or `/page/2`) → page pills are ink hairline chips, the active page is an ink fill.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/theme.css
git commit -m "feat(design): map badges, alerts, pagination to status tokens"
```

---

### Task 8: Rating (ink), Loader (accent), carousel

**Files:**
- Modify: `frontend/src/components/Rating.js:72` (default color → ink token)
- Modify: `frontend/src/theme.css` (append misc section)

**Interfaces:**
- Consumes: tokens from Task 1.

- [ ] **Step 1: Change the Rating default color to ink**

In `frontend/src/components/Rating.js`, change the `defaultProps` block (lines 71-73) from:

```js
Rating.defaultProps = {
  color: '#f8e825',
}
```

to:

```js
Rating.defaultProps = {
  color: 'var(--text-primary)',
}
```

(Stars are rendered with an inline `style={{ color }}`, which beats CSS — so the ink color must come through the prop. Per DESIGN.md, colour is reserved for status only, so stars are ink.)

- [ ] **Step 2: Append the misc section to `theme.css`** (Loader spinner + carousel caption + rating fallback)

```css
/* ---- Loader spinner ---- */
.spinner-border { color: var(--accent); }

/* ---- Rating (ink fallback for any caller passing no color) ---- */
.rating i { color: var(--text-primary); }

/* ---- Carousel (override index.css white caption) ---- */
.carousel-caption, .carousel-caption h2 { color: var(--text-primary); }
```

- [ ] **Step 3: Build**

Run: `cd frontend && npm run build`
Expected: exits 0.

- [ ] **Step 4: Visual check — rating, loader, carousel**

Load `/` — product rating stars are **ink** (not yellow), and the top-products carousel caption text is ink over the surface. Reload any data-fetching route (`/admin/orderlist`) and confirm the loading spinner is ink/accent, not bootstrap blue.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/Rating.js frontend/src/theme.css
git commit -m "feat(design): ink rating stars, accent loader, ink carousel caption"
```

---

### Task 9: 16-page verification sweep + report

**Files:**
- Modify: `frontend/src/theme.css` only if a gap is found (targeted fix + note)

**Interfaces:**
- Consumes: everything from Tasks 1-8.

- [ ] **Step 1: Full production build + test runner**

```bash
cd frontend && npm run build && CI=true npm test -- --watchAll=false --passWithNoTests
```
Expected: build "Compiled successfully"; test runner exits 0 ("No tests found" is expected — there are none).

- [ ] **Step 2: Walk all 16 pages against the design checklist**

With `npm run dev` running, log in as admin (`admin@example.com` / `123456`) and load each route below. For each page confirm: page canvas `--bg-page`; Space Grotesk text; **no** bootstrap blue/gray defaults, blue focus glow, or drop shadows; buttons/forms/tables/badges/alerts/pagination match their patterns; status colour appears only on badges/alerts/status buttons. Tick the box when the page passes.

| # | Page | Route | File | Access | Pass |
|---|------|-------|------|--------|------|
| 1 | Home / Search | `/`, `/search/:keyword`, `/page/:n` | `HomeScreen.js` | public | [ ] |
| 2 | Product details | `/product/:id` | `ProductScreen.js` | public | [ ] |
| 3 | Cart | `/cart/:id?` | `CartScreen.js` | public | [ ] |
| 4 | Login | `/login` | `LoginScreen.js` | public | [ ] |
| 5 | Register | `/register` | `RegisterScreen.js` | public | [ ] |
| 6 | Profile | `/profile` | `ProfileScreen.js` | auth | [ ] |
| 7 | Shipping | `/shipping` | `ShippingScreen.js` | auth | [ ] |
| 8 | Payment | `/payment` | `PaymentScreen.js` | auth | [ ] |
| 9 | Place Order | `/placeorder` | `PlaceOrderScreen.js` | auth | [ ] |
| 10 | Order details | `/order/:id` | `OrderScreen.js` | auth | [ ] |
| 11 | Admin: Users list | `/admin/userlist` | `UserListScreen.js` | admin | [ ] |
| 12 | Admin: User edit | `/admin/user/:id/edit` | `UserEditScreen.js` | admin | [ ] |
| 13 | Admin: Products list | `/admin/productlist` | `ProductListScreen.js` | admin | [ ] |
| 14 | Admin: Product edit | `/admin/product/:id/edit` | `ProductEditScreen.js` | admin | [ ] |
| 15 | Admin: Orders list | `/admin/orderlist` | `OrderListScreen.js` | admin | [ ] |
| 16 | Admin: Feature Dashboard | `/admin/featuredashboard` | `FeatureListScreen.js` | admin | [x] (reference — must be UNCHANGED) |

Page 8 (Payment) uses radio inputs → confirm ink `accent-color`. Page 16 must look **identical** to before this work (its `.ff-dash`-scoped `--ff-*` tokens are untouched); if it changed, a global rule is leaking into `.ff-dash` — scope the offending rule and note it.

- [ ] **Step 3: Fix any gap found, then rebuild**

If a page shows an unstyled element (a bootstrap default that slipped through), add the smallest targeted rule to the matching section of `theme.css`, `cd frontend && npm run build` (exits 0), and re-check that page. If no gaps, skip.

- [ ] **Step 4: Commit (only if Step 3 changed anything)**

```bash
git add frontend/src/theme.css
git commit -m "fix(design): close verification-sweep gaps across 16 pages"
```

---

## Self-review notes

- **Spec coverage:** theme.css architecture + index.js wiring (Task 1) ✓; navbar/dropdowns (Task 2) ✓; typography/links (Task 3) ✓; buttons incl. status + focus + disabled (Task 4) ✓; forms/inputs/checkboxes/focus (Task 5) ✓; cards/list-group/table card (Task 6) ✓; badges/alerts/pagination status mapping (Task 7) ✓; rating ink + loader accent + carousel (Task 8) ✓; dark tokens shipped, no toggle ✓; `FeatureListScreen.css` untouched + unchanged check (Task 9) ✓; success criteria (build passes, ink system app-wide, status-only colour, focus rings, dashboard unchanged) mapped to the Task 9 sweep ✓.
- **Placeholders:** none — every CSS block and JSX edit is complete and copy-paste ready.
- **Consistency:** token names match DESIGN.md §10 verbatim across all tasks; `.app-navbar` defined in Task 2 JSX and consumed by Task 2 CSS; `Rating` color prop path (inline style) addressed in Task 8.

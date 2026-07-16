# DESIGN.md

> Design system: **Feature Flags Console** — a monochrome-ink control-panel aesthetic where colour is reserved for status only
> Format: React (CRA) + CSS custom properties; tokens mirror `design feature.pen`
> Last updated: 2026-07-16

---

## How to use this file

This document is the single source of truth for visual decisions in proshop_mern.
Every value below is extracted verbatim from the `design feature.pen` source
(the `Feature Flags — Dashboard` / `States` frames and their `mode` theme tokens).
Use the semantic token names in code — never raw hex.

Design thesis, straight from the `.pen` annotations:

> Type: Space Grotesk (UI) + Geist Mono (keys, %, dates). Monochrome ink chrome;
> colour reserved for status only. No shadows — depth from 3 background levels.
> Spacing on a 4/8/16/24/32 grid. Light + dark via `mode` theme tokens.

`CLAUDE.md` references this file under **Design rules: see ./DESIGN.md**.

---

## 1. Color Palette

Themes are driven by a single `mode` variable (`light` | `dark`). Values below are
the exact token values from the `.pen` file.

### Ink & surfaces

| Token             | Light       | Dark        | Role                              |
|-------------------|-------------|-------------|-----------------------------------|
| `--bg-page`       | `#FAFAF9`   | `#0B0B0C`   | Level 0 — page canvas             |
| `--bg-surface`    | `#FFFFFF`   | `#151517`   | Level 1 — cards, table, search    |
| `--bg-subtle`     | `#F4F4F2`   | `#1C1C1F`   | Level 2 — thead, tab track, wells |
| `--bg-hover`      | `#F0F0EE`   | `#212124`   | Row / control hover               |
| `--text-primary`  | `#1A1A1D`   | `#F4F4F2`   | Primary text                      |
| `--text-secondary`| `#6B6B6B`   | `#A4A4A6`   | Secondary text                    |
| `--text-tertiary` | `#9A9A97`   | `#6E6E70`   | Hints, keys, placeholders         |
| `--border`        | `#1717171F` | `#FFFFFF14` | Hairline borders/dividers (~12/8%)|
| `--border-strong` | `#17171733` | `#FFFFFF29` | Inputs, secondary buttons (~20/16%)|
| `--track`         | `#E9E9E6`   | `#2A2A2D`   | Toggle/slider track (off)         |

### Accent (monochrome ink — the only "action" colour)

| Token            | Light       | Dark        | Role                          |
|------------------|-------------|-------------|-------------------------------|
| `--accent`       | `#1A1A1D`   | `#F4F4F2`   | Primary action, focus ring, on|
| `--accent-hover` | `#33333A`   | `#E4E4E1`   | Hover                         |
| `--accent-active`| `#000000`   | `#FFFFFF`   | Pressed                       |
| `--accent-fg`    | `#FFFFFF`   | `#131315`   | Text/icon on accent surface   |
| `--accent-weak`  | `#1717170F` | `#FFFFFF12` | Faint fill / ghost hover      |

### Status scales (the only place colour appears)

| Status   | Token group | fg (L/D)              | bg (L/D)              | border (L/D)          | dot (L/D)             |
|----------|-------------|-----------------------|-----------------------|-----------------------|-----------------------|
| Enabled  | `--enabled-*`  | `#1E7A46` / `#7DE0A6` | `#EAF6EE` / `#10231A` | `#C6E7D2` / `#1F4531` | `#2FA968` / `#34D399` |
| Testing  | `--testing-*`  | `#1B5FC4` / `#8FBBFF` | `#E9F1FE` / `#0F1B30` | `#C6DCFB` / `#21396A` | `#3B82F6` / `#60A5FA` |
| Disabled | `--disabled-*` | `#6B6B6B` / `#9A9A9C` | `#F1F1EF` / `#1C1C1F` | `#1717171A`/`#FFFFFF14`| `#A8A8A5` / `#67676A` |
| Error    | `--error-*`    | `#B4321F` / `#F1948A` | `#FBEDEA` / `#2A1512` | `#F0CFC8` / `#4A241E` | — (uses fg)           |

Dark mode strategy: **`mode` theme tokens** — swap the whole token set via a
`.dark` class on the app root; no `prefers-color-scheme` auto-switch.

---

## 2. Typography

Font family (UI): **Space Grotesk** — `$font-ui`. Geometric grotesque; carries the
control-panel tone. (Deliberately not Inter.)
Fallback: `system-ui, -apple-system, sans-serif`
Import: `https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700`

Mono (data): **Geist Mono** — `$font-mono`. Used for feature keys, percentages,
IDs, and dates.
Fallback: `ui-monospace, SFMono-Regular, Menlo, monospace`
Import: `family=Geist+Mono:wght@400;500`

Scale (weights, sizes and letter-spacing as used across the `.pen` frames):

| Step     | Size | Line-height | Letter-spacing | Weight | Usage                          |
|----------|------|-------------|----------------|--------|--------------------------------|
| H1       | 28px | 1.15        | -0.6px         | 700    | Page title                     |
| Panel    | 16px | 1.35        | -0.3px         | 600    | Panel / section title          |
| State    | 18px | 1.35        | -0.2px         | 600    | Empty / error headline         |
| Body     | 16px | 1.6         | 0              | 400    | Main content                   |
| Small    | 14px | 1.45        | 0              | 400    | Table cells, secondary text    |
| Name     | 14px | 1.4         | 0              | 600    | Feature name (row)             |
| Caption  | 12px | 1.35        | 0              | 500    | Badge label, meta              |
| Key/meta | 12px | 1.4         | 0              | 400    | Keys, deps (Geist Mono)        |
| Overline | 11px | 1.3         | 0.6px          | 600    | Column headers, group labels   |

---

## 3. Spacing Scale

The `.pen` grid is **4 / 8 / 16 / 24 / 32**. No arbitrary values.

```
4px  — micro (dot↔label, icon↔label gaps)
8px  — xs  (search inner gap, tab gaps, tight padding)
16px — sm  (row padding-y, component inner padding)   [$gap-md = 16]
24px — md  (card padding-x, grid gutters, section gaps)
32px — lg  (panel padding, page-header top)
```

Layout-level multiples seen in the frames: `40px` (content gutters, page-header x),
`48px` (dashboard page padding, gap between state screens). Keep these for
page-level structure; components stay on the 4/8/16/24/32 grid.

---

## 4. Border Radius Scale

Tokenised in the `.pen` file as `$radius-*`:

```
sm:   6px   ($radius-sm)  — chips, small controls, code blocks
md:   10px  ($radius-md)  — buttons, inputs, search, filter-tab track
lg:   14px  ($radius-lg)  — cards, table container, panels, focus ring
full: 999px               — status badges, toggles, slider track/thumb, dots
```

(Circular icon wells use `radius 36` on a `72px` frame = a full circle.)

---

## 5. Elevation / Shadow Approach

**Philosophy (from the `.pen` note): NO shadows — depth comes from three
background levels plus hairline borders.**

- **Level 0 (page):** `--bg-page`
- **Level 1 (surface):** `--bg-surface` + `1px solid var(--border)` — cards, table
- **Level 2 (inset):** `--bg-subtle` — table header, tab track, icon wells

There are no `--shadow-*` tokens in the design. If a genuinely floating layer
(modal/popover) is added later, introduce a single soft shadow then — the base
system is shadow-free by intent.

---

## 6. Component Patterns

### Table card (primary container)
```
Background:    var(--bg-surface)
Border:        1px solid var(--border)
Border radius: 14px ($radius-lg)
Clip:          true (interior rows clip to the radius)
Header row:    bg var(--bg-subtle), padding 12px 24px, 1px bottom border
Body row:      bg var(--bg-surface), padding 16px 24px, 1px bottom border, gap 24px
Row hover:     background → var(--bg-hover)
Last row:      no bottom border
```

### Buttons
```
Primary:   bg var(--accent), text var(--accent-fg), radius 10px
           Hover: bg var(--accent-hover) · Active: bg var(--accent-active)
Secondary: bg var(--bg-surface), border 1px solid var(--border-strong),
           text var(--text-primary), radius 10px, padding 10px 16px (10px 14px w/ icon)
Ghost:     bg transparent → var(--accent-weak) on hover, text var(--text-secondary)
Disabled:  opacity 0.4, cursor not-allowed
Font:      14px / weight 600 (Space Grotesk)
```

### Search / Inputs
```
Background:    var(--bg-surface)
Border:        1px solid var(--border-strong)   (rest)
Border radius: 10px ($radius-md)
Padding:       8px 16px, gap 8px
Leading icon:  var(--text-tertiary)
Placeholder:   var(--text-tertiary)
Focus:         2px solid var(--accent) border  (as drawn in the .pen "focused" search)
```

### Filter tabs (segmented control)
```
Track:     bg var(--bg-subtle), radius 10px, padding 4px, gap 4px
Tab:       radius 6px, padding 8px 16px, 13px / weight 500, text var(--text-secondary)
Selected:  bg var(--bg-surface), text var(--text-primary), weight 600, 1px border var(--border)
role=tablist, aria-selected per tab; ←/→ move, Enter/Space activate
```

### Status badge (reusable node)
```
Layout:        dot + label, gap 6px
Padding:       4px 12px 4px 8px  (asymmetric to seat the dot)
Border radius: 999px (full)
Dot:           8px circle in the status dot colour
Label:         12px / weight 500 (Space Grotesk)
Colours:       enabled / testing / disabled sets from §1 (bg + border + fg + dot)
```

### Toggle (reusable node, role=switch)
```
Track:   40×24px, radius 999px, padding 3px
         off → bg var(--track) · on → bg var(--accent) (knob justified to end)
Knob:    18px circle, bg var(--bg-surface), 1px border var(--border)
aria-checked, aria-label="Enable {flag}"; Space/Enter flips it and the badge colour
```

### Traffic slider (role=slider)
```
Track:   6px, radius 999px, bg var(--track), accent var(--accent) (off → tertiary)
aria-valuemin/max/now, aria-label="Traffic for {flag}"
←/→ adjust ±1%, Home/End jump to 0 / 100
```

---

## 7. Interactive States

Every control ships default → hover → active → focus → disabled, per the `.pen`
"Interactive States" panel and annotations.

| Element  | Default | Hover              | Focus                        | Active            | Loading            | Empty / Disabled          |
|----------|---------|--------------------|------------------------------|-------------------|--------------------|---------------------------|
| Button   | normal  | accent-hover / bg  | 2px ink ring, offset 2px     | accent-active     | spinner (action)   | opacity .4, no-pointer    |
| Search   | border  | border-strong      | 2px solid var(--accent)      | —                 | aria-disabled      | aria-disabled while loading|
| Toggle   | track   | —                  | 2px ink ring, offset 2px     | —                 | skeleton knob      | disabled: track only      |
| Slider   | track   | thumb grows        | 2px ink ring, offset 3px     | dragging          | —                  | off: accent → tertiary    |
| Row      | surface | bg → bg-hover      | outline ring                 | —                 | skeleton shimmer   | —                         |
| List     | —       | —                  | —                            | —                 | skeleton (7 rows)  | designed empty + CTA      |

**List has three designed states** (each a `Screen Chrome` instance in the `.pen`):
- **Loading** — skeleton body of 7 rows at `opacity 0.55`; region `aria-busy="true"`,
  rows `aria-hidden`, live region announces "Loading feature flags…".
- **Empty** — 72px `--bg-subtle` icon well + 440px headline/text + "Clear filters"
  `<button>`; body `role="status"` / `aria-live="polite"`.
- **Error** — 72px `--error-bg` icon well (with `--error-border`) + "Try again"
  primary button showing a visible 2px accent focus ring; body `role="alert"`.

Write these as invitations/directions, in the interface's voice — never apologise.

---

## 8. Animation / Transitions

Philosophy: purposeful, never decorative. Motion confirms an action or reveals
structure. (The `.pen` is a static spec; these are the motion rules for build.)

```
Base transition: 150ms ease         (hover, border, background)
Fast:            100ms              (row hover, tab swap)
Fade in:         opacity 0 → 1, 200ms ease-out      (state screens, modals)
Skeleton:        shimmer ~1.4s ease infinite         (loading)
```

NEVER: random animations, parallax, transitions > 300ms.

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## 9. Accessibility

Semantics (from the `.pen` a11y annotations):
- Table: `role="table"`, `role="columnheader"` on headers, each flag `role="row"`.
- Search: `input[type=search]`, `aria-label="Search feature flags by name"`;
  result count announced via `aria-live="polite"`.
- Status filter: `role="tablist"`, `aria-selected` per tab.
- Toggle: `role="switch"`, `aria-checked`, `aria-label="Enable {flag}"`.
- Slider: `role="slider"`, `aria-valuemin/max/now`, `aria-label="Traffic for {flag}"`.
- Loading: region `aria-busy="true"`, skeleton rows `aria-hidden="true"`.
- Empty: `role="status"` (polite). Error: `role="alert"` (assertive).

Keyboard:
- Order: Search → filter tabs → row controls (toggle, slider) → New flag.
- Visible **2px accent focus ring, offset 2px** on every focusable element (3px on slider).
- Toggle: Space/Enter flips. Slider: ←/→ ±1%, Home/End → 0/100. Tabs: ←/→ + Enter/Space.
- Error state: "Try again" receives focus on error (WCAG 2.4.7 focus-visible); Esc dismisses transient errors.

Contrast:
- Body text on background ≥ 4.5:1 (`#1A1A1D` on `#FAFAF9` ≈ 15:1 ✓); large text ≥ 3:1;
  UI components/graphics ≥ 3:1. `--text-tertiary` is for hints/keys only, not body copy.
- Verify: https://webaim.org/resources/contrastchecker/

Touch targets: minimum 44×44px on mobile (pad toggles/tabs to hit this).

---

## 10. Format Declaration

```
Framework:      React 16 via Create React App (no Tailwind, no shadcn/ui)
Legacy UI:      react-bootstrap on storefront + older admin screens
New UI:          plain JSX + scoped CSS custom properties (see FeatureListScreen.css)
Design source:   design feature.pen  (Pencil) — themes: mode = light | dark
Token system:    CSS custom properties on the app root, overridden under .dark
Icon set:        inline SVG (stroke icons, 16–24px, currentColor)
```

Token setup — declare the `.pen` values on the app root, override under `.dark`.
Numeric tokens: `--radius-sm:6px; --radius-md:10px; --radius-lg:14px; --gap-md:16px;`

```css
:root {
  /* ink & surfaces */
  --bg-page: #FAFAF9;      --bg-surface: #FFFFFF;   --bg-subtle: #F4F4F2;
  --bg-hover: #F0F0EE;     --track: #E9E9E6;
  --text-primary: #1A1A1D; --text-secondary: #6B6B6B; --text-tertiary: #9A9A97;
  --border: #1717171F;     --border-strong: #17171733;
  /* accent (ink) */
  --accent: #1A1A1D;       --accent-hover: #33333A; --accent-active: #000000;
  --accent-fg: #FFFFFF;    --accent-weak: #1717170F;
  /* status */
  --enabled-fg: #1E7A46;  --enabled-bg: #EAF6EE;  --enabled-border: #C6E7D2;  --enabled-dot: #2FA968;
  --testing-fg: #1B5FC4;  --testing-bg: #E9F1FE;  --testing-border: #C6DCFB;  --testing-dot: #3B82F6;
  --disabled-fg: #6B6B6B; --disabled-bg: #F1F1EF; --disabled-border: #1717171A; --disabled-dot: #A8A8A5;
  --error-fg: #B4321F;    --error-bg: #FBEDEA;    --error-border: #F0CFC8;
}

.dark {
  --bg-page: #0B0B0C;      --bg-surface: #151517;   --bg-subtle: #1C1C1F;
  --bg-hover: #212124;     --track: #2A2A2D;
  --text-primary: #F4F4F2; --text-secondary: #A4A4A6; --text-tertiary: #6E6E70;
  --border: #FFFFFF14;     --border-strong: #FFFFFF29;
  --accent: #F4F4F2;       --accent-hover: #E4E4E1; --accent-active: #FFFFFF;
  --accent-fg: #131315;    --accent-weak: #FFFFFF12;
  --enabled-fg: #7DE0A6;  --enabled-bg: #10231A;  --enabled-border: #1F4531;  --enabled-dot: #34D399;
  --testing-fg: #8FBBFF;  --testing-bg: #0F1B30;  --testing-border: #21396A;  --testing-dot: #60A5FA;
  --disabled-fg: #9A9A9C; --disabled-bg: #1C1C1F; --disabled-border: #FFFFFF14; --disabled-dot: #67676A;
  --error-fg: #F1948A;    --error-bg: #2A1512;    --error-border: #4A241E;
}
```

(8-digit hex encodes alpha, e.g. `#1717171F` = ink at ~12% — copied straight from
the `.pen` tokens so borders composite correctly over any surface level.)

---

> Be a human designer so it doesn't look like AI. With design taste.

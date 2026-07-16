# DESIGN.md

> Design system: **Proshop Control** — a quiet, editorial admin aesthetic for an eCommerce storefront and its operator tooling
> Format: React (CRA) + CSS custom properties, layered on react-bootstrap for legacy screens
> Last updated: 2026-07-16

---

## How to use this file

This document is the single source of truth for visual decisions in proshop_mern.
Use the semantic token names below in code — never raw hex. New UI (feature-flag
dashboard, admin screens) is built with scoped CSS custom properties following the
tokens defined here; the older react-bootstrap storefront screens inherit the same
palette and type scale as they are migrated.

`CLAUDE.md` references this file under **Design rules: see ./DESIGN.md**.

The look is derived from the shipped feature-flag dashboard
(`frontend/src/screens/FeatureListScreen.css`) and the `design feature.pen` source:
warm paper-white surfaces, near-black ink, monospaced data, and pill-shaped status
signals. It reads like a well-set control panel, not a SaaS template.

---

## 1. Color Palette

Semantic roles (use these names in code, not raw hex):

| Role             | Light mode                        | Dark mode                         | Hex (light / dark)          |
|------------------|-----------------------------------|-----------------------------------|-----------------------------|
| `--background`   | warm paper white, page canvas     | warm near-black canvas            | `#fafaf9` / `#131311`       |
| `--foreground`   | near-black ink, primary text      | soft paper, primary text          | `#1a1a1d` / `#f4f4f2`       |
| `--card`         | pure white surface                | raised warm charcoal              | `#ffffff` / `#1c1c1a`       |
| `--card-alt`     | subtle grey inset (thead, chips)  | floating warm charcoal            | `#f4f4f2` / `#232320`       |
| `--primary`      | near-black action (buttons, ring) | inverted paper action             | `#1a1a1d` / `#f4f4f2`       |
| `--primary-fg`   | text/icon on primary surface      | text/icon on primary surface      | `#ffffff` / `#1a1a1d`       |
| `--muted`        | secondary text, hints             | secondary text, hints             | `#6b6b6b` / `#a0a09b`       |
| `--accent`       | positive highlight (enabled/live) | positive highlight                | `#1e7a46` / `#2fa968`       |
| `--destructive`  | error, danger, destroy actions    | error, danger, destroy actions    | `#b4321f` / `#e06a56`       |
| `--border`       | hairline borders, dividers        | hairline borders, dividers        | `rgba(23,23,23,.12)` / `rgba(255,255,255,.14)` |
| `--ring`         | focus ring (= primary)            | focus ring (= primary)            | `#1a1a1d` / `#f4f4f2`       |

Supporting status scales (used by badges, kept consistent across the app):

| Status   | Foreground | Background | Border    | Dot       |
|----------|------------|------------|-----------|-----------|
| Enabled  | `#1e7a46`  | `#eaf6ee`  | `#c6e7d2` | `#2fa968` |
| Testing  | `#1b5fc4`  | `#e9f1fe`  | `#c6dcfb` | `#3b82f6` |
| Disabled | `#6b6b6b`  | `#f1f1ef`  | `rgba(23,23,23,.10)` | `#a8a8a5` |
| Error    | `#b4321f`  | `#fbedea`  | `#f0cfc8` | `#b4321f` |

Dark mode strategy: **CSS variables scoped via a `.dark` class on the app root** —
no `prefers-color-scheme` auto-switching, so the operator controls the theme.

---

## 2. Typography

Font family: **Space Grotesk** — geometric grotesque with a slight mechanical
character; carries the "control panel" tone without feeling corporate. (Deliberately
not Inter.)
Fallback: `system-ui, -apple-system, sans-serif`
Import: `https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700`

Mono font: **Geist Mono** — for feature keys, IDs, prices, percentages, and any
raw data. Import bundled with the display face:
`family=Geist+Mono:wght@400;500`
Fallback: `ui-monospace, SFMono-Regular, Menlo, monospace`

Scale:

| Step    | Size | Line-height | Letter-spacing | Weight | Usage                      |
|---------|------|-------------|----------------|--------|----------------------------|
| Display | 40px | 1.1         | -0.03em        | 700    | Landing / hero headline    |
| H1      | 28px | 1.15        | -0.021em       | 700    | Page title (`.ff-title`)   |
| H2      | 22px | 1.25        | -0.015em       | 600    | Section header             |
| H3      | 18px | 1.35        | -0.011em       | 600    | Card / state title         |
| H4      | 16px | 1.4         | -0.005em       | 600    | Subhead                    |
| Body    | 16px | 1.6         | 0              | 400    | Main content               |
| Small   | 14px | 1.45        | 0              | 400    | Table cells, secondary text|
| Caption | 12px | 1.35        | 0              | 500    | Keys, deps, metadata       |
| Overline| 11px | 1.3         | 0.055em        | 600    | Table headers (uppercase)  |
| Mono    | 14px | 1.6         | 0              | 400    | Code, data, percentages    |

---

## 3. Spacing Scale

Multiples of 8px, with a 4px micro step for icon/label gaps. No arbitrary values.

```
4px  — micro (icon + label gap, dot spacing)
8px  — xs  (tight padding, tab gaps)
16px — sm  (component inner padding, row padding-y)
24px — md  (card padding-x, section gaps, grid gutters)
32px — lg  (section padding)
48px — xl  (between major sections)
64px — 2xl (empty/error state padding)
96px — 3xl (hero sections)
```

Legacy react-bootstrap screens may still use its grid spacing; new components use
this scale exclusively.

---

## 4. Border Radius Scale

```
none: 0px      — data tables interior cells, hairline dividers
sm:   6px      — tabs, chips, code blocks, small toggles
md:   10px     — buttons, inputs, search field
lg:   14px     — cards, table container, panels
xl:   18px     — modals, popovers, drawers
full: 999px    — pills, badges, avatars, toggle tracks, range thumbs
```

---

## 5. Elevation / Shadow Approach

**Philosophy:** Depth comes from background contrast and hairline borders, not
drop shadows. Shadows appear only on genuinely floating layers (modals, popovers).

3-level elevation system:
- **Level 0 (page):** `--background` (`#fafaf9`)
- **Level 1 (card):** `--card` (`#ffffff`) + `1px solid var(--border)` — lift via surface + border
- **Level 2 (modal / popover):** `--card` + `--shadow-md` — the only shadowed layer

```css
--shadow-sm: 0 1px 2px rgba(23, 23, 23, 0.06);
--shadow-md: 0 8px 28px rgba(23, 23, 23, 0.14);
```

---

## 6. Component Patterns

### Cards
```
Background:    var(--card)
Padding:       16px 24px (rows) · 24px (panels)
Border radius: 14px (lg)
Border:        1px solid var(--border)
Overflow:      hidden (so interior rows clip to the radius)
Hover (row):   background → var(--card-alt), transition 100ms
```

### Buttons
```
Primary:   bg var(--primary), text var(--primary-fg), radius 10px, padding 10px 16px
           Hover: brightness(1.15), transition 150ms ease
Secondary: bg var(--card), border 1px solid var(--border-strong), text var(--foreground)
           Hover: bg var(--card-alt), transition 150ms
Danger:    bg var(--destructive), text #ffffff
Ghost:     bg transparent, no border, text var(--muted)
           Hover: text var(--foreground), bg var(--card-alt)
Disabled:  opacity 0.4, cursor not-allowed
Font:      14px / weight 600, inherits Space Grotesk
```

### Inputs
```
Background:    var(--card)
Border:        1px solid var(--border-strong)   (--border-strong = rgba(23,23,23,.20))
Border radius: 10px
Padding:       8px 16px
Focus:         border-color var(--ring), box-shadow 0 0 0 1px var(--ring)
Placeholder:   var(--muted-tertiary) (#9a9a97)
Icon:          leading, 16px, var(--muted-tertiary)
```

### Badges / Chips (status pills)
```
Padding:       4px 12px 4px 8px  (asymmetric to seat the dot)
Border radius: 999px (full)
Font:          12px / weight 500
Leading dot:   8px circle in the status dot color
Colors:        per status scale in §1 (bg / border / fg as a set)
```

### Tabs (segmented control)
```
Track:         bg var(--card-alt), radius 10px, padding 4px
Tab:           radius 6px, padding 8px 16px, 13px / weight 500, text var(--muted)
Selected:      bg var(--card), text var(--foreground), weight 600, 1px border var(--border)
```

### Toggle
```
Track:  40×24px, radius 999px, bg var(--track) (#e9e9e6) → var(--primary) when on
Knob:   18px circle, bg var(--card), 1px border var(--border), slides left↔right
```

---

## 7. Interactive States

| Element  | Default | Hover              | Focus                          | Active      | Loading             | Empty / Disabled          |
|----------|---------|--------------------|--------------------------------|-------------|---------------------|---------------------------|
| Button   | normal  | brightness / bg    | outline 2px var(--ring), off 2 | opacity .85 | spinner + opacity.7 | opacity .4, no-pointer     |
| Input    | normal  | border-strong      | ring 1px, border primary       | —           | —                   | bg card-alt, read-only     |
| Row/Card | normal  | bg → card-alt      | outline ring                   | —           | skeleton shimmer    | designed empty state + CTA |
| Tab      | muted   | text → foreground  | outline 2px var(--ring)        | selected    | —                   | —                          |
| Toggle   | track   | —                  | outline 2px var(--ring), off 2 | —           | skel knob           | disabled: track only       |
| Range    | track   | thumb grows        | outline 2px var(--ring), off 3 | —           | —                   | off: accent → muted        |

Empty states: every list / table / feed MUST have a designed empty state — an icon
in a circular `--card-alt` well, a title, a one-line explanation, and (where an
action helps) a single CTA. Write them as invitations, not apologies.

Error states: reuse the empty-state block with the `error` status scale on the icon
well. Say what failed and how to retry, in the interface's voice.

Loading states: skeleton shimmer (`--card-alt` → `--card` gradient, 1.4s), not a
spinner — spinners are reserved for action-triggered waits (e.g. saving a toggle).

---

## 8. Animation / Transitions

Philosophy: purposeful, never decorative. Motion confirms an action or reveals
structure; it never entertains.

```
Base transition: 150ms ease         (hover, border, background)
Fast transition: 100ms              (row hover, tab swap)
Fade in:         opacity 0 → 1, 200ms ease-out      (modals, page elements)
Slide up:        translateY(8px) → 0, 200ms ease-out (toasts, drawers)
Skeleton:        shimmer 1.4s ease infinite          (loading)
Sequence:        stagger 50ms between list items      (initial table load only)
```

NEVER: random animations, decorative parallax, transitions > 300ms.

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

Contrast requirements:
- Body text on background: ≥ 4.5:1 (WCAG AA) — `#1a1a1d` on `#fafaf9` ≈ 15:1 ✓
- Large text (18px+ / 14px+ bold): ≥ 3:1
- UI components, graphical objects (borders, dots, toggles): ≥ 3:1
- Verify with https://webaim.org/resources/contrastchecker/
- Note: `--muted-tertiary` (#9a9a97) is for decorative/hint text only — never body copy.

Keyboard navigation:
- ALL interactive elements reachable via Tab (toggles and range sliders are real
  focusable controls, not divs).
- Focus ring visible: `2px solid var(--ring)`, offset 2px (3px on range sliders).
- Skip-to-content link as the first element in `<body>`.

ARIA:
- Meaningful icons: `aria-label`; decorative icons: `aria-hidden="true"`.
- Tabs: `role="tab"` + `aria-selected`; form inputs: `<label>` or `aria-label`.
- Toggles: `role="switch"` + `aria-checked`.
- Dynamic status changes (flag toggled, traffic adjusted): `aria-live="polite"`.
- Modals: `role="dialog"`, `aria-modal="true"`, focus trap, ESC to close.

Touch targets: minimum 44×44px on mobile (pad toggles/tabs to hit this).

---

## 10. Format Declaration

```
Framework:      React 16 via Create React App (no Tailwind, no shadcn/ui)
Legacy UI:      react-bootstrap on storefront + older admin screens
New UI:         plain JSX + scoped CSS custom properties (see FeatureListScreen.css)
Token system:   CSS custom properties on a component root and .dark
Icon set:       inline SVG (Lucide-style stroke icons, 16–24px, currentColor)
```

Token setup — declare on the app/component root, override under `.dark`:
```css
.app {
  --background:   250 250 249;   /* #fafaf9 */
  --foreground:   26 26 29;      /* #1a1a1d */
  --card:         255 255 255;   /* #ffffff */
  --card-alt:     244 244 242;   /* #f4f4f2 */
  --primary:      26 26 29;      /* #1a1a1d */
  --primary-fg:   255 255 255;   /* #ffffff */
  --muted:        107 107 107;   /* #6b6b6b */
  --accent:       30 122 70;     /* #1e7a46 */
  --destructive:  180 50 31;     /* #b4321f */
  --border:       23 23 23;      /* used at 12% opacity */
  --ring:         26 26 29;      /* #1a1a1d */
}

.app.dark {
  --background:   19 19 17;      /* #131311 */
  --foreground:   244 244 242;   /* #f4f4f2 */
  --card:         28 28 26;      /* #1c1c1a */
  --card-alt:     35 35 32;      /* #232320 */
  --primary:      244 244 242;   /* #f4f4f2 */
  --primary-fg:   26 26 29;      /* #1a1a1d */
  --muted:        160 160 155;   /* #a0a09b */
  --accent:       47 169 104;    /* #2fa968 */
  --destructive:  224 106 86;    /* #e06a56 */
  --border:       255 255 255;   /* used at 14% opacity */
  --ring:         244 244 242;   /* #f4f4f2 */
}
```

Colors declared as space-separated RGB so opacity modifiers work:
`color: rgb(var(--foreground))` · `border-color: rgb(var(--border) / 0.12)`.

---

> Be a human designer so it doesn't look like AI. With design taste.

# IT Self Service — Design System

Version: 1.0 · Portal: `/ui/home` · App: SvelteKit + Tailwind base layer

This document is the source of truth for the visual language of the internal IT portal. It covers tokens, layout, component rules, responsive behaviour, accessibility, and implementation notes.

## 1. Direction

**Quiet service desk.** The portal should feel calm, credible, and fast to scan — not like a marketing dashboard or an AI-generated admin template.

Principles:

1. **One clear action per area.** A page should make the next useful action obvious.
2. **Editorial hierarchy.** Large condensed headings, quiet body copy, generous whitespace.
3. **Structure over decoration.** Borders, alignment, and type do the work. Avoid stacked shadows, glows, and decorative badges.
4. **One brand accent.** Forest green is reserved for primary actions, active states, and brand marks. Amber is used only for attention.
5. **Accessible by default.** Visible focus, readable contrast, keyboard support, and reduced-motion behaviour are part of the component contract.
6. **Public and internal are distinct.** Ticket pages stay public and keep their existing visual language. Internal portal pages use this system and require Odoo login.

The direction follows the UI/UX Pro Max result for an internal service portal: **Minimalism / Swiss style**, balanced variance, subtle motion, and standard density, adapted to the existing GSI green identity.

## 2. Color tokens

Semantic roles live in `src/design-system.css`. Do not introduce raw hex values in page components when a token exists.

| Token | Value | Usage |
| --- | --- | --- |
| `--ds-canvas` | `#f6f7f2` | App background |
| `--ds-canvas-raised` | `#fbfcf8` | Header, page heads, footer |
| `--ds-surface` | `#ffffff` | Cards, sheets, inputs |
| `--ds-surface-muted` | `#eef3ec` | Subtle grouped surfaces |
| `--ds-surface-strong` | `#e3ece5` | Strong selected surface |
| `--ds-ink` | `#162219` | Primary text |
| `--ds-ink-soft` | `#35463b` | Secondary headings and body |
| `--ds-muted` | `#647267` | Helper text, metadata |
| `--ds-muted-strong` | `#4b5a50` | Dense secondary copy |
| `--ds-border` | `#dde4da` | Default dividers and card borders |
| `--ds-border-strong` | `#c3cec1` | Input borders, stronger separation |
| `--ds-primary` | `#16452e` | Primary buttons, links, brand |
| `--ds-primary-strong` | `#0f3422` | Hover, dark hero/detail header |
| `--ds-primary-soft` | `#e7f0e9` | Icon tiles, active nav, soft badges |
| `--ds-primary-wash` | `#f0f6f1` | Hover surfaces, officer panel |
| `--ds-accent` | `#9a6726` | Rare editorial accent |
| `--ds-success` | `#2f6a46` | Approved / completed |
| `--ds-warning` | `#8a5a12` | Draft, attention, pending |
| `--ds-danger` | `#a33a2b` | Rejected, destructive, error |
| `--ds-info` | `#2c5573` | Submitted / informational |
| `--ds-ring` | `#2b7a50` | Focus ring |

Aliases such as `--forest`, `--paper`, `--ink`, `--line`, `--mint`, and `--focus` are mapped to the new tokens so older selectors inherit the corrected palette.

## 3. Typography

Fonts are bundled locally:

- **Display:** Barlow Condensed 600/700 — page titles, section headings, card titles.
- **Body/UI:** Barlow 400/500/600 — body copy, labels, buttons, metadata.

| Token | Size | Typical use |
| --- | --- | --- |
| `--ds-text-2xs` | 10.5px | Eyebrow, all-caps labels |
| `--ds-text-xs` | 11.5px | Metadata, helper text |
| `--ds-text-sm` | 12.5px | Dense UI, table headers |
| `--ds-text-base` | 14px | Buttons, form labels |
| `--ds-text-md` | 15px | Body copy |
| `--ds-text-lg` | 16px | Lead paragraphs |
| `--ds-text-xl` | 20px | Card titles, summary values |
| `--ds-text-2xl` | 26px | Section titles |
| `--ds-text-3xl` | 34px | Empty-state headings |
| `--ds-text-4xl` | 44px | Large page titles |
| `--ds-text-5xl` | 58px | Home hero (clamped) |

Rules:

- Page titles use `clamp()` and a line-height near `0.9–1.0`.
- Body copy uses line-height `1.55–1.65`.
- Uppercase is reserved for labels/eyebrows. Do not uppercase sentences.
- Use tabular/modern numerals only where comparison matters; default numerals otherwise.

## 4. Spacing

A 4/8 rhythm:

| Token | Value |
| --- | --- |
| `--ds-space-1` | 4px |
| `--ds-space-2` | 8px |
| `--ds-space-3` | 12px |
| `--ds-space-4` | 16px |
| `--ds-space-5` | 20px |
| `--ds-space-6` | 24px |
| `--ds-space-7` | 32px |
| `--ds-space-8` | 40px |
| `--ds-space-9` | 48px |
| `--ds-space-10` | 64px |
| `--ds-space-11` | 80px |

Use spacing tokens for padding, gaps, and vertical rhythm. Avoid arbitrary values unless matching an existing native control.

## 5. Layout and grid

- Container: `--ds-container: 1200px`.
- Global horizontal padding: `clamp(20px, 3vw, 32px)`.
- Header height: `64px` desktop, `60px` compact.
- Home hero: 2 columns on wide screens, 1 column below `1024px`.
- Service directory: 2 columns ≥ `681px`, 1 column below.
- Forms: main sheet + aside at ≥ `901px`; stacked below.
- Detail: main content + aside at ≥ `901px`; aside becomes a 2-column grid on tablet and 1 column on phone.
- Content width should stay predictable; long prose is capped with `ch` measures (48–62ch).

Breakpoints:

| Breakpoint | Behaviour |
| --- | --- |
| `1024px` | Home hero and lower section collapse to one column |
| `900px` | Navigation moves to a second row; forms/details stack |
| `680px` | Service cards stack; dense tables become horizontally scrollable; header compacts |

## 6. Shape and elevation

| Token | Value | Usage |
| --- | --- | --- |
| `--ds-radius-xs` | 2px | Tiny tags |
| `--ds-radius-sm` | 4px | Buttons, inputs, icon tiles |
| `--ds-radius-md` | 8px | Cards, sheets, panels, modal |
| `--ds-radius-lg` | 12px | Large feature surface (rare) |
| `--ds-radius-pill` | 999px | Status pills and counts |

- Default shadow is `none`. Use `--ds-shadow-xs` for subtle lifts and `--ds-shadow-md` for modals only.
- Do not use offset/solid “neo-brutalist” shadows.
- Cards should normally be defined by a 1px border, not a shadow.

## 7. Core components

### Buttons

- `.btn` — base, 42px minimum height, 4px radius, 14px/600.
- `.btn-primary` — forest fill, white text; one primary action per view.
- `.btn-secondary` — white fill, border; secondary action.
- `.btn-ghost` — outline on dark/hero surfaces.
- `.btn-sm` — 34px for inline actions.

Rules: descriptive labels, no icon-only buttons unless an accessible name is provided, visible focus ring, disabled state must remain legible.

### Inputs and fields

- `.input`, `textarea.input`, `select.input` — 44px minimum height, 4px radius.
- `.field-label`, `.field-hint`, `.field-error` — label, helper, and error patterns.
- `.field-row` — shared vertical field block used by `FieldRow.svelte`.
- Errors use text + semantic color; never color alone.

### Surfaces

- `.form-sheet` — main form surface with a 3px green top rule.
- `.aside-card` — supporting context; `.aside-card-soft` for green-tinted guidance.
- `.detail-card` — detail-page section card.
- `.activity-panel`, `.officer-panel` — home dashboard panels.
- `.home-quick` — dark green quick-action panel; only one per page.

### Page headers

- `.page-head` — light editorial header for forms and activity pages.
- `.detail-head` — dark forest entity header for a single document; status and actions sit in this band.
- `.eyebrow`, `.crumbs`, `.page-head-lede`, `.detail-subtitle` — hierarchy helpers.

### Status

`StatusBadge.svelte` renders text plus a dot/pill. Status labels are always written out; color is reinforcement only. Approved/success uses green, submitted/info blue, draft/pending amber, rejected/danger red.

### Home service cards

`ServiceCard.svelte` renders `.hm-service` on `/ui/home`:

- 44px icon tile, 16px title, one-line description, optional lock icon.
- The whole card is a button; keyboard and pointer behave the same.
- Locked cards show only a lock icon with a hidden accessible label (`Perlu login` or `Data karyawan belum terhubung`).
- No kicker, footer note, or second CTA inside the card.

### Data tables

- `.line-table-wrap` owns horizontal scrolling; `.line-table` has a minimum width for numeric comparison.
- Keep table headers short and uppercased at 10.5–11px.
- On phones, horizontal scroll is intentional and contained inside the card. Never let the table expand the page viewport.
- Primary cell text is strong; supporting text is small and muted.

### Modal

- `.modal-card` uses 8px radius, `--ds-shadow-md`, and a green top rule.
- Dialog must have `role="dialog"`, `aria-modal="true"`, a labelled title, focus entry, Escape close, and focus return.
- Backdrop color is a translucent forest, not pure black.

### Signature and lookup

- `SignaturePad.svelte` keeps the existing pointer/touch drawing behaviour and exported data.
- `SearchSelect.svelte` keeps the accessible combobox pattern: label, input, listbox, keyboard navigation, clear action, empty state.
- Do not replace these with native-free text fields.

### Icons

- Use `Icon.svelte` (inline SVG, `currentColor`, optional `<title>`).
- No emoji, Unicode arrows, or font glyphs as functional icons.
- Decorative icons use `aria-hidden="true"`.

## 8. Reusable Svelte components

| Component | Responsibility |
| --- | --- |
| `Icon.svelte` | Shared 24px-grid inline SVG icon set |
| `ServiceCard.svelte` | Employee service entry point |
| `FormShell.svelte` | Page header + form layout + aside |
| `FieldRow.svelte` | Label, required mark, hint, error wrapper |
| `SearchSelect.svelte` | Accessible async lookup combobox |
| `SignaturePad.svelte` | Pointer/touch signature capture |
| `StatusBadge.svelte` | Semantic state pill |
| `Spinner.svelte` | Loading indicator |

Use these before creating a new one-off component. Page files should compose components and domain logic; shared visual patterns belong in the design system.

## 9. Content and tone

- Use short, direct Indonesian: “Permintaan Aset”, “Kirim permintaan”, “Lihat semua”.
- Prefer verbs for actions and nouns for destinations.
- Explain consequences: draft vs submitted, who approves, what happens to stock.
- Avoid vague labels such as “Proses”, “Submit”, “OK”.
- Keep the public ticket wording separate from internal workflow wording.

## 10. Accessibility contract

- Target WCAG 2.2 AA for text and UI contrast.
- Every interactive element has a visible `:focus-visible` ring using `--ds-ring`.
- Pointer targets are at least 42–44px; compact inline controls are at least 34px.
- Inputs always have a programmatic label. Required fields show a visible `*` and are validated in text.
- Dialogs trap/return focus, close on Escape, and have a labelled title.
- Tables are scrollable containers; page-level horizontal overflow is a bug.
- Motion is limited to 180ms colour/border/transform transitions. `prefers-reduced-motion` disables non-essential motion.
- Do not communicate state through colour alone.
- Do not remove focus outlines without an equally visible replacement.

## 11. Responsive rules

- Test at `375`, `390`, `768`, `1024`, `1280`, and `1440`.
- The page must never scroll horizontally. Inner scrollers (tabs, line tables) may scroll horizontally.
- Navigation wraps to a second row and scrolls horizontally on narrow screens.
- Forms stack, with the submit action remaining reachable without horizontal scrolling.
- Detail headers keep the entity name, status, and download actions visible; buttons may wrap.
- Home cards stack, and the officer section appears before activity on narrow screens.

## 12. Implementation notes

- Tokens and new primitives: `src/design-system.css`.
- Import order in `src/routes/+layout.svelte`: `app.css` → `portal.css` → `design-system.css` → `portal-theme.css` → `portal-app.css`. The refreshed theme is intentionally last so tokens and component overrides are authoritative.
- `portal.css` retains page-specific legacy selectors that the design system has not replaced yet. New work must use design-system tokens/classes; do not copy legacy hard-coded values.
- Login uses `src/lib/login.css`; the shared `portal-theme.css` and `portal-app.css` supply its tokens and global base. Home and signed-in pages are light, utility-first surfaces and no longer use the dark brand treatment.
- Keep `/ui/ticket` untouched. It has its own public visual language and routing.
- Do not change API contracts, Odoo ACLs, document states, signatures, PDF/Excel generation, or stock behaviour while editing presentation.

## 13. Do / Don't

**Do**

- Use one primary action per section.
- Use borders and whitespace before shadows.
- Use semantic tokens and the shared components.
- Keep the green identity but let typography lead.
- Test keyboard paths and mobile widths before shipping.

**Don't**

- Add gradients, glass panels, or neon accents.
- Stack multiple cards inside cards.
- Use emoji or Unicode arrows as icons.
- Turn every metric into a dashboard tile.
- Introduce a second accent colour for decoration.
- Change backend behaviour to make a visual idea work.

## 14. Portal refresh

Scope: all `/ui/home` routes (`home`, `login`, forms, requests, detail) and the public `/ui/ticket` app. The refreshed language now replaces the v1 look across these surfaces.

- **Type:** Inter 400–700, self-hosted (`src/lib/fonts/inter-latin-var.woff2`). Fallback `Segoe UI, system-ui`.
- **Palette:** canvas `#f7f9fc`, surface `#ffffff`, surface muted `#f1f5f9`, ink `#111827`, secondary `#475569`, muted `#64748b`, border `#e2e8f0`, primary `#3f7a1c`, primary soft `#eef7e6`.
- **Shape:** 10px cards, 8px controls, 1px borders. No gradients, no decorative shadows, no stacked cards.
- **Home structure:** one short intro with two actions, four service cards, activity list for signed-in users, and officer menu only for IT officers. No marketing hero, quick-action duplicate, or long explanatory paragraphs.
- **Login structure:** one centered card on the light canvas, short labels, password visibility toggle, and a single return link.
- **Forms, requests, detail:** existing markup is retained and re-skinned through shared tokens and `src/lib/portal-app.css`. Page headers are light, form sheets and detail cards are white bordered surfaces, and mobile tabs wrap instead of hiding content.
- **Ticket app:** `frontend/helpdesk/src/app-theme.css` applies the same tokens, header, cards, statuses, and ticket timeline. The public home is a short intro plus a lookup card and three steps.
- **Files:** `src/lib/portal-theme.css` (tokens, font), `src/lib/portal-app.css` (shared signed-in shell), `src/lib/home.css` (home page), `src/lib/login.css` (login), and `frontend/helpdesk/src/app-theme.css` (ticket app).

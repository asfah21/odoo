# IT Self Service — Design System

Version 2.0 · Portal `/ui/home` · SvelteKit + Tailwind base

This document is the source of truth for the visual language of the internal IT portal. It covers tokens, layout, components, content, accessibility, and implementation.

## 1. Direction

**Quiet operations.** The portal should feel like a well-made internal tool: calm, credible, and fast to scan. It is not a marketing page and not a dashboard template.

Principles:

1. **One clear action per area.** Each section makes the next useful action obvious.
2. **Structure over decoration.** Borders, alignment, and typography carry the hierarchy. No gradients, glows, or stacked shadows.
3. **One accent.** Green is reserved for primary actions, links, active states, and the brand mark.
4. **Compact but calm.** Standard density: 42px controls, 56px table rows, 8px card radius.
5. **Accessible by default.** Visible focus, readable contrast, keyboard support, and reduced-motion behaviour are part of the contract.
6. **Public and internal share one app.** Ticket pages at `/ui/home/ticket` use the same shell, tokens, and components, but need no login. Authentication gates only the internal portal routes.

The visual identity comes from the reference in `ximg/`: green `#3F7A1C`, soft green surfaces, slate text, hairline borders, and a cool canvas. We borrow its structure — top bar, title band, white cards, compact filters, pill statuses, aside — not its raw dimensions.

## 2. Colour tokens

Tokens live in `src/app.css`. Components must not introduce raw hex values when a token exists.

| Token | Value | Usage |
| --- | --- | --- |
| `--ui-canvas` | `#F4F7FA` | App background |
| `--ui-surface` | `#FFFFFF` | Cards, sheets, inputs |
| `--ui-surface-muted` | `#F1F5F9` | Table heads, read-only fields, segmented tracks |
| `--ui-surface-hover` | `#F8FAFC` | Row and card hover |
| `--ui-ink` | `#111827` | Primary text |
| `--ui-ink-soft` | `#475569` | Secondary text and labels |
| `--ui-muted` | `#5A6A7E` | Metadata and helper text (≥4.5:1 on all surfaces) |
| `--ui-border` | `#E2E8F0` | Dividers and card borders |
| `--ui-border-strong` | `#CBD5E1` | Input borders and stronger separation |
| `--ui-primary` | `#3F7A1C` | Primary buttons, links, brand |
| `--ui-primary-hover` | `#356916` | Hover and active text |
| `--ui-primary-soft` | `#EEF7E6` | Icon tiles, active nav, soft badges |
| `--ui-primary-border` | `#D7EAC6` | Soft card border |
| `--ui-primary-wash` | `#F7FBF3` | Tinted supporting card |
| `--ui-info` / `--ui-info-soft` | `#2462AF` / `#EFF6FF` | Submitted, informational |
| `--ui-success` / `--ui-success-soft` | `#2F6A46` / `#ECFDF3` | Approved, done |
| `--ui-warning` / `--ui-warning-soft` | `#92400E` / `#FEF3C7` | Draft, pending, attention |
| `--ui-danger` / `--ui-danger-soft` | `#B91C1C` / `#FEE2E2` | Rejected, destructive, errors |

Status is never communicated by colour alone. Every badge includes text.

## 3. Typography

**Inter** variable, self-hosted in `src/lib/fonts/inter-latin-var.woff2`, weights 400–700. Fallback: Segoe UI, system-ui.

| Token | Size | Usage |
| --- | --- | --- |
| `--ui-text-xs` | 11.5px | Table heads, eyebrows, compact labels |
| `--ui-text-sm` | 12.5px | Metadata, helper text, secondary UI |
| `--ui-text-md` | 13.5px | Body, inputs, buttons, table cells |
| `--ui-text-lg` | 14.5px | Service-card titles |
| `--ui-text-xl` | 17px | Section headings |
| `--ui-text-2xl` | 24px | Login and mobile page titles |
| `--ui-text-3xl` | 28px | Page titles (24px below 760px) |

Rules:

- Line height: headings 1.2–1.35, body 1.5–1.6, metadata 1.4–1.45.
- Page titles use 600 weight and `-0.02em` tracking.
- Uppercase is reserved for short labels, table heads, and eyebrows. Never uppercase sentences.
- Use tabular numerals for dates, counts, and numeric table columns.
- Do not introduce sizes between the tokens above.

## 4. Spacing and layout

A 4/8 rhythm: 4, 8, 12, 16, 20, 24, 32, 40, 48, 56.

| Item | Value |
| --- | --- |
| Container | `--ui-container: 1120px` |
| Page gutter | `clamp(20px, 3vw, 32px)` |
| Header | 60px desktop; static two-row layout below 760px |
| Page head | 26px top, 28px bottom |
| Section rhythm | 32px between sections, 56px before the footer |
| Card padding | 16–20px |
| Grid gap | 12px cards, 16–20px fields |

- The header, page head, content, and footer share the same container.
- Long prose is capped at 62ch.
- Forms use `main + 300px aside` above 980px and stack below.
- No page-level horizontal overflow. Inner scrollers are allowed only for wide line tables.

## 5. Shape and elevation

| Token | Value | Usage |
| --- | --- | --- |
| `--ui-radius-sm` | 6px | Buttons, inputs, icon tiles |
| `--ui-radius-md` | 8px | Cards, sheets, tables |
| `--ui-radius-lg` | 10px | Modal and login card |
| pill | 999px | Status badges, account chip |

- Borders define surfaces. Shadows are limited to dropdowns and modals (`--ui-shadow-md`).
- Do not stack cards inside cards.
- No hard-offset or coloured shadows.

## 6. Components

### App shell

- `.site-head` sticky on desktop, static below 760px.
- Brand: 30px green mark, product name, `GSI` divider.
- Navigation: Beranda, Aktivitas, Tiket IT. Active item uses a soft green pill.
- Account: avatar, name, role (`Tim IT` or `Karyawan`), logout.
- Footer: brand, three links, site note.

### Page header

`PageHeader.svelte` renders breadcrumb, title, optional status slot, lede, and action slot. All top-level pages use it so the title band is identical.

### Buttons

- `.btn` 42px, 6px radius, 13.5px/600.
- `.btn-primary` green fill; one per view.
- `.btn-secondary` white with border.
- `.btn-danger-ghost` for destructive actions such as “Tolak”.
- `.btn-sm` 34px for inline and header actions.
- Disabled state keeps legible text and a not-allowed cursor.

### Fields

- Labels always sit above the control, at 12.5px/500.
- `.input` 42px; textarea min 96px; `.input-compact` 34px inside tables.
- Focus: green border plus a 3px soft ring.
- Read-only fields use `--ui-surface-muted`.
- Errors are text plus a red border (`.has-error`); never colour alone.
- Required fields show a visible `*`.

### Status

`StatusBadge.svelte` renders a dot plus text. Tones: info (submitted), warning (draft/pending), success (approved/done), danger (rejected), neutral (closed).

### Activity list

- Header row 11.5px uppercase, 600 weight.
- Rows are full-width buttons with a 1px divider, hover surface, and arrow.
- Columns: Dokumen, Jenis, Tanggal, Status.
- The type filter uses a labelled native select with counts in the option labels.
- Below 760px, headers hide and each row becomes a compact card with the status at the top right.

### Service cards

- 2 columns above 760px, 1 column below.
- 38px icon tile, 14.5px title, 12.5px description.
- Locked cards show a neutral “Masuk” or “Belum terhubung” badge. The whole card remains the access point.

### Forms

- `.form-sheet` white surface, 8px radius, section blocks separated by hairlines.
- `FormShell.svelte` handles the page header, required note, submit actions, and error summary.
- The error summary sits above the actions and receives focus after a failed submit.
- The aside contains supporting cards only; it is not wrapped in another card.
- Draft and submit are distinct: “Simpan draf” never submits.

### Detail

- Header uses `PageHeader`, with the status badge next to the document number.
- Info grids use a two-column definition layout, one column below 760px.
- Tables keep numeric columns right-aligned with tabular numerals.
- Below 760px, line tables become stacked cards with labels; no horizontal scrolling for editable rows.
- Officer actions sit in the aside; destructive actions use the danger-ghost variant.

### Modal

- 520px max width, 10px radius, one shadow, dimmed backdrop.
- `role="dialog"`, `aria-modal`, labelled title, Escape close, focus trap, and focus return.
- On phones, the modal becomes a bottom sheet.

### Signature, lookup, spinner

- `SignaturePad.svelte` keeps pointer/touch drawing; ink uses the primary text colour.
- `SearchSelect.svelte` is an accessible combobox with label, listbox, keyboard navigation, clear action, and a vector search icon.
- `Spinner.svelte` uses a single tokenised animation and respects reduced motion.

## 7. Content and tone

- Use short, direct Indonesian. Sentence case for sentences and status labels.
- Prefer verbs for actions: “Kirim permintaan”, “Simpan draf”, “Unduh PDF”.
- Use consistent terms: Permintaan, Laporan, Serah Terima, Pengembalian, Draf, Tim IT.
- Avoid jargon: no “Fulfill material”, “Handover”, “Consumable”, “Asset tag”, or “Odoo” in user-facing copy.
- Empty states explain what will appear and offer one action.
- Error messages say what failed and what to do next. Do not show the same error twice.
- Never change stored values, status codes, or business meaning when polishing copy.

## 8. Accessibility contract

- Target WCAG 2.2 AA.
- Every interactive element has a visible `:focus-visible` ring.
- Controls are at least 34px; primary controls are 42px.
- Icons are decorative unless they carry meaning; icon-only controls need an accessible name.
- Filters use `aria-pressed`; the account and navigation expose the current page.
- The sticky header is offset with `scroll-padding-top` so focused content is not obscured.
- Modals trap focus, close on Escape, and return focus.
- Motion is limited to 150ms colour/border changes. Reduced motion is respected.

## 9. Responsive rules

| Breakpoint | Behaviour |
| --- | --- |
| `980px` | Form and detail layouts stack; asides become auto-fit grids |
| `860px` | Activity columns tighten |
| `760px` | Header becomes static and two-row; page title drops to 24px; action buttons share the width; tables become cards; line tables stack |
| `480px` | 16px gutters; modal becomes a bottom sheet; compact account |
| `360px` | Brand word and account name hide |

Test at 375, 390, 768, 1024, 1280, and 1440. The page must never scroll horizontally.

## 10. Implementation

- Shared styles are loaded once in `src/routes/+layout.svelte`:
  1. `src/app.css` — Tailwind, font, tokens, reset, frame, shell.
  2. `src/lib/styles/components.css` — shared components.
  3. `src/lib/styles/pages.css` — page composition and responsive rules.
- Ticket-only components live in `src/lib/styles/ticket.css`, loaded by
  `src/routes/ticket/+layout.svelte`.
- Do not add page-specific override layers. Add a token or a component rule in the shared files.
- Reusable components live in `src/lib/components/`:
  `PageHeader`, `ServiceCard`, `StatusBadge`, `FieldRow`, `FormShell`, `SearchSelect`, `SignaturePad`, `Spinner`, `Icon`, plus `ticket/LookupForm` and `ticket/StatusRail`.
- Keep API contracts, permissions, routing, document states, signatures, and stock behaviour untouched when editing presentation.
- Ticket pages live under `src/routes/ticket` and are served at `/ui/home/ticket`; they reuse the internal shell without requiring a session.

## 11. Do / Don't

**Do**

- Use one primary action per view.
- Use borders and whitespace before shadows.
- Reuse the shared components and tokens.
- Keep the green identity, but let typography and alignment lead.
- Test keyboard paths and all breakpoints before shipping.

**Don't**

- Add gradients, glass panels, neon accents, or emoji icons.
- Stack cards inside cards.
- Add a sixth font size or a raw hex value.
- Turn every metric into a dashboard tile.
- Change backend behaviour to make a visual idea work.

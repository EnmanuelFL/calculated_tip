---
name: Calculated Tip
description: Tonal Exposure-Record zone sheets for fast, verifiable, proportional restaurant tip distribution.
colors:
  exposure-magenta: "#b81d65"
  exposure-magenta-deep: "#981552"
  magenta-wash: "#fdf2f7"
  stone-canvas: "#f2f1ec"
  sheet-white: "#ffffff"
  recessed-stone: "#eceae3"
  header-putty: "#e2dfd5"
  stone-rule: "#c9c6bc"
  hairline-rule: "#dcd9cf"
  charcoal-ink: "#141413"
  warm-slate-ink: "#4a4842"
  placeholder-ink: "#5c5952"
  success-wash: "#e6f4ea"
  success-ink: "#14532d"
  preview-wash: "#fef3c7"
  preview-ink: "#78350f"
  danger-wash: "#fee2e2"
  danger-ink: "#7f1d1d"
  danger-rule: "#b91c1c"
typography:
  display:
    fontFamily: "Antonio, 'Segoe UI', sans-serif"
    fontSize: "1.95rem"
    fontWeight: 700
    lineHeight: 0.98
    letterSpacing: "0.015em"
  headline:
    fontFamily: "'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace"
    fontSize: "0.82rem"
    fontWeight: 700
    lineHeight: 1.42
    letterSpacing: "0.06em"
  title:
    fontFamily: "'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace"
    fontSize: "1.02rem"
    fontWeight: 700
    lineHeight: 1.42
    letterSpacing: "0em"
    fontFeature: "tnum"
  body:
    fontFamily: "'IBM Plex Sans', 'Segoe UI', system-ui, -apple-system, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.42
    letterSpacing: "0em"
    fontFeature: "tnum"
  label:
    fontFamily: "'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace"
    fontSize: "0.72rem"
    fontWeight: 700
    lineHeight: 1.42
    letterSpacing: "0.05em"
    fontFeature: "tnum"
rounded:
  sm: "0px"
  md: "0px"
spacing:
  2xs: "4px"
  xs: "6px"
  sm: "8px"
  md: "10px"
  lg: "12px"
  xl: "14px"
  2xl: "16px"
  3xl: "20px"
components:
  button-primary:
    backgroundColor: "{colors.charcoal-ink}"
    textColor: "{colors.sheet-white}"
    rounded: "{rounded.sm}"
    padding: "8px 14px"
    height: "38px"
  button-primary-hover:
    backgroundColor: "#292926"
  button-secondary:
    backgroundColor: "{colors.header-putty}"
    textColor: "{colors.charcoal-ink}"
    rounded: "{rounded.sm}"
    padding: "8px 14px"
    height: "38px"
  button-secondary-hover:
    backgroundColor: "#d8d4c8"
  button-small:
    backgroundColor: "{colors.header-putty}"
    textColor: "{colors.charcoal-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "5px 10px"
    height: "32px"
  pill-button:
    backgroundColor: "{colors.recessed-stone}"
    textColor: "{colors.charcoal-ink}"
    rounded: "{rounded.sm}"
    padding: "5px 12px"
    height: "35px"
  pill-button-active:
    backgroundColor: "{colors.charcoal-ink}"
    textColor: "{colors.sheet-white}"
  pill-mode-active:
    backgroundColor: "{colors.exposure-magenta}"
    textColor: "{colors.sheet-white}"
  sheet:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.charcoal-ink}"
    rounded: "{rounded.md}"
    padding: "10px 14px"
  sheet-recessed:
    backgroundColor: "{colors.recessed-stone}"
    textColor: "{colors.charcoal-ink}"
    rounded: "{rounded.md}"
    padding: "10px 14px"
  input-field:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.charcoal-ink}"
    rounded: "{rounded.sm}"
    padding: "5px 10px"
    height: "35px"
  status-saved:
    backgroundColor: "{colors.success-wash}"
    textColor: "{colors.success-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 9px"
  status-preview:
    backgroundColor: "{colors.preview-wash}"
    textColor: "{colors.preview-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 9px"
  kpi-cell:
    backgroundColor: "{colors.recessed-stone}"
    textColor: "{colors.charcoal-ink}"
    padding: "8px 10px"
  kpi-cell-accent:
    backgroundColor: "{colors.magenta-wash}"
    textColor: "{colors.exposure-magenta-deep}"
    padding: "8px 10px"
---

# Design System: Calculated Tip

## Overview

**Creative North Star: "Precision Exposure Record Zone Sheets"**

Calculated Tip trades rounded SaaS utility cards for the disciplined clarity of an analog darkroom exposure log ("Hojas Zonales de Precisión"). Warm limestone paper surfaces, crisp charcoal ink partitions, and strict tabular numerals turn shift-end tip distribution into an auditable ledger where every euro per hour and every adjustment is verified at a glance.

The system relies on tonal stepping across stone neutrals—from the calibrated six-stop zone bar at the top edge down through pure white working sheets and recessed archive sheets—while confining a single Exposure Magenta accent and `-45deg` diagonal hatches to high-signal states: focus outlines, the split primary action chamber, active hour-reduction indicators, and the `Valor / hora` readout. While the early direction contract explored crisp `3px` corners, the shipped web system commits to architectural `0px` corners with `1px` and `1.5px` ink rules.

**Key Characteristics:**
- Architectural `0px` sheets and controls framed by `1px` and `1.5px` charcoal ink partitions without drop shadows.
- Calibrated six-stop top zone ramp (`Z0`–`Z8` + `M-FILT`) mirrored across both the static/local web UI and the Tkinter desktop shell.
- Single Exposure Magenta accent (`#b81d65`) paired with `-45deg` diagonal hatch patterns (`1px` stroke every `6px`–`7px`) for optical filtration cues and reduction states.
- Self-hosted condensed display (`Antonio`), geometric-humanist UI (`IBM Plex Sans`), and tabular monospace (`IBM Plex Mono`) loaded locally with zero runtime CDN requests.
- Responsive shift-closing ergonomics: `44px` minimum touch targets and `16px` input sizing at mobile viewports (`<= 600px`) to prevent pinch-zoom and mis-taps during restaurant service.

## Colors

A warm stone-and-charcoal neutral scale anchored by a single Exposure Magenta filtration accent and high-contrast semantic state washes.

### Primary
- **Exposure Magenta** (`#b81d65`): Reserved for the split primary CTA chamber (`.btn-split-filt`), the active `Reducir horas (baja)` mode pill, the `M-FILT` calibration stop and header filter chip, reduction row borders, `2px` `:focus-visible` focus rings, input carets, and text selection.
- **Deep Filtration Magenta** (`#981552`): Hover state for the split CTA filtration chamber and high-contrast foreground ink for `Valor / hora` (`#fdf2f7` surface) and `M-FILT` zone labels.
- **Pale Rose Tint** (`#fdf2f7`): Soft background wash beneath the `Valor / hora` KPI cell and active hour-reduction list entries.

### Neutral
- **Stone Canvas** (`#f2f1ec`): Global page backdrop and `<meta name="theme-color">` ground, harmonized with Tkinter `COLORS["bg"]`.
- **Sheet White** (`#ffffff`): Active working sheets (general input, weekly tier grid, adjustments, current calculation results), table bodies, and form inputs.
- **Recessed Stone** (`#eceae3`): Recessed surfaces including the top zone ramp track, header spec/meta cells, the archived `"Último reparto guardado"` sheet, KPI strip cells, currency suffix compartment, default pill buttons, and base adjustment items.
- **Header Putty** (`#e2dfd5`): Table header backgrounds, secondary and small button fills, and non-active pill hover backgrounds.
- **Stone Rule** (`#c9c6bc`): Structural borders for recessed sheets, sheet header bottom dividers, default input/select borders, and zone-stop frames.
- **Hairline Rule** (`#dcd9cf`): Subtle interior row dividers inside the weekly tiers grid and breakdown tables.
- **Charcoal Ink** (`#141413`): Primary copy, primary button and active pill fills, `1px` sheet frames, `1.5px` currency-box and table outer rules, and the `Z0` calibration anchor (with intermediate zone stops `Z2` `#3d3b36`, `Z4` `#6e6b63`, `Z6` `#a39f95`, and `Z8` `#d8d5cc` appearing exclusively in the six-stop calibration bar).
- **Warm Slate Ink** (`#4a4842`): Secondary labels, subtitles, table subtotals, zone tags, KPI captions, and empty-table hints.
- **Placeholder Ink** (`#5c5952`): Input placeholder text (`"Ingresa el total de propina"`).

### Semantic
- **Success Wash / Ink** (`#e6f4ea` / `#14532d`, `#166534` border): Applied exclusively to `"Guardado como último reparto"` status badges.
- **Preview Wash / Ink** (`#fef3c7` / `#78350f`, `#92400e` border): Applied exclusively to `"Vista previa (sin guardar)"` status badges so unsaved previews cannot be confused with persisted records.
- **Danger Wash / Ink / Rule** (`#fee2e2` / `#7f1d1d` / `#b91c1c`): Reserved for the dismissible validation `.alert-banner`.

### Named Rules
**The Single-Filtration Accent Rule.** Exposure Magenta (`#b81d65`) never decorates passive headings, secondary buttons, or empty chrome; it is strictly reserved for active filtration states, reduction warnings, focus rings, and the `Valor / hora` KPI.
**The Tonal Distinction Rule.** Active calculation sheets sit on Sheet White (`#ffffff`) with Charcoal Ink (`#141413`) borders, while archived historical records recede onto Recessed Stone (`#eceae3`) with Stone Rule (`#c9c6bc`) borders so managers never confuse the live calculation with the previous saved shift.

## Typography

**Display Font:** `Antonio` (weights `600`–`700`, self-hosted WOFF2; fallback `"Segoe UI", sans-serif`)
**Body Font:** `IBM Plex Sans` (weights `400`–`700`, self-hosted WOFF2; fallback `"Segoe UI", system-ui, -apple-system, sans-serif`)
**Label/Mono Font:** `IBM Plex Mono` (weights `400`, `500`, `700`, self-hosted WOFF2; fallback `ui-monospace, SFMono-Regular, monospace`)

**Character:** Condensed uppercase `Antonio` anchors the masthead like an equipment nameplate, while `IBM Plex Sans` handles Spanish prose labels and `IBM Plex Mono` enforces column-locked tabular precision across every euro amount, hour count, and technical caption.

### Hierarchy
- **Display** (`700`, `1.95rem` desktop / `1.55rem` mobile, `line-height: 0.98`, `letter-spacing: 0.015em`, uppercase): Exclusively for the `Calculated Tip` header nameplate (`<h1>`).
- **Headline** (`IBM Plex Mono` `700`, `0.82rem` desktop / `0.76rem` mobile, `letter-spacing: 0.06em`, uppercase): Sheet section titles (`<h2>`) paired with right-aligned `.zone-tag` markers.
- **Title** (`IBM Plex Mono` `700`, `1.02rem`–`1.05rem`, `tabular-nums`): High-scannability numeric figures in the four KPI strip cells and the `#tip-input` currency field.
- **Body** (`IBM Plex Sans` `400`/`600`, `0.88rem`–`1rem`, `line-height: 1.42`, `tabular-nums`): Field labels (`0.9rem`, `600`), button labels (`0.9rem`), tier labels (`0.88rem`), subtitles (`0.88rem`), and helper notes (`0.82rem`).
- **Label** (`IBM Plex Mono` `500`/`700`, `0.72rem`–`0.76rem`, `letter-spacing: 0.03em`–`0.06em`, uppercase): Table column headers, status badges, `.zone-tag` captions, `.adj-field` labels, and `.btn-small` actions (with `.zone-code`, `.kpi-label`, and mobile compact headers stepping down to `0.7rem`).

### Named Rules
**The Tabular Lock Rule.** Every numeric field, euro figure, hour value, and table cell carries `font-variant-numeric: tabular-nums` and sets numeric data columns (`Pers.`, `Horas/pers.`, `Propina c/u`, `Total grupo`) in `IBM Plex Mono` so vertical columns align down to the decimal comma.
**The Self-Hosted Asset Rule.** Web typography loads exclusively from local `docs/fonts/*.woff2` files (`Antonio`, `IBM Plex Sans`, `IBM Plex Mono`) so the calculator renders identically offline on local restaurant Wi-Fi and on GitHub Pages.

## Layout

The page opens with a full-bleed six-column `.zone-ramp` calibration strip (`grid-template-columns: repeat(6, minmax(0, 1fr))`, `6px` gap on desktop / `4px` on mobile) above a centered `.page-shell` container (`max-width: 1240px`, safe-area aware horizontal padding `20px` desktop / `10px` mobile).

Inside `.page-shell`, `.app-header` uses a three-track partitioned grid (`minmax(0, 1fr) auto auto`) holding the brand lockup, a `.header-spec` cell, and `.header-meta`. Below it, `.main-grid` splits into two asymmetric parallel columns on desktop (`minmax(0, 1.04fr) minmax(0, 0.96fr)`, `16px` gap):
- **Left Column (`1.04fr`, `10px` vertical stack):** `Datos del bote y responsable` (`162px` label column + `1fr` control column), `Empleados por jornada semanal` (4-column tier grid: `minmax(145px, 1.85fr) minmax(66px, 0.78fr) minmax(78px, 0.85fr) minmax(88px, 0.95fr)`), collapsible `Ajustes por bajas o horas extra`, and `.actions-bar`.
- **Right Column (`0.96fr`, `10px` vertical stack):** `Resultado del reparto actual` (4-column `.kpi-strip` + `.data-table` + `.results-footer`) above the recessed `Último reparto guardado (anterior)` archive sheet.

**Responsive Breakpoints:**
- **Tablet (`<= 920px`):** `.header-spec` hides and `.main-grid` collapses to a single `1fr` column while keeping form rows side-by-side.
- **Mobile (`<= 600px`):** `.form-row` stacks vertically (`1fr`), `.kpi-strip` shifts to a `2×2` grid, `.actions-bar` switches to a 2-column grid with `#btn-save` spanning full width (`grid-column: 1 / -1`), the adjustment `<details>` disclosure auto-collapses on initial load when no adjustments exist, and interactive controls enforce a `44px` minimum height with `16px` input font size.

### Named Rules
**The Parallel Audit Grid Rule.** On desktop (`> 920px`), input sheets remain anchored in the left column (`1.04fr`) and output/archive sheets in the right column (`0.96fr`) so managers can adjust people or absences while watching the hourly rate and group split update without scrolling away from the form.
**The Service-Ready Floor Rule.** At viewports `<= 600px` and coarse pointers, every tappable control enforces `min-height: 44px` (`min-width: 44px` on compact pills and alert close) and `16px` input text to eliminate mobile zoom and mis-taps.

## Elevation & Depth

This system uses **zero drop shadows** (`box-shadow` is never used). Depth and hierarchy are communicated exclusively through **surface tone**, **border weight**, and **surface hatching**:
- **Foreground Active Layer:** Sheet White (`#ffffff`) bounded by `1px solid #141413` marks active data-entry and live-result sheets.
- **Recessed / Auxiliary Layer:** Recessed Stone (`#eceae3`) bounded by `1px solid #c9c6bc` pushes historical records (`.sheet-recessed`) and inset containers (`.zone-ramp`, `.kpi-strip`) behind the active foreground.
- **Structural Anchor Weight:** Critical ledger boundaries—the currency box (`.input-with-suffix`) and outer top/bottom edges of `.data-table` / `.meta-table`—step up to `1.5px solid #141413`.
- **Motion Confirmation:** Calculating or previewing triggers `exposure-settle` (`200ms cubic-bezier(0.23, 1, 0.32, 1)` translating `4px` upward from `opacity: 0.4`), while new error banners and adjustment rows enter via `@starting-style` (`160ms`), all clamped to `0.01ms` under `prefers-reduced-motion: reduce`.

### Named Rules
**The Zero-Shadow Rule.** Depth is strictly tonal and structural: use white vs. recessed stone fills and `1px`/`1.5px` ink rules instead of `box-shadow` elevation.

## Shapes

Every surface, button, pill, input, badge, and table container uses **razor-sharp `0px` corners** (`--radius-sm: 0px`, `--radius-md: 0px`). Structural continuity relies on contiguous shared borders rather than floating rounded cards:
- Partitioned containers (`.app-header`, `.input-with-suffix`, `.btn-split`, `.kpi-strip`) fuse sub-compartments internally with `1px solid #141413` vertical or horizontal dividers.
- Three repeating `-45deg` diagonal hatch textures define system states without extra colors: subtle charcoal hatch (`rgba(20, 20, 19, 0.1)` over `7px`) for neutral adjustments, soft magenta hatch (`rgba(184, 29, 101, 0.12)` over `7px`) for `Valor / hora` and reduction items, and crisp white hatch (`rgba(255, 255, 255, 0.16)` over `6px`) over solid Exposure Magenta inside the calibration chip, split-button chamber, and active `Reducir` pill.

### Named Rules
**The Zero-Radius Ledger Rule.** Every container, input, badge, and button stays square at `0px` radius so adjacent compartments butt together along crisp `1px` ink seams.

## Components

Controls combine tactile `0.97` active press scale and sharp `2px solid #b81d65` (`outline-offset: 2px`) keyboard focus rings with zero-radius precision.

### Buttons
- **Shape:** Square corners (`0px` radius) with `1px solid #141413` border and `touch-action: manipulation`.
- **Primary (Split CTA `.btn-split`):** Charcoal Ink (`#141413`) text chamber (`padding: 8px 14px`, `min-height: 38px` desktop / `44px` mobile) paired with a `38px` right-hand Exposure Magenta (`#b81d65`) chamber overlaid with `-45deg` light hatching (`--hatch-magenta-light`) and a `14px` square-cap inline SVG arrow.
- **Hover / Focus:** On fine pointers, `.btn-split-text` shifts to `#292926` and `.btn-split-filt` deepens to Deep Filtration Magenta (`#981552`); keyboard focus renders a `2px solid #b81d65` outline at `2px` offset; disabled buttons drop to `opacity: 0.45`.
- **Secondary & Small Mono:** `.btn-secondary` fills with Header Putty (`#e2dfd5`, hover `#d8d4c8`) at `min-height: 38px`; `.btn-small` sets `IBM Plex Mono` `0.76rem` uppercase bold (`padding: 5px 10px`, `min-height: 32px` desktop / `44px` mobile).

### Chips
- **Style:** Pill selector buttons (`.pill-btn`) use `0px` radius, `1px solid #141413` border, Recessed Stone (`#eceae3`) fill, and `5px 12px` padding (`min-height: 35px` desktop / `44px` mobile). Compact tier pills (`.compact-pills`) use `IBM Plex Mono` `0.8rem` at `4px 8px` (`min-height: 30px` desktop / `44px` mobile).
- **State:** Active manager/tier pills invert to solid Charcoal Ink (`#141413`) with white text (`font-weight: 700`). Active adjustment mode pills (`.mode-pills .pill-btn.active`) switch to Exposure Magenta (`#b81d65`), adding `-45deg` light hatching when `data-mode="reducir"` is active.
- **Status Badges & Zone Tags:** `.zone-tag` uses inline `IBM Plex Mono` `0.72rem` uppercase muted ink (`#4a4842`) with a `13px` chevron SVG inside `<details>`. `.status-badge` uses `3px 9px` padding with semantic success (`#e6f4ea` / `#14532d`) or preview (`#fef3c7` / `#78350f`) colors.

### Cards / Containers
- **Corner Style:** Sharp `0px` corners (`--radius-md: 0px`).
- **Background:** Sheet White (`#ffffff`) for active sheets; Recessed Stone (`#eceae3`) for `.sheet-recessed`.
- **Shadow Strategy:** None (see Elevation & Depth).
- **Border:** `1px solid #141413` on active sheets, `1px solid #c9c6bc` on recessed sheets; internal `.sheet-head` divider uses `1px solid #c9c6bc` (collapsing cleanly when `details.adj-sheet` is closed).
- **Internal Padding:** `10px 14px` on desktop, `9px 10px` on mobile (`<= 600px`).

### Inputs / Fields
- **Style:** `0px` radius, `1px solid #c9c6bc` border, Sheet White (`#ffffff`) fill, `IBM Plex Mono` `0.92rem` (`16px` on coarse pointers and mobile `<= 600px`), `5px 10px` padding, `min-height: 35px` desktop / `44px` mobile. `<select>` switches to `IBM Plex Sans` `500`.
- **Framed Currency Input (`.input-with-suffix`):** `1.5px solid #141413` outer frame partitioned into a `1fr` bold `1.05rem` mono input and a `44px` Recessed Stone (`#eceae3`) `€` cell separated by a `1px solid #141413` vertical rule.
- **Focus:** Standard inputs shift border to Charcoal Ink (`#141413`) and display a `2px solid #b81d65` `:focus-visible` ring; `.input-with-suffix:focus-within` moves the `2px` magenta focus ring to the shared outer frame.

### Zone Ramp & Architectural Header
- Full-width `.zone-ramp` sits flush at the top edge displaying six bordered swatches (`Z0`, `Z2`, `Z4`, `Z6`, `Z8`, `M-FILT`) above `.app-header`, which partitions the `Antonio` title + subtitle, `.header-spec` system readout, and `.header-meta` containing the `14px × 14px` hatched magenta `.filter-chip` and uppercase mono `#mode-badge`.

### KPI Strip & Breakdown Tables
- **KPI Strip (`.kpi-strip`):** Four equal cells (`1px solid #141413` grid) in Recessed Stone (`#eceae3`), elevating the third cell (`Valor / hora`) with Pale Rose Tint (`#fdf2f7`), `-45deg` magenta hatch (`--hatch-magenta`), and Deep Filtration Magenta (`#981552`) value ink. Collapses to `2×2` at `<= 600px`.
- **Tables (`.data-table`, `.meta-table`):** `1.5px solid #141413` top and bottom outer rules (no left/right outer box), Header Putty (`#e2dfd5`) `th` row with `1px solid #141413` bottom border, and Hairline Rule (`#dcd9cf`) row separators with `8px 10px` desktop / `6px 4px` mobile padding.

### Adjustment List & Alert Banner
- **Adjustment Items (`.adj-item`):** Recessed Stone (`#eceae3`) with `-45deg` ink hatch (`--hatch-ink`) and `1px solid #141413` border; reduction items (`.adj-reduce`) shift to Pale Rose Tint (`#fdf2f7`), `--hatch-magenta`, and `1px solid #b81d65` border, entering via `@starting-style`.
- **Alert Banner (`.alert-banner`):** Danger Wash (`#fee2e2`), Danger Ink (`#7f1d1d`), `1px solid #b91c1c` border, `8px 12px` padding, and square-cap `14px` close SVG button (`32px` desktop / `44px` mobile).

## Do's and Don'ts

### Do:
- **Do** enforce `0px` radius (`--radius-sm` and `--radius-md`) and `1px` or `1.5px` Charcoal Ink (`#141413`) partitions across every sheet, input, button, and table boundary.
- **Do** preserve `font-variant-numeric: tabular-nums` and `IBM Plex Mono` on every euro amount, hour figure, KPI value, and numeric table column (`Pers.`, `Horas/pers.`, `Propina c/u`, `Total grupo`).
- **Do** restrict Exposure Magenta (`#b81d65`) and `-45deg` diagonal hatches to high-signal roles: the split CTA filtration chamber, active reduction state, `Valor / hora` cell, focus rings, and calibration chip.
- **Do** use Deep Filtration Magenta (`#981552`) whenever accent text appears on Pale Rose Tint (`#fdf2f7`) or small zone labels to preserve high daylight legibility.
- **Do** enforce the `44px` minimum interactive target floor and `16px` input font size under `@media (max-width: 600px)` and `@media (pointer: coarse)`.
- **Do** use crisp inline SVGs (`stroke-linecap="square"`) and self-hosted WOFF2 fonts from `docs/fonts/` with zero external network dependencies.

### Don't:
- **Don't** add `box-shadow` elevation or rounded SaaS card radii (`4px`–`16px`) to sheets, buttons, pills, or inputs.
- **Don't** introduce secondary accent hues (blues, teals, or oranges) that compete with the single Exposure Magenta (`#b81d65`) filtration channel.
- **Don't** render the archived `"Último reparto guardado"` sheet on Sheet White (`#ffffff`); keep it on Recessed Stone (`#eceae3`) with Stone Rule (`#c9c6bc`) borders to separate history from live calculation.
- **Don't** use numeric step prefixes (`1.`, `2.`, `3.`) in web sheet headings or allow `"Vista previa (sin guardar)"` to reuse the green saved badge colors.
- **Don't** ship external Google Fonts stylesheets, icon font packs, or raster UI icons when self-hosted `Antonio` / `IBM Plex` fonts and inline SVGs are already established.

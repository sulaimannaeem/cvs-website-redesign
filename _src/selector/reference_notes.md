# CVS Product Selection Tool — reference notes

Source: https://cvs-product-selection-tool-686143674768.me-central1.run.app/ (studied Dec 2026).
Raw extracts: `reference/louvers.json`, `reference/dampers.json`, `reference/colours.json`, `reference/reference_dampers.png`.

## Architecture

- Django, server-rendered page. The whole catalogue is embedded as
  `<script id="catalogue-data" type="application/json">` and read by `app.js`.
- Two product tabs only: **Louvers** and **Dampers**.
- Client side is a faceted filter: every dropdown is rebuilt from the models that
  still match the other choices, so options that would give no result never appear.
  Changing an upstream choice resets any downstream value that became invalid and
  re-applies that category's defaults (`louver_defaults`, `damper_defaults`).
- Performance numbers (airflow, face velocity, pressure drop, free area, STC/OITC,
  sand rejection class) are computed server-side by `POST /api/select/` and are not in
  the embedded data, so they cannot be replicated in a static site.

## Louvers flow

1. Louver category checkboxes: Fixed, Sand trap, Acoustical (available); Wind-driven
   rain, Combination, Adjustable listed as not yet available. Sub-categories
   EL, SFL, SFLD, FLD (fixed), STL (sand trap), AXL (acoustic).
2. Construction: type **Formed / Extruded** → material (Formed: GI, SS304L, SS316L,
   Aluminium; Extruded: EAL) → frame thickness (1.2/1.5/2/3 mm) → blade thickness →
   max depth → blade type → bank (single/double). Defaults per category/type, e.g.
   formed fixed = GI, 1.2/1.2 mm, max depth 100; extruded = EAL, 2.0/1.5 mm.
3. Performance criteria: input method, airflow direction (intake/exhaust),
   W × H (default 1220 × 1220 mm), airflow with units L/s, m³/s, m³/h, CFM, max pressure
   drop, safety factor, min free area %.
4. Finish (Mill / PVDF / powder coat / anodised) and RAL colour picker (`colours.json`).
5. Optional construction: bird screen mesh, extended sill, aluminium filter
   (15/25/50 mm), external sleeve (thickness, length 254–1016 mm), flange size,
   angle size.
6. Sort (pressure drop, free area, velocity…) and result cards per model (16 live
   models + planned models) with depth, min size 300 × 300, water penetration m/s.

## Dampers flow

- Categories: **Commercial** — Volume control (VCD), Backdraft (NRD), Pressure relief
  (PRD); **Life safety** — Curtain fire damper static/dynamic, Multi-blade FD,
  Motorised FD, Combination fire/smoke, Smoke.
- Each type has its own select chain from `damper_construction` (99 rows): frame type →
  frame material/thickness → blade type (3V / Airfoil / curtain) → blade material and
  thickness → blade operation (parallel / opposed) → operator (quadrant / actuator) →
  actuator brand → type → power → fail position; for life safety also UL fire rating
  (1.5 h / 3 h), leakage class (I / II), elevated temperature (250 °F / 350 °F),
  fusible link temperature, mounting.
- Size limits per type (`damper_limits`), e.g. VCD 100–3000 mm, NRD/PRD 100–1016 mm,
  static fire 75–3048 mm, dynamic fire 125–1829 × 75–1829 mm, multi-blade FD
  150–914 × 150–1219 mm.
- Result cards: model code, depth, size, airflow, face velocity, pressure loss,
  material, blade type.

## What the site selector copies, and what it changes

- Same cascading principle (options computed from remaining models), but in a
  step-by-step accordion with counts on every option, and with "no preference" so
  people can skip what they don't know.
- Options that would give zero results stay visible but dimmed; picking one drops the
  conflicting earlier choices instead of silently resetting.
- Steps that do not apply to the remaining models are hidden; a step with a single
  possible value shows "Only option".
- Covers all 10 product families, not just louvers and dampers. Performance
  calculations are left out (server-side in the reference); the final card links to a
  quote request instead.

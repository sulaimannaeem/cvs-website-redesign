# CVS datasheet mining — notes

Output: `facts.json` (38 product slugs, 184 model entries). Every value is copied from PDF text, with the PDF URL in `_src`. Nothing was inferred. Where the text was ambiguous or contradictory, the value was left out.

## Conventions
- `size_min_mm` / `size_max_mm` are `[w, h]` in mm, used only where the PDF prints the mm value.
  - `size_max_mm` is the largest **single-section** size listed. Many fire dampers list different maxima by hour rating and orientation, so check the source before quoting it as a universal limit.
  - `size_max_multi_mm` is the largest multi-section assembly.
- `*_in` fields are used when only inches are stated. Ranges are kept as strings (e.g. `"4-60"`).
- `water_penetration_fpm` is the AMCA beginning point of water penetration (free-area velocity). `">1250"` means "above 1250 fpm" as printed.
- `leakage_class_def` (smoke and combination families): Class I < 8 cfm/ft² @ 4 in wg; Class II < 20 cfm/ft² @ 4 in wg.
- `_src` values starting with `local:` point to the ADNOC company-profile excerpt (`~/Downloads/Dampers ADNOC - Pages 7-13.pdf`). Those facts are marked "(profile)".

## PDFs read
- 230 PDFs were downloaded from cvshvac.com (Submittals, Data Sheets, Catalogues, Performance Data, one brochure) and saved in `/tmp/cvs_pdfs/`. All returned HTTP 200. There were no 404s.
  - Submittals: 169
  - Performance Data: 31
  - Catalogues: 26
  - Data Sheets: 3
  - Brochure: 1
- One local file was also read: `Dampers ADNOC - Pages 7-13.pdf`.
- Text extraction used pypdf (first 12 pages; fan catalogues were read in full).
- **74 files had no usable text layer and were OCR'd with macOS Vision.** None is unreadable. The OCR'd files are:
  - all rectangular, round, backdraft and pressure-relief control-damper submittals and performance sheets
  - all 12 industrial dampers (NAH-720/721, HD)
  - all fixed, adjustable, combination and wind-driven-rain louver submittals and performance sheets
  - the ADNOC profile
  - OCR values were spot-checked against the layout; OCR noise is the main residual risk in these families.
- Not read: the spec `.docx` files; product-category pages that only have a brochure (`hvac-ductwork`, `fans`, `life-safety-dampers`, `louvers`, `vav-boxes`, `access-doors`, etc.); and the duplicate doc sets under `multi-blade-fire-dampers` and `tunnel-dampers`. Those reuse the FDD-MB and NAH model codes that are already mined under `dynamic-fire-dampers` and `industrial-dampers`. They were skipped because of the ~80-new-PDF budget.

## Site / source data-quality issues
- **Duplicate PDFs behind different links:**
  - All 5 car-park jet-fan links (AUZ-ARP, AUT-ART, AUO-ARO, AZT, CGF) serve one identical PDF.
  - Both tunnel jet-fan links serve one PDF.
  - The NovAx ACN-ACW, ACP-ACG and ARN links (axial and smoke) serve the same NovAx catalogue.
  - The ZerAx AZL / AZN / AZW links serve the same ZerAx text.
  - `smoke-fans-novax-azn` actually serves the **ZerAx** catalogue.
  - The XSD-130 "performance data" PDF is the same content as its submittal.
- **Centrifugal fans:** the CAL, CNA-CNB and CND-CNF links on `centrifugal-fans` are Danish-language manual-type PDFs with no usable specs. The model facts come from the `atex-ex` catalogues, which are titled "Standard, ATEX and EX".
- **Mislabelled filenames:**
  - `fsd-af-231-3-hour-class-II…` is FSD-AF-232.
  - `fsd-3v-cr-232-3-hour-class-I…` is the 232 (Class II) model.
- **Corridor dampers:** `corridor-dampers` (FSD-3V-CR-211/212) states **1 h**. The same model codes under `3v-blade-combination-fire-smoke-dampers` state 1.5 h (211/212) and 3 h (231/232). Both are recorded as stated.
- **Rectangular silencer data sheet:** it is a fill-in template. Its numeric example (RF4C-22-22-24-3, 1500 cfm, etc.) was **not** recorded as a spec.
- **VAV submittals:** the PI-VAV submittal footers reference Metal Industries / Metalaire (OEM source documents).
- **Contradictory blade angles:** FL-D-4 shows 37° and 39°; EL-4 shows 40° and 39°. The angle was omitted for both.
- **Non-coated fire-rated ductwork (SAFE4):** the datasheet says "2 hours stability and integrity" and "SAFE4i up to 2 hours insulation", but also "up to three hours at 1200°C". The profile says up to 4 h stability & integrity and 3 h insulation. All of these are recorded as separate, labelled strings.

## Per-family gaps
- **Fire / smoke / combination dampers**
  - Actuator model, voltage and torque are not stated. Only "electric or pneumatic" is given, plus the 20 Nm requirement for the 4000 fpm @ 6 in wg high-velocity rating on SSD-AF / FSD-AF.
  - Per-hour / per-orientation size tables are only partly captured (see the `size_max_mm` convention above). The FD-MB(M) multi-section maxima list both 108x96 in and 72x48 in, and the hour rating each applies to is ambiguous, so only 2743x2438 mm was kept.
  - Pressure-drop curves were not extracted.
- **S-AFM / F/S-AFM modulating dampers:** they have submittals but are absent from the `products.json` model lists. They were added as extra models with a `_note`.
- **Ceiling dampers**
  - C-S/R-HC max size is truncated in the PDF ("16x12"), so it was omitted.
  - C-RD-HC "protection up to 15"" is ambiguous, so it was omitted.
  - C-S/R-WT(S) sizes were not captured.
  - C/D-P is not in the `products.json` models list.
- **Control dampers**
  - Leakage and pressure-drop tables were not extracted.
  - ED / ED-I diameters are inch-only; no min diameter is stated for ED.
  - DW has no velocity or pressure ratings.
- **Backdraft / PRD:** CD has no velocity or pressure ratings. RCD has a size table only.
- **Industrial dampers:** NAH ranges are as tabulated (pressure, velocity and temperature vary by size). HD-392/492 temperature ratings were not captured.
- **Louvers**
  - AFL-D-4 gives only a "max recommended free area velocity". CFL-D-4 has no water-penetration value and its max size is truncated.
  - XSD-130 has no performance data (its perf PDF duplicates the submittal).
  - Free-area % / ft² is captured only for SFL-2, XA-8.8, RD-4, SED-4 and D-HV-4.
  - STL 4.2-XT sand-effectiveness table labels are ambiguous, so they were omitted.
  - The XA-8.8 acoustical louver model is not in `products.json`.
- **Silencers**
  - Per-model insertion-loss and pressure-drop tables were not extracted.
  - Round silencer: brochure only (model families listed, no dimensions or ratings).
- **VAV:** controls / BMS detail is limited to the profile line ("multiple VAV controller brands", AHRI "in progress"). No per-size airflow range for PI units beyond the sound-table span (50-4200 cfm). No dimensions or weights.
- **Access doors:** no leakage data. RAPB / RAPW door gauge and insulation details were not stated.
- **Ductwork:** SMACNA / DW144 pressure and leakage classes are not stated numerically. Rectangular duct has no gauge table.
- **Fans**
  - Per-model airflow, thrust and pressure tables, motor kW, and sound data were not extracted. Only family envelopes were captured (diameters, m³/s, Pa, temperature class, ATEX/EX).
  - ATEX zone numbers are not stated (only "category 2G/D").

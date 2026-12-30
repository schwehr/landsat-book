# Stage 11 Multi-Model Adversarial Review (Appendix E Glossary Links)

**Date (UTC):** 2026-12-30  
**Stage:** `stage-11` (Appendix E `Links` column — NASA GCMD KMS v25.5, English Wiktionary, English Wikipedia across 464 rows)  
**Drafter Model:** `Gemini 4 Neon (High)`  
**Reviewer A (Technical & Semantic Link Adversary):** `Gemini 4 Hydrogen (High)` (`d4e40868-dd42-4e51-a00e-db093c965c22`)  
**Reviewer B (Pedagogy, Formatting & Completeness Adversary):** `Gemini Helium (High)` (`9a4b477d-5fdf-4010-a839-972990f289b0`)

## Findings Summary
- **P0 (Critical):** 1 finding (Reviewer A: `CEOS` mapped to `DataFormat` file format instead of organization) — **fixed**
- **P1 (Major):** 4 findings (Reviewer A: `FEWS NET`, `CCSDS`, `OGC` vulgar Wiktionary; Reviewer B: mixed-meaning badges on `AWS` & `TC`) — **all fixed**
- **P2 (Polish):** 8 findings (Reviewer A: 3, Reviewer B: 5) — key precision, PDF column-width tuning, `link_re` balanced-paren parser, `Wikt` secondary-reference wording, `SAR`/`ALS`, and `SLC` consistency applied

---

## P0 & P1 Findings & Dispositions

| ID | Reviewer | Term / Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P0-A1 | A | `CEOS` (`appendices/E-glossary-acronyms.qmd`) | Linked organization row to `DataFormat/c0158436-...` (legacy CEOS tape/raster file format). | **FIXED.** Removed `gcmd` link from `CEOS` (kept `[Wiki]`); added UUID to `FORBIDDEN_GCMD` in `scripts/glossary_links.py`. |
| P1-A1 | A | `FEWS NET` | Linked to `projects/b54b8b20-...` (`FLDAS` sub-project) instead of exact organization `providers/69f42e8a-...` (`FEWS-NET`). | **FIXED.** Switched to `providers/69f42e8a-e76e-41a6-99c6-564410e917c7`. |
| P1-A2 | A | `CCSDS` | Linked standards-body row to `DataFormat/2da9aa88-...`. | **FIXED.** Removed `gcmd` link from `CCSDS` (kept `[Wiki]`). |
| P1-A3 | A | `OGC` | Wiktionary page `en.wiktionary.org/wiki/OGC` opens on a vulgar Translingual ASCII-art etymology. | **FIXED.** Removed `[Wikt]` from `OGC` (kept `[GCMD]` and `[Wiki]`). |
| P1-B1 | B | `AWS`, `TC` | Unlabeled cross-meaning mixing (`AWS`: weather-station GCMD + cloud Wiki/Wikt; `TC`: telecommand Wikt + Tasseled cap Wiki). | **FIXED.** Set `Links` to `—` on both `AWS` and `TC` for strict consistency with `AOP`, `AOS`, `RF`, `RS`, `RT`. |

---

## P2 Findings & Dispositions

| ID | Reviewer | Term / Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P2-A1 | A | `SAR`, `ALS` | Add `SAR` `instruments/a37282d4-...`; upgrade `ALS` to `instruments/ff309a1a-...` (`AIRBORNE LASER SCANNER`). | **FIXED.** |
| P2-A2 | A | `RF`, `RS`, `RT` | Overloaded rows left `—` intentionally. | Kept `—` (consistent with P1-B1 policy for overloaded rows). |
| P2-B1 | B | `SLC` + intro L5 | Add overloaded-acronym policy clause to intro L5; set generic `SLC` Wikt link to `—`. | **FIXED.** |
| P2-B2 | B | Appendix E L5 | Pluralize secondary-reference disclaimer to cover both `[Wikt]` and `[Wiki]`, and add KMS revision date `2026-12-22`. | **FIXED.** |
| P2-B3 | B | Appendix E separators | Rebalance separator dashes (`[11, 16, 33, 11, 19]`) so `Ch.` doesn't wrap 7 lines and `GCMD · Wikt · Wiki` avoids dangling `·` wraps. | **FIXED** & visually verified in rendered PDF. |
| P2-B4 | B | `CCSDS`/`CEOS` | Duplicate of P0-A1/P1-A2. | **FIXED.** |
| P2-B5 | B | `scripts/glossary_links.py:284` | `link_re` truncated parenthesized Wikipedia URLs at first `)`. | **FIXED.** Replaced with balanced-parenthesis scanner `extract_badge_links()`. |

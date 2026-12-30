# Stage 6 Multi-Model Adversarial Review (Part VI: Chapters 17–19)

**Date (UTC):** 2026-12-30  
**Stage:** `stage-6` (Part VI — Global Influence, Future Architecture, People, and Chronology)  
**Drafter Model:** `Gemini 4 Neon (High)`  
**Reviewer A (Technical, Factual, Chronology & Cross-Chapter Consistency Adversary):** `Gemini 4 Hydrogen (High)` (`2c68d968-511d-46d0-9b6d-233e48d028b7`)  
**Reviewer B (Pedagogy, Completeness & Academic Style Adversary):** `Gemini Helium (High)` (`cbfd11fa-a86c-48f0-a3ec-f89d5efe8bf3`)

## Scope Reviewed
- `chapters/17-global-influence-comparisons.qmd` & `bib/ch17.bib`
- `chapters/18-future-landsat10-sli.qmd` & `bib/ch18.bib`
- `chapters/19-people-organizations-chronology.qmd` & `bib/ch19.bib`
- Cross-checks against `index.qmd`, `bib/index.bib`, Chapters 1–16, `code/ch10_radiometric_calibration.py`, and `data/satcat_landsat.json`

## Findings Summary
- **P0 (Critical):** 3 findings (Reviewer A) — **all 3 fixed**
- **P1 (Major):** 9 unique findings (Reviewer A: 5, Reviewer B: 6, 2 overlaps) — **all 9 fixed**
- **P2 (Polish):** 21 findings (Reviewer A: 6, Reviewer B: 15) — key consistency/bib/prose fixes applied; cosmetic items noted

---

## P0 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P0-1 | A | `chapters/17-global-influence-comparisons.qmd:L156` | VIIRS band-count arithmetic error (`15 VSWIR + DNB / 7 MWIR–TIR` = 23 ≠ 22). | **FIXED.** Updated to `14 VSWIR + DNB / 7 MWIR–TIR (22 total)`. |
| P0-2 | A | `chapters/17-global-influence-comparisons.qmd:L155` | MODIS band split misclassified Band 26 cirrus (`19 VSWIR / 17 MWIR–TIR`). | **FIXED.** Updated to `20 VSWIR / 16 MWIR–TIR (36 total)`. |
| P0-3 | A | `chapters/18-future-landsat10-sli.qmd:L70` | Landsat 8/9 solar array EOL power contradicted Ch. 4 & Ch. 7 (`~3.9–4.0 kW` vs. `4.3 kW`). | **FIXED.** Updated to `~4.3 kW end-of-life (EOL)`. |

---

## P1 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P1-1 | A | `chapters/17-global-influence-comparisons.qmd:L82,L156` | Suomi NPP listed as operational at Dec 30, 2026 cutoff (science ended Nov 2, 2026; deorbit started Dec 1, 2026). | **FIXED.** Updated both prose and table status. |
| P1-2 | A | `chapters/18-future-landsat10-sli.qmd:L69,L85` vs. `ch04:L27` | Landsat 10 launch mass discrepancy (`~5,000 kg` vs. `<= 4,000 kg`). | **FIXED.** Cross-referenced and reconciled both Ch. 4 and Ch. 18. |
| P1-3 | A & B | `chapters/17-global-influence-comparisons.qmd:L102` vs. `ch18:L198` | Copernicus LSTM launch year mismatch (`2028` vs. `~2029`). | **FIXED.** Harmonized both to `~2029 (earlier plans 2028)`. |
| P1-4 | A & B | `chapters/17-global-influence-comparisons.qmd:L150` | Landsat 10 phase mismatch (`pre-formulation` vs. `pre-award procurement`). | **FIXED.** Updated Ch. 17 to `Target NLT Dec 2031 (pre-award procurement / formulation)`. |
| P1-5 | A & B | `chapters/19-people-organizations-chronology.qmd:L170-183` | Master chronology omitted Ch. 6/14/18 milestones (`landsat-pds`, C1 forward-processing/retirement, L7 ESM/suspension/OSAM-1, LandsatLook Viewer, Jul–Aug 2026 final RFP). | **FIXED.** Added all missing dated rows. |
| P1-6 | B | `chapters/18-future-landsat10-sli.qmd:L28` | Internal `LST` acronym collision (*Landsat Science Team* vs. *land surface temperature*). | **FIXED.** Spelled out `Landsat Science Team`, reserving `LST` for land surface temperature. |
| P1-7 | B | `chapters/18-future-landsat10-sli.qmd` | Unexpanded first-use acronyms (`PI`, `TIRS`, `Pan`, `EOL`, `OSCAR`, `NDVI`, `ASTER`, `MODIS`, `NLT`, `ESA`, `EC`, `VNIR`, `ET`, `CNES`, `ISRO`). | **FIXED.** Expanded on first use. |
| P1-8 | B | `chapters/19-people-organizations-chronology.qmd` | Unexpanded first-use acronyms (`ETM`, `NORAD`, `L2`, `FY`, `UN`). | **FIXED.** Expanded on first use. |
| P1-9 | B | `chapters/18-future-landsat10-sli.qmd:L61` | Unexplained `Category 2, Class C` risk classification. | **FIXED.** Added explanatory footnote in `#tbl-ch18-architecture-shift` caption. |

---

## P2 Findings & Dispositions

| ID | Reviewer | Finding | Disposition |
|:---|:---|:---|:---|
| P2-1 | A & B | `bib/index.bib:L48`: `"Sustained Land Imaging"` typo in `usgs_landsat10_baseline`. | **FIXED** (`Sustainable Land Imaging`). |
| P2-2 | A | Ch. 18 `L69` L8/L9 wet mass harmonized to `~2,623–2,780 kg (L8) / 2,711 kg (L9)`. | **FIXED.** |
| P2-3 | A | Ch. 18 `L152` TES atmospheric-correction wording (`L_down,i` modeled, not removed). | **FIXED.** |
| P2-4 | B | Ch. 18 `L70` and Ch. 19 `L47` archival-gap phrasing polish; `TRISHNA` `late 2027` alignment. | **FIXED.** |
| P2-5 | A | Ch. 19 `L149` `5.51 yr` clarification; `L110` `RTX` 2020/2023 lineage clause. | **FIXED.** |
| P2-6 | A & B | Duplicate `esa_sentinel2`/`esa_sentinel2_overview` URLs, generic landing URLs in `ch19.bib`, minor prose/gloss items, `GSD` wording. | Deferred (non-blocking; tracked for Stage 8 polish). |

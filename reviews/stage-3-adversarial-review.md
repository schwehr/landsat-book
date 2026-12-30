# Stage 3 Multi-Model Adversarial Review (Part III: Chapters 8–10)

**Date (UTC):** 2026-12-30  
**Stage:** `stage-3` (Part III — Sensor Systems, Optics, Cryogenics, and Radiometric Metrology)  
**Drafter Model:** `Gemini 4 Neon (High)`  
**Reviewer A (Technical, Physics & Factual Adversary):** `Gemini 4 Hydrogen (High)` (`d2f5abc1-b706-4f74-a8db-a0827d285465`)  
**Reviewer B (Pedagogy, Completeness & Academic Style Adversary):** `Gemini Helium (High)` (`db1ad240-1d9b-4455-85df-6ffdeb89d890`)

## Scope Reviewed
- `chapters/08-sensors-rbv-mss.qmd` & `bib/ch08.bib`
- `chapters/09-sensors-tm-etm-etmplus.qmd` & `bib/ch09.bib`
- `chapters/10-sensors-oli-tirs.qmd` & `bib/ch10.bib`
- `code/ch10_radiometric_calibration.py`, `tests/test_code_examples.py`, `figures/fig10_spectral_bands_all_gens.png`
- Cross-checks against `chapters/01-foundations-physics-orbits.qmd`–`chapters/07-spacecraft-generation4-l8-l9.qmd`

## Findings Summary
- **P0 (Critical):** 1 unique finding (fixed)
- **P1 (Major):** 8 unique findings across Reviewers A & B (all fixed)
- **P2 (Polish):** 9 findings (addressed where immediate; remaining non-blocking notes deferred to Stage 8 polish)

---

## P0 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P0-1 | A | `code/ch10_radiometric_calibration.py:L376`, `figures/fig10_spectral_bands_all_gens.png` | LandIS Band 24 (TIR3) lower edge typo: `8.928` instead of `8.925` µm (ASTER B12 heritage, 8.925–9.275 µm). | **FIXED.** Updated to `8.925` and regenerated `fig10_spectral_bands_all_gens.png`. |

---

## P1 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P1-1 | A | `chapters/10-sensors-oli-tirs.qmd:L31` | Incorrectly stated EO-1 ALI MS-5' (1.20–1.30 µm) is "revisited on LandIS". LandIS has no 1.20–1.30 µm band; it uses B14–B16 (0.975–1.100 µm). | **FIXED.** Clarified that LandIS uses narrower B14–B16 bands (0.975–1.100 µm) rather than 1.24 µm. |
| P1-2 | A & B | `chapters/07-spacecraft-generation4-l8-l9.qmd:L126` vs. `chapters/10-sensors-oli-tirs.qmd:L50` | Cross-chapter OLI/OLI-2 detector count mismatch (`~75,000` vs. `69,160 active imaging detectors`). | **FIXED.** Harmonized Ch. 7 line 126 to `69,160 active detectors, with redundant spare rows`. |
| P1-3 | A | `code/ch10_radiometric_calibration.py:L355` | LandIS Band 3 rounded to `(0.457, 0.523)` instead of exact preliminary spec `(0.4575, 0.5225)` µm. | **FIXED.** Updated to `0.4575, 0.5225` and regenerated figure. |
| P1-4 | A | `chapters/09-sensors-tm-etm-etmplus.qmd:L158` | Ambiguous Landsat 6 ETM `8-bit dual-gain; 85 Mbps/ch` vs. ETM+ `8-bit H/L gain; 150 Mbps (2 × 75)`. | **FIXED.** Distinguished `8-bit cmd.-select H/L; 2 × 85 Mbps` (ETM) vs. `8-bit simul. B6 H/L; 150 Mbps (2 × 75)` (ETM+). |
| P1-5 | A | `bib/ch09.bib` (`scaramuzza2004slc_phase1`, `scaramuzza2004slc_phase2`) | Two `www.usgs.gov/media/files/...` PDF URLs returned timeouts / HTTP 504 during `--check-urls`. | **FIXED.** Replaced with verified HTTP 200 canonical USGS S3 URLs (`d9-wret.s3.us-west-2.amazonaws.com/.../SLC_Gap_Fill_Methodology.pdf` and `L7SLCGapFilledMethod.pdf`). |
| P1-6 | B | `chapters/10-sensors-oli-tirs.qmd:L50` | Backticks around `[Archival gap: ...]`. | **FIXED.** Removed backticks to enforce standardized plain-bracket archival-gap formatting. |
| P1-7 | B | `chapters/10-sensors-oli-tirs.qmd:L207-L219` | Missing Temperature–Emissivity Separation (TES) $N$-band / $(N+1)$-unknown explanation and MERRA-2/GEOS-5 reanalysis note. | **FIXED.** Added TES paragraph explaining $N$ equations in $N+1$ unknowns, GEOS-5 FP-IT / MERRA-2 atmospheric profiles, and LandIS 5-band TIR TES motivation. |
| P1-8 | B | `chapters/08-sensors-rbv-mss.qmd:L91,L183-188`; `chapters/10-sensors-oli-tirs.qmd:L29,L31,L141,L152,L182,L192,L194` | `eq-ch08-radcal` used inline prose symbol definitions instead of a Markdown table; ETM+ B4 lower edge (`0.76` vs. `0.77` µm); unexpanded acronyms (`LWIR`, `SWIR`, `FPA`, `Cal/Val`, `MTL`, `ESUN`). | **FIXED.** Converted `eq-ch08-radcal` definitions to standard `| Symbol | Quantity | SI / Standard Units |` table; corrected ETM+ B4 to `0.77–0.90 µm` (noting TM B4 `0.76–0.90 µm`); expanded all listed acronyms on first use. |

---

## P2 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P2-1 | A | `code/ch10_radiometric_calibration.py:L71` | Stale comment `(slopes 1, 2, 3, ~3.4 -> 0..127)` vs. implemented slopes `1, ~1.83, ~2.71, ~3.78`. | **FIXED.** Updated comment to match code and flagged as illustrative. |
| P2-2 | A & B | `chapters/10-sensors-oli-tirs.qmd:L177` | `fig10` caption lacked notes on L1–L3 B4–B7 equivalence, omitted L3 thermal B8, ETM+-only Pan, edge specs vs. `fig01` FWHM, and unlabeled narrow LandIS bands. | **FIXED.** Expanded caption with all clarifications. |
| P2-3 | B | `chapters/09-sensors-tm-etm-etmplus.qmd:L200-217`, `chapters/10-sensors-oli-tirs.qmd:L223-240` | Further Reading bullet formatting differed across chapters; `oEmbed-verified` meta-prose in Ch. 9. | **FIXED.** Harmonized both sections to `- @key — ...`, `### Wikipedia Background Articles`, and `### Verified Video Resources`, and removed `oEmbed-verified` meta-wording. |
| P2-4 | A | `code/ch01_physics_and_orbits.py:L142-157` | Schematic transmittance omits the `0.820 µm` $\mathrm{H_2O}$ dip included in Ch. 10. | Deferred (cosmetic; tracked for Stage 8 polish). |
| P2-5 | A | `bib/ch08.bib:L69-88` | `usgs1979landsat_handbook` and `usgs1984l4handbook` lack optional URLs/DOIs. | Deferred (non-blocking archival handbooks). |

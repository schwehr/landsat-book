# Stage 4 Multi-Model Adversarial Review (Part IV: Chapters 11–13)

**Date (UTC):** 2026-12-30  
**Stage:** `stage-4` (Part IV — Communications Protocols, Ground Segment, Operations, and Geolocation)  
**Drafter Model:** `Gemini 4 Neon (High)`  
**Reviewer A (Technical, Physics & Factual Adversary):** `Gemini 4 Hydrogen (High)` (`623ab31e-485c-43fa-9ebf-81e8db6ba2f8`)  
**Reviewer B (Pedagogy, Completeness & Academic Style Adversary):** `Gemini Helium (High)` (`9945a194-e201-4ea2-b973-7b3286ce2c96`)

## Scope Reviewed
- `chapters/11-communications-protocols-ground-stations.qmd` & `bib/ch11.bib`
- `chapters/12-operations-planning-software.qmd` & `bib/ch12.bib` & `code/ch12_qa_pixel_and_wrs2.py`
- `chapters/13-geolocation-orthorectification.qmd` & `bib/ch13.bib` & `code/ch13_geolocation_raycast.py` & `figures/fig13_geolocation_relief_displacement.png`
- Cross-checks against Chapters 1–10

## Findings Summary
- **P0 (Critical):** 0 findings
- **P1 (Major):** 11 findings across Reviewers A (5) & B (6) — **all fixed**
- **P2 (Polish):** 20 findings across Reviewers A (6) & B (14) — immediate fixes applied; minor visual/deferrable polish logged below

---

## P1 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P1-1 | A | `bib/ch11.bib:L2` | `wulder2016lgac` co-author error: `Shaw, John` instead of `Shaw, Jerad`. | **FIXED.** Updated to `Shaw, Jerad` and re-merged `references.bib`. |
| P1-2 | A | `chapters/05-spacecraft-generation2-l4-l6.qmd:L75` vs. `chapters/11-communications-protocols-ground-stations.qmd:L77,L85` | Cross-chapter mismatch on Landsat 4/5 X-band frequency (`8,213.5` vs. `8,215.5` / `8,212.5 MHz`). | **FIXED.** Aligned Ch. 5 to `8,215.5 MHz` (primary ITU/eoPortal frequency) and documented `8,213.5`/`8,212.5 MHz` variants in both Ch. 5 and Ch. 11. |
| P1-3 | A | `chapters/11-communications-protocols-ground-stations.qmd:L78` vs. `chapters/05-spacecraft-generation2-l4-l6.qmd:L41` | Landsat 6 X-band antenna count mismatch (`dual steerable dishes` vs. `three gimbaled dishes`). | **FIXED.** Updated Ch. 11 `#tbl-ch11-rf-matrix` to `three gimbaled dishes (up to 2 simultaneous streams)`. |
| P1-4 | A | `code/ch12_qa_pixel_and_wrs2.py:L297` | Inverted east/west wording in `wrs2_ascending_node_lon` docstring (`167.64 deg west` instead of `east`). | **FIXED.** Corrected to `167.64 deg east (equivalently 192.36 deg west)`. |
| P1-5 | A | `chapters/12-operations-planning-software.qmd:L183` | Imprecise claim that TIRS saturation is "tracked via `ST_QA`" (`ST_QA` reports Level-2 retrieval uncertainty in K, not saturation). | **FIXED.** Reworded Bit 10 note clearly. |
| P1-6 | B | `chapters/12-operations-planning-software.qmd:L188-228` | Four displayed equations lacked `| Symbol | Quantity | SI / Standard Units |` tables. | **FIXED.** Added standard symbol/SI tables directly beneath `@eq-ch12-bitpack`, `@eq-ch12-extract-bit`, `@eq-ch12-extract-conf`, and `@eq-ch12-wrs2-path`. |
| P1-7 | B | `chapters/12-operations-planning-software.qmd:L1` | Chapter title promised "and User Software" while user software lives in Ch. 15. | **FIXED.** Retitled to *Mission Operations, Acquisition Planning, Processing Pipelines, and Quality Assessment* and cross-referenced Ch. 15. |
| P1-8 | B | `chapters/11-communications-protocols-ground-stations.qmd:L123` | `## Key People, Agencies, and Companies` named zero individuals. | **FIXED.** Renamed to `## Key Agencies and Contractors`. |
| P1-9 | B | `chapters/11-communications-protocols-ground-stations.qmd:L146-178` | Deep-dive symbol table deferred and missing `$L_{\mathrm{atm+pol,dB}}$`, `$E_b/N_0$`, `$L_t$`. | **FIXED.** Split and placed symbol tables directly beneath equation pairs with all missing symbols included. |
| P1-10 | B | `chapters/11-communications-protocols-ground-stations.qmd` | Unexpanded/late-expanded acronyms (`NASA`, `FM`, `NOAA`, `EOSAT`, `ESA`, `NESDIS`, `AOS`/`LOS`, `STDN`, `USGS`, `EIRP`) and unflagged `AOS` collision. | **FIXED.** Expanded on first use and added explicit `AOS` (*Acquisition of Signal* vs. *Advanced Orbiting Systems*) disambiguation. |
| P1-11 | B | `chapters/12-operations-planning-software.qmd`, `chapters/13-geolocation-orthorectification.qmd` | Unexpanded/late-expanded acronyms (`CNES`, `LEDAPS`, `LaSRC`, `MTL`, `ETM+`, `TIRS`, `LTAP`, `CAPE`, `L1TP`/`L1GT`/`L1GS`, `NASA`, `EO-1`, `ALI`, `GRI`, `CE90`, `LE90`, `PCD`). | **FIXED.** Expanded on first use across Ch. 12 and Ch. 13. |

---

## P2 Findings & Dispositions

| ID | Reviewer | Finding | Disposition |
|:---|:---|:---|:---|
| P2-1 | A | Explain 32-bit CCSDS ASM behind `440.825 Mbit/s` coded rate in Ch. 11. | **FIXED.** |
| P2-2 | A | Add exact USCC 2011 Landsat 7 Svalbard interference dates (`Oct 20, 2007` and `Jul 23, 2008`). | **FIXED.** |
| P2-3 | A & B | Clarify Alaska ground station naming (`Gilmore Creek / FCDAS` vs. `North Pole`) in Ch. 12. | **FIXED.** |
| P2-4 | A | `is_clear_pixel(0)` returned `True` because Bit 6 (`clear`) was unchecked. | **FIXED.** |
| P2-5 | A | Clarify TM/ETM+ `71.45 ms` total single-sweep half-cycle vs. `60.74 ms` active imaging in Ch. 13. | **FIXED.** |
| P2-6 | A | Note OLI-2 `3.18 m LE90` line-dir. (`2.99 m` sample-dir.) qualifier in `#tbl-ch13-accuracy`; `ecef_to_geodetic_spherical_approx` naming note. | **FIXED** (prose qualifier; function name retained for compatibility, logged for Stage 8 optional alias). |
| P2-7 | B | Ch. 11 dB/`dBW`/`dBi`/$N_0$ gloss, Deep Dive `title=` attribute, pass-geometry table caption, `{#sec-ch11-resources}` anchor, `as of May 2026` on L10 first mentions, `TB`/`CFR` expansions, L8 `4.0 Tbit BOL / 3.14 Tbit EOL`. | **FIXED.** |
| P2-8 | B | Ch. 12 `RCA`/`C2` expansions, `December 30, 2026` cutoffs across all 4 tables. | **FIXED.** |
| P2-9 | B | Ch. 13 `@storey2016misreg` inline citation deduplication, clean Primary Scholarly Literature bullets, Ch. 10/12/14 cross-refs, Earth radius note, `fig13` caption update. | **FIXED.** |
| P2-10 | B | `fig13` Panel C inset zoom (`12 m` vs. `<8 m`) and Panel A geoid label polish. | Deferred (cosmetic; figure already verified crisp with zero collisions). |

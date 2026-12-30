# Stage 5 Multi-Model Adversarial Review (Part V: Chapters 14–16)

**Date (UTC):** 2026-12-30  
**Stage:** `stage-5` (Part V — Cloud Platforms, Algorithms, User Software, and Community Science)  
**Drafter Model:** `Gemini 4 Neon (High)`  
**Reviewer A (Technical, Factual, Code & Math Adversary):** `Gemini 4 Hydrogen (High)` (`874ac8c9-6269-4026-9d9c-42aedafd0c9f`)  
**Reviewer B (Pedagogy, Completeness & Academic Style Adversary):** `Gemini Helium (High)` (`eade85e6-f440-4413-8778-eac39fdd60f3`)

## Scope Reviewed
- `chapters/14-cloud-platforms-data-access.qmd`, `bib/ch14.bib`, `code/ch14_cloud_access_examples.py`, `code/gee/landsat_c2_composite.js`
- `chapters/15-algorithms-user-software.qmd`, `bib/ch15.bib`, `code/ch15_indices_and_ccdc.py`, `figures/fig15_ccdc_change_detection.png`
- `chapters/16-science-domains-societal-impact.qmd`, `bib/ch16.bib`

## Findings Summary
- **P0 (Critical):** 2 findings (Reviewer A) — **both fixed**
- **P1 (Major):** 12 unique findings (Reviewer A: 3, Reviewer B: 10, 1 overlap `eeSEBAL`/`geeSEBAL`) — **all fixed**
- **P2 (Polish):** 24 findings (Reviewer A: 3, Reviewer B: 21) — key precision/code fixes applied; cosmetic deferrals noted

---

## P0 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P0-1 | A | `chapters/14-cloud-platforms-data-access.qmd:L183` | Incorrect `s3://landsat-pds` retirement date (conflated July 1, 2021 bucket shutdown with Dec 30, 2022 Collection 1 retirement). | **FIXED.** Separated both dates explicitly (`July 1, 2021` vs. `December 30, 2022`). |
| P0-2 | A | `chapters/15-algorithms-user-software.qmd:L45` | Incorrect SAVI range `[-1.5, 1.5]` in `#tbl-ch15-indices` (mathematical bound over $\rho \in [0, 1]$ is `[-1, 1]`). | **FIXED.** Updated to `[-1, 1]` with normalization note. |

---

## P1 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P1-1 | A | `chapters/15-algorithms-user-software.qmd:L27` | CFMask accuracy claim `"exceeding 96%"` conflated 96 L8 Biome validation scenes with overall accuracy (~89–91%). | **FIXED.** Updated to cite 96 globally distributed L8 Biome scenes and ~89–91% top overall accuracy. |
| P1-2 | A & B | `chapters/15-algorithms-user-software.qmd:L106` vs. `ch16:L90` | OpenET model naming mismatch (`eeSEBAL` vs. `geeSEBAL`). | **FIXED.** Standardized Ch. 15 to **`geeSEBAL`**. |
| P1-3 | A | `chapters/16-science-domains-societal-impact.qmd:L154` | Conflated pre-2025 3-satellite Landsat Next projection (`@loomis2024economic`) with May 2026 single-satellite Landsat 10 baseline (`@usgs_landsat10_baseline`). | **FIXED.** Explicitly distinguished both architectures and cited `@usgs_landsat10_baseline`. |
| P1-4 | B | `chapters/15-algorithms-user-software.qmd:L1` | Missing top-level chapter anchor label. | **FIXED.** Added `{#sec-ch15-algorithms}`. |
| P1-5 | B | `chapters/16-science-domains-societal-impact.qmd:L52,L106` | Displayed equations used inline prose instead of standardized symbol/SI tables. | **FIXED.** Added `| Symbol | Quantity | SI / Standard Units |` tables and `{#eq-ch16-...}` labels beneath both equations. |
| P1-6 | B | `chapters/15-algorithms-user-software.qmd:L33-40,L101,L129,L147-165` | Unexpanded acronyms: spectral indices (`NDVI`, `SAVI`, `EVI`, `NDWI`, `MNDWI`, `NBR`/`dNBR`, `NDSI`, `NDMI`/`LSWI`), `SIMS`, `PT-JPL`, `RMSE`, `CRS`, `CEOS`, `DOS`, `SNAP`/`STEP`/`SAR`, `FORCE`, `BRDF`, `LCMAP`. | **FIXED.** Expanded on first use. |
| P1-7 | B | `chapters/14-cloud-platforms-data-access.qmd:L67,L105,L145,L195,L216` | Unexpanded acronyms: `URI`/`HTTPS`/`URL`, `DN`, `GDAL`, `EC2`/`ECS`/`EKS`/`EMR`, `ML`/`AI`. | **FIXED.** Expanded on first use. |
| P1-8 | B | `chapters/16-science-domains-societal-impact.qmd:L183-184` | Video resource bullets diverged from standardized `- [Title](url) — *Channel* (Year). Description.` format. | **FIXED.** Harmonized to match Ch. 14 and Ch. 15. |

---

## P2 Findings & Dispositions

| ID | Reviewer | Finding | Disposition |
|:---|:---|:---|:---|
| P2-1 | A | Ch. 14 `L153`: Clarify `landsat-c2-l2` is the STAC collection ID rather than the Azure Blob container name. | **FIXED.** |
| P2-2 | A | Ch. 15 `L48`: Note Gao (1996) original $1.24\,\mu\mathrm{m}$ formulation vs. Landsat $1.6\,\mu\mathrm{m}$ SWIR1 adaptation. | **FIXED.** |
| P2-3 | A | `code/ch15_indices_and_ccdc.py:L242`: Missing `flag_indices.clear()` when `streak` resets to `0`. | **FIXED.** |
| P2-4 | B | Ch. 14 `{#eq-ch14-c2-scaling}` label & `| Symbol | Quantity | SI / Standard Units |` header. | **FIXED.** |
| P2-5 | B | Ch. 15 `2021.563` vs. `fig15` `2021.56` rounding note in prose. | **FIXED.** |
| P2-6 | B | Remaining minor prose/unit/gloss polish items (e.g., `ch14` platform heading nesting, `ch15` table bare domains, `ch16` unit math-mode). | Deferred (non-blocking; tracked for Stage 8 polish if needed). |

# Stage 1 Multi-Model Adversarial Review Report

**Stage**: `stage-1` (Part I: Chapters 1–3, `bib/ch01..03.bib`, `code/ch01_physics_and_orbits.py`, `code/ch03_policy_downloads.py`)  
**Reviewers (Distinct LLM Models)**:
- **Reviewer A (Technical, Physics & Factual Adversary)**: `Gemini 4 Hydrogen (High)`
- **Reviewer B (Pedagogy, Completeness & Academic Style Adversary)**: `Gemini Helium (High)`

---

## Summary Counts
- **P0 (Blocking)**: 0
- **P1 (Major)**: 12 (4 Technical/Geographic/Data-consistency from Reviewer A; 8 Visual/Pedagogical/Symbol/Acronym/Hedging from Reviewer B)
- **P2 (Minor)**: 12 (6 from Reviewer A; 6 from Reviewer B)

---

## Consolidated Findings & Dispositions

| ID | Source | Severity | Finding Summary | Disposition & Verification |
|:---|:---|:---|:---|:---|
| A-P1-1 | Reviewer A | P1 | Dimensional $10^6$ mismatch in $K_1$ formula in Ch. 1 `@eq-brightness-temp` symbol table | **FIXED**: Clarified `$2hc^2\lambda_{\mathrm{eff}}^{-5} \times 10^{-6}$ for $\lambda_{\mathrm{eff}}$ in $\mathrm{m}$`. |
| A-P1-2 | Reviewer A | P1 | Ch. 2 line 118 placed Ouachita Mountains in Texas instead of Oklahoma/Arkansas | **FIXED**: Revised to `across southeastern Oklahoma (including the Ouachita Mountains) and adjacent northern Texas`. |
| A-P1-3 | Reviewer A | P1 | Ch. 3 figure omitted 1981 300% price hike (`~$650`), showed flat `$4,400` from 1983, and conflated `~25,000` with `~53/day` | **FIXED**: Updated `code/ch03_policy_downloads.py` with 1981–1982 `$650` step, 1983–1985 `$3,300→$4,400` transition, and `~25,000 total (19k ETM+; ~53 ETM+/day)` label. |
| A-P1-4 | Reviewer A | P1 | Ch. 3 mischaracterized 15 CFR Part 960 Tier 2 as "unique" | **FIXED**: Updated to `over U.S.-only (Tier 2) and novel/unique (Tier 3) systems`. |
| B-P1-1 | Reviewer B | P1 | `fig01_blackbody_windows.png` Panel B absorber label overlaps (`1.38`, `1.89`, `2.70 um`) and missing $\mathrm{O_2}$ A-band label / Band 8 caption note | **FIXED**: Added white bboxes + clean leader arrows, added $\mathrm{O_2}$ label at $0.762\,\mu\mathrm{m}$, updated `@fig-blackbody` caption. |
| B-P1-2 | Reviewer B | P1 | `fig01_sso_inclination.png` Panel B bar-label collision on WRS-2/WRS-3 | **FIXED**: Widened figure, reduced label font to `7.3 pt`, offset outward. |
| B-P1-3 | Reviewer B | P1 | `fig03_scene_downloads_policy.png` Panel B leader-line & vertical-line collisions (`Aug 2009` vs `Oct 2008`, `Apr 2023` vs `Collection 2`) | **FIXED**: Repositioned `Collection 2` box to upper-left of line and staggered milestone offsets cleanly. |
| B-P1-4 | Reviewer B | P1 | `ch03:L69` & `fig03` juxtaposed `~25,000` with `~53/day` without noting ETM+ | **FIXED**: Clarified `19,000 ETM+; ~53 ETM+/day` in both `@tbl-policy-eras` and `fig03`. |
| B-P1-5 | Reviewer B | P1 | Missing SI symbol tables under `@eq-sso-rate`, `@eq-track-spacing`, `@eq-sidelap`, and missing $\Delta\phi$ in Deep Dive 2 | **FIXED**: Added symbol tables and defined $\Delta\phi$, $\tau_\lambda$, $\varepsilon_\lambda$, $S$ with units. |
| B-P1-6 | Reviewer B | P1 | Symbol collisions in Ch. 1 (`\nu` = frequency vs true anomaly; `M` = exitance vs mean anomaly) | **FIXED**: Renamed true anomaly to $f$ and mean anomaly to $M_a$. |
| B-P1-7 | Reviewer B | P1 | Missing/late first-use acronym expansions (`RF`, `AWS`, `GE`, `TOA`, `OLI`, `TIRS`, `MLTDN`, `DPI`, `EUMETSAT`, `KH`, `Mbps`, `UTC`, `IR`, `NATECH`, `CFR`, `TB`) | **FIXED**: Expanded on first occurrence in `index.qmd` and Ch. 1–3. |
| B-P1-8 | Reviewer B | P1 | Ch. 3 Landsat 10 paragraph lacked explicit baseline-date hedging; ambiguous 2006–2011 LST co-chair wording | **FIXED**: Added explicit May 2026 baseline hedging + `Dec 2031` alignment; named co-chairs Thomas R. Loveland and Curtis E. Woodcock. |
| A-P2 / B-P2 | Both | P2 | `238 W m^-2` energy-budget rounding, $J_2$ draconic/mean-radius note, `10:11–10:12` LTDN, GE `ERTS-A and ERTS-B`, L3 RBV `40 m`, `PSAD-76-74` precision, duplicate `usgs_landsat1` BibTeX key, en-dashes, EROS 2005 rename, Donald Lowe & Evelyn Pruitt in `@tbl-erts-pioneers`, IGS stations & 2023 CVM jump explanation, stray HTML cleanup | **FIXED**: Applied across `index.qmd`, `ch01–03`, `bib/ch02.bib`, and cleaned intermediate `.html`/`_files` artifacts. |

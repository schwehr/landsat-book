# Stage 7 Multi-Model Adversarial Review (Appendices A–E)

**Date (UTC):** 2026-12-30  
**Stage:** `stage-7` (Appendices A–E: DIY Ground Station, Authoritative Orbital Catalog, Master Sensor Reference, Code Reproducibility, Glossary)  
**Drafter Model:** `Gemini 4 Neon (High)`  
**Reviewer A (Technical, Physics, Orbital Data & Code Adversary):** `Gemini 4 Hydrogen (High)` (`99321e73-5e44-43b1-8463-715d97d657ce`)  
**Reviewer B (Pedagogy, Completeness & Academic Style Adversary):** `Gemini Helium (High)` (`df51123d-777c-44ee-b875-42bfba14c05b`)

## Scope Reviewed
- `appendices/A-diy-ground-station.qmd`, `bib/appA.bib`, `code/appA_link_budget_and_ccsds.py`, `figures/figA_link_budget_doppler.png`
- `appendices/B-orbital-catalog.qmd`, `bib/appB.bib`, `code/appB_orbit_propagator.py`, `figures/figB_orbital_altitudes_history.png`, `data/satcat_landsat.json`, `data/tle_landsat.txt`
- `appendices/C-spectral-sensor-reference.qmd`, `bib/appC.bib`
- `appendices/D-code-reproducibility.qmd`, `bib/appD.bib`, `requirements.txt`
- `appendices/E-glossary-acronyms.qmd`

## Findings Summary
- **P0 (Critical):** 1 finding (Reviewer A: `*TBD*` placeholder in App. B `#tbl-appB-satcat` failing `validate_book.py`) — **fixed**
- **P1 (Major):** 6 unique findings (Reviewer A: 1, Reviewer B: 6, 1 overlap on stale App. D) — **all fixed**
- **P2 (Polish):** 12 findings (Reviewer A: 3, Reviewer B: 9) — technical precision & wording fixes applied; minor cosmetic figure/table items noted

---

## P0 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P0-1 | A | `appendices/B-orbital-catalog.qmd:L29` | `*TBD*` placeholders on Landsat 10 row caused `validate_book.py` failure. | **FIXED.** Replaced with `*Unassigned*` / `*Pre-launch*`. |

---

## P1 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P1-1 | A & B | `appendices/D-code-reproducibility.qmd:L46,L74,L88,L139` | Stale inventory (listed 9 scripts instead of 10, placeholder text for `appA_link_budget_and_ccsds.py`, omitted `test_appA_` and `test_appB_` tests, stale comment). | **FIXED.** Updated count to 10, inserted exact `appA` public API, added both Appendix tests (11 total), and cleaned comment. |
| P1-2 | B | `appendices/C-spectral-sensor-reference.qmd:L5`, `appendices/E-glossary-acronyms.qmd:L155` | Backticked `` `[Archival gap: ...]` `` markers violated plain-bracket convention. | **FIXED.** Removed backticks in both files. |
| P1-3 | B | `appendices/C-spectral-sensor-reference.qmd:L169,L171,L173` | Paired citations on 3 bullets under `### Primary Scholarly Literature`. | **FIXED.** Split into individual `- @key — ...` bullets. |
| P1-4 | B | `appendices/D-code-reproducibility.qmd:L1`, `C:L72,L113-131`, `B:L183` | Missing H1 anchor on App. D, backticked `` `#tbl-ch18-landis-bands` `` in App. C, and missing `{#tbl-...}` labels on 3 equation symbol tables. | **FIXED.** Added `{#sec-appD-reproducibility}`, live `@tbl-ch18-landis-bands`, `{#tbl-appB-j2-symbols}`, `{#tbl-appC-scaling-symbols}`, and `{#tbl-appC-bt-symbols}`. |
| P1-5 | B | `appendices/E-glossary-acronyms.qmd:L3,L146-147,L282,L293,L312,L371,L537` | Missing `WRS-3` entry and inconsistent *"preliminary May 2026 baseline"* hedging on Landsat 10 terms. | **FIXED.** Added `WRS-3` and standardized May 2026 hedging. |
| P1-6 | A & B | `appendices/E-glossary-acronyms.qmd:L218` | `FPM` row blended OLI's *Focal Plane Module* (`FPM`) with TIRS/ALI's *Sensor Chip Assembly* (`SCA`). | **FIXED.** Updated `FPM` example to `14 FPMs on OLI/OLI-2` and noted `SCAs` belong to TIRS/TIRS-2 & ALI. |

---

## P2 Findings & Dispositions

| ID | Reviewer | Finding | Disposition |
|:---|:---|:---|:---|
| P2-1 | A | App. A `L142`: Clarify `1.5–11.3 dB` FSPL drop spans `10°–90°` elevation (`4.2 dB` lower at `20°`). | **FIXED.** |
| P2-2 | A | App. B `L140`: Update rounded L8/L9 phase difference `179.95°` → `179.96°` for arithmetic consistency. | **FIXED.** |
| P2-3 | B | Remaining minor acronym expansions inside table cells & minor figure legend polish (`figA` Panel b curve overlap at `1.6–2.2 m`, `figA` `T_sys` subscript, `figB` top label gap). | Deferred (non-blocking; figures already verified legible; tracked for Stage 8 optional polish). |

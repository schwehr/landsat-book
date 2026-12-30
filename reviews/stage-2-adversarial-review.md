# Stage 2 Multi-Model Adversarial Review Report

**Stage**: `stage-2` (Part II: Chapters 4–7, `bib/ch04..07.bib`, `code/ch07_power_propulsion_budget.py`, `figures/fig07_spacecraft_evolution.png`)  
**Reviewers (Distinct LLM Models)**:
- **Reviewer A (Technical, Physics & Factual Adversary)**: `Gemini 4 Hydrogen (High)`
- **Reviewer B (Pedagogy, Completeness & Academic Style Adversary)**: `Gemini Helium (High)`

---

## Summary Counts
- **P0 (Blocking)**: 6 unique (duplicate `#eq-tsiolkovsky` across Ch. 4/6/7; Ch. 4 L7 `NiCd` vs `NiH2` + L8/L9 power/mass/pointing contradictions; `fig07` vs Ch. 4–7 mass/power/lifetime inconsistencies; Ch. 7 L8 SSR `14 × 4 GB` arithmetic error; Ch. 5 L6 launch mass `~2,200` vs `2,750 kg`; Ch. 5 L5 failure timeline precision; Ch. 4 omission of ERTS-1 Aug 5, 1972 RBV relay failure)
- **P1 (Major)**: 10 unique (SLI `Sustainable` vs `Sustained` standardization; unexpanded acronyms across Ch. 4–7; Ch. 7 Hohmann symbol table + Ch. 4/6 missing equation symbols; incomplete L6 thermal/radiation/LRS notes; L6 board naming alignment; `fig07` L7 `1,550 (Peak)` -> `2,252 (BOL)`, L1–3 `550 (BOL)`, L2 `8.51 yr` decomm.; Ch. 5 NSSC-1 `65,536` words & `800 kHz` clock; Ch. 7 `2,580 kg` end-of-mission mass assumption; `ch07` pytest coverage)
- **P2 (Minor)**: 12 unique (Ch. 5 PM-1A combined 3-tank capacity + `2.0 lb` margin & SI units for `mG`/`RPM`; Ch. 6 `>133,000` orbits & Jun 4, 2025 decommissioning row in `#tbl-l7-bus-specs`; Ch. 7 $\theta_\odot = |\beta|$ clarification & unused `eoportal_landsat7` bib removal; `celestrak` L4 `CATNR=13367` vs L5 `14780` split; named engineers in Ch. 4 & 7; standardized `[Archival gap: ...]` plain-bracket style; beginner glosses)

---

## Consolidated Dispositions

| ID | Source | Severity | Finding Summary | Disposition & Verification |
|:---|:---|:---|:---|:---|
| A-P0-6 / B-P0-1 | Both | P0 | Duplicate `#eq-tsiolkovsky` across Ch. 4, Ch. 6, and Ch. 7 | **FIXED**: Renamed to `#eq-ch04-tsiolkovsky`, `#eq-ch06-tsiolkovsky`, and `#eq-ch07-tsiolkovsky` and updated references. |
| A-P0-1 / B-P0-2 | Both | P0 | Ch. 4 `#tbl-gen-bus-comparison` listed `NiCd` and `~2,101 kg` for L7 and `~3.8 kW` / `~0.01°` for L8–9 | **FIXED**: Harmonized to `~2,200 kg`, `~1,550 W nom. (2,252 W BOL) / 2 × 50 Ah NiH2`, and L8–9 `4,300 W EOL / 125 Ah NiH2 / <= 30 urad`. |
| A-P0-3 / B-P0-3 | Both | P0 | `fig07` & `code/ch07_power_propulsion_budget.py` vs. Ch. 4–7 mass/power/lifetime inconsistencies | **FIXED**: Updated `FLEET_HARDWARE` (`550 BOL` L1–3, `2,252 BOL` L7, `8.51 yr` decomm. L2, `54 Gbit` units), reconciled L4/L5/L6 masses (`~2,750 kg` w/ AKM vs `~2,200 kg` bus) & L6 `1,430 W` in Ch. 5, regenerated `fig07_spacecraft_evolution.png`. |
| A-P0-2 | Reviewer A | P0 | Ch. 7 L8 SSR `14 × 4 GB = 448 Gbit != 4.0 Tbit` | **FIXED**: Revised to `14-board SDRAM` populated with up-screened `4-Gb`-class devices. |
| A-P0-4 | Reviewer A | P0 | Ch. 5 `#tbl-l5-timeline` SADA (`2w/3w`), Battery #1/#2 (2004/2007), and Nov 2011 amplifier details | **FIXED**: Corrected all three rows against primary USGS milestones. |
| A-P0-5 | Reviewer A | P0 | Ch. 4 omitted ERTS-1 Aug 5, 1972 RBV power-switching relay anomaly | **FIXED**: Documented in `#sec-ch04-power`. |
| B-P1-1 | Reviewer B | P1 | `Sustained` vs `Sustainable` Land Imaging mismatch across Ch. 3 & Ch. 7 | **FIXED**: Standardized to official **Sustainable Land Imaging (SLI)** in Ch. 3. |
| B-P1-2 | Reviewer B | P1 | Unexpanded acronyms on first use across Ch. 4–7 (`TIROS-N`, `SCP`, `RF`, `cPCI`, `SDRAM`, `NAND`, `LDPC`, `FEC`, `BRDF`, `TOA`, etc.) | **FIXED**: Expanded at first occurrence in Ch. 4–7 prose/table captions. |
| A-P1-7 / B-P1-3 | Both | P1 | Missing symbol/SI-unit tables in Ch. 7 Hohmann Deep Dive & Ch. 4/6 Deep Dives; unstated `2,580 kg` mass for `83.2 kg` deorbit propellant | **FIXED**: Added symbol tables and explicit `2,580 kg` end-of-mission mass. |
| B-P1-4 / B-P1-5 | Reviewer B | P1 | Incomplete L6 thermal/radiation/LRS notes; L6 investigation board naming discrepancy | **FIXED**: Added explicit primary/archival-gap coverage in Ch. 5 and aligned board title (`NOAA-sponsored Government` + `Martin Marietta` + NASA participation). |
| A-P1-5 / A-P1-6 | Reviewer A | P1 | Missing `ch07` pytest tests; Ch. 5 NSSC-1 `65,536` words & `800 kHz` oscillator precision | **FIXED**: Added `test_ch07_power_propulsion_budget()` in `tests/test_code_examples.py` and fixed NSSC-1 specs. |
| A-P2 / B-P2 | Both | P2 | `celestrak` L4 `CATNR=13367` split & `index.qmd` L4 decay; named engineers in Ch. 4 & 7; `ACDS` heading; `>133,000` orbits; L7 Jun 2025 table row; `[Archival gap: ...]` style; beginner glosses; unused `eoportal_landsat7` removal | **FIXED**: Applied across `index.qmd`, Ch. 4–7, `bib/ch05.bib`, and `bib/ch07.bib`. |

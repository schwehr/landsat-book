# Stage 9 Multi-Model Adversarial Review (Part 0: Introduction)

**Date (UTC):** 2026-12-30  
**Stage:** `stage-9` (Part 0: Introduction — `00a` context & multi-tier ecosystem, `00b` 12 operational use cases & sensor synergy)  
**Drafter Model:** `Gemini 4 Neon (High)`  
**Reviewer A (Technical, Physics & Factual Adversary):** `Gemini 4 Hydrogen (High)` (`421cdf9b-382c-4185-b0c3-a7726be6c9ce`)  
**Reviewer B (Pedagogy, Completeness & Academic Style Adversary):** `Gemini Helium (High)` (`4802b97d-bf88-4e89-9470-cdcb62cf38f0`)

## Scope Reviewed
- `chapters/00a-introduction-landsat-in-context.qmd`
- `chapters/00b-current-use-cases-and-sensor-synergy.qmd`
- `bib/part0.bib` (17 new entries; 424 total unique keys in `references.bib`)
- `_quarto.yml`, `styles/preamble.tex`, `index.qmd`, `appendices/E-glossary-acronyms.qmd`, `scripts/validate_book.py`

## Findings Summary
- **P0 (Critical):** 0 findings
- **P1 (Major):** 8 findings (Reviewer A: 3, Reviewer B: 5) — **all fixed**
- **P2 (Polish):** 11 findings (Reviewer A: 5, Reviewer B: 6) — key precision, KOMA-Script, cross-cut, and CLI polish applied; pre-existing `index.qmd` Further Reading format noted as deferred

---

## P1 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P1-A1 | A | `00a`, `00b` | NISAR introduced solely as L-band, omitting ISRO's S-band ($\sim 9.4\,\mathrm{cm}$) radar and contradicting Appendix E (`dual-frequency L-/S-band`). | **FIXED.** Updated both `00a` and `00b` to describe NISAR as dual-frequency L-/S-band (noting global $\sim 24\,\mathrm{cm}$ L-band use for forests/floods). |
| P1-A2 | A | `00a` | Terra MODIS phrased prospectively (`scheduled science end December 1, 2026`) despite Dec 30, 2026 cutoff and Ch. 17 past tense. | **FIXED.** Updated to `science collection ended December 1, 2026`. |
| P1-A3 | A | `00a` | Landsat 8/9 described as `phased 180° apart in their orbital planes` rather than coplanar in orbital mean anomaly. | **FIXED.** Updated to `flying in the same orbital plane phased $180^\circ$ apart in orbital mean anomaly`. |
| P1-B1 | B | `appendices/E-glossary-acronyms.qmd` | Missing Appendix E entries for acronyms introduced in `00a`/`00b` (missions, sensors, programs, networks, technical terms). | **FIXED.** Added strictly alphabetized entries for all missing Part 0 terms across A–V. |
| P1-B2 | B | `appendices/E-glossary-acronyms.qmd`, `00b` | Undocumented `AWS` collision (*Amazon Web Services* vs. *automated weather stations*). | **FIXED.** Added `AWS` to `#nte-appE-collisions` disambiguation box and updated the `AWS` entry in `## A`. |
| P1-B3 | B | `00a` | Unexpanded first-use acronyms in `00a` (`VNIR`, `CBERS-4A`, `NOAA`, `ISRO`, `LST`, `GOES`, `DEMs`, `ML`, `TLEs`, `RF`, `CCSDS`, `DIY`, `APIs`). | **FIXED.** Expanded each acronym on first occurrence in `00a`. |
| P1-B4 | B | `00b` | Unexpanded first-use acronyms in `00b` (`NIR`, `SWIR1`, `SWIR2`, `DEMs`, `UV/IR`, `SI`, `CE90`, `TOA`, `SST`, `EM`, `CAP`). | **FIXED.** Expanded each acronym on first occurrence in `00b`. |
| P1-B5 | B | `00a` (`@tbl-part0-tiers`) | Missing row-level or column-level primary citations inside the table body. | **FIXED.** Added a `Primary Sources` column with row-level citations in `@tbl-part0-tiers`. |

---

## P2 Findings & Dispositions

| ID | Reviewer | Location | Finding | Disposition |
|:---|:---|:---|:---|:---|
| P2-A1 | A | `styles/preamble.tex` | `\newcommand{\gobble}` collision risk, phantom `\partheadmidvskip` gap, and hidden Roman numerals in `.toc`/bookmarks. | **FIXED.** Replaced with `\renewcommand*{\partformat}{}`, `\renewcommand*{\partheadmidvskip}{}`, `\renewcommand*{\addparttocentry}[2]{\addtocentrydefault{part}{}{#2}}`, and `\DeclareTOCStyleEntry[numwidth=0pt,numsep=0pt]{part}{part}`. |
| P2-A2 | A | `00a` | Clarify OLI 12-bit *transmitted* (truncated from 14-bit ADC) and Tier 1 $12\,\mathrm{m}$ CE90 vs. radial RMSE threshold. | **FIXED.** |
| P2-A3 | A | `00a` (`@tbl-part0-tiers`) | Tighten Tier 1 revisit (`18 d L1–L3; 16 d L4–L9`), Tier 2 resolution (`10–90 m`), and Tier 2 agency list (`DLR`, `INPE/CRESDA`). | **FIXED.** |
| P2-A4 | A | `00a`, `00b` | Clarify ASTER TIR `(aboard Terra, 1999–2026)` archival status post-Dec 1, 2026. | **FIXED.** |
| P2-A5 | A | `appendices/E-glossary-acronyms.qmd` | Add `EMIT`, `EnMAP`, `GOES`, `PRODES`, and `Sentinel-1`. | **FIXED.** Included in P1-B1 glossary update. |
| P2-B1 | B | `00a` | `@tbl-part0-tiers` not cited in prose. | **FIXED.** Added `(summarized in @tbl-part0-tiers)`. |
| P2-B2 | B | `appendices/E-glossary-acronyms.qmd` | Swap `AOS`/`AOP` in `#nte-appE-collisions` for alphabetical order (`C&DH`/`C2` and statutory `P.L.` order acceptable). | **FIXED** (`AOP` moved before `AOS`). |
| P2-B3 | B | `00b` | Note cross-cutting operational niches: rangelands (`RAP`), blue-carbon wetlands, parametric insurance/carbon markets, and linear infrastructure. | **FIXED.** Added concise cross-cutting paragraph before `@tbl-part0-use-cases`. |
| P2-B4 | B | `scripts/validate_book.py` | Argparse `--stage` help string still said `0..8`. | **FIXED.** Updated to `0..9, stage-0a..stage-9`. |
| P2-B5 | B | `00a`, `00b` | Heading/lead-in acronym ordering (`SI`, `REDD+`), `SCUBA`, and `ARSET` gloss. | **FIXED.** |
| P2-B6 | B | `index.qmd` | Pre-existing inline semicolon list style in `index.qmd` Further Reading. | Deferred (pre-existing from Stage 0; out of Part 0 scope). |

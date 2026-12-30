# Stage 12 Multi-Model Adversarial Review Report

- **Stage:** `stage-12` (Landsat 7, 8, and 9 Data Users Handbooks audit, monograph incorporation, BibTeX updates, `BUGS.md` Part II, `decode_sr_qa_aerosol()`, Appendix E sync)
- **Drafting Model:** `Gemini 4 Neon (High)`
- **Review Date:** `2026-12-30`
- **Reviewers (distinct models, read-only audits):**
  1. **Technical, Physics & Factual Adversary:** `Gemini 4 Hydrogen (High)` — `2` P0, `3` P1, `4` P2
  2. **Pedagogy, Completeness & Academic Style Adversary:** `Gemini Helium (High)` — `2` P0, `9` P1, `5` P2

---

## Summary of Findings & Dispositions

All **4 P0**, **12 P1**, and **9 P2** findings were remediated and re-verified prior to full book rendering.

### P0 — Critical (4/4 Fixed)

| Reviewer | Location | Finding | Disposition |
| :--- | :--- | :--- | :--- |
| `Gemini Helium (High)` | `chapters/10-sensors-oli-tirs.qmd:150` | Unicode superscript minus `⁻` (`U+207B`) inside backticks (`W m⁻² sr⁻¹ µm⁻¹`) missing from Latin Modern LuaLaTeX fonts (silently drops `⁻` in PDF); `0.29 ± 0.12` omitted units. | **Fixed:** Replaced both with LaTeX math `$0.29 \pm 0.12\,\mathrm{W\,m^{-2}\,sr^{-1}\,\mu m^{-1}}$` and `$0.51 \pm 0.2\,\mathrm{W\,m^{-2}\,sr^{-1}\,\mu m^{-1}}$`. |
| `Gemini Helium (High)` | `chapters/12-operations-planning-software.qmd:116` | Same `U+207B` missing-glyph bug in `25 W m⁻² sr⁻¹ µm⁻¹` (`ST_TRAD`). | **Fixed:** Replaced with `$25\,\mathrm{W\,m^{-2}\,sr^{-1}\,\mu m^{-1}}$`. |
| `Gemini 4 Hydrogen (High)` | `chapters/09-sensors-tm-etm-etmplus.qmd:154` | `$0.8\,\mathrm{s} \times 8$ bands` ($= 6.4\,\mathrm{s}$, $8\times$ error) contradicted `-4 s` offset budget (`LSDS-1927` p. 53: `0.1 s/band × 8 bands = 0.8 s`). | **Fixed:** Corrected to `$0.1\,\mathrm{s/band} \times 8\text{ bands} = 0.8\,\mathrm{s}$`. |
| `Gemini 4 Hydrogen (High)` | `appendices/C-spectral-sensor-reference.qmd:85–86` | `tbl-appC-tir-nedt` showed `—` for L9 TIRS-2 `280 K` and `320 K`, though both are tabulated in `LSDS-2082` Table 3-1 (`280 K`: `0.051`/`0.072`; `320 K`: `0.045`/`0.063`). | **Fixed:** Populated exact Table 3-1 mean values (`0.051`/`0.045` B10; `0.072`/`0.063` B11). |

### P1 — Major (12/12 Fixed)

| Reviewer | Location | Finding | Disposition |
| :--- | :--- | :--- | :--- |
| `Gemini 4 Hydrogen (High)` | `ch09:147` | `TMC` misexpanded as "Thermal-Vacuum Collimator" instead of *Thematic Mapper Calibrator*. | **Fixed.** |
| `Gemini 4 Hydrogen (High)` | `ch09:154` | Conflated `~400` usable L5–L7 tandem pairs with the 2-pair (Railroad Valley, Niobrara) `1.6%` repeatability result (omitting L5 pre-launch visible discrepancy). | **Fixed.** |
| `Gemini 4 Hydrogen (High)` | `ch06:130` | Conflated single spring 2012 inclination-burn shift (returned to fall 2013) with 2014–2015 split spring/fall burns. | **Fixed.** |
| `Gemini Helium (High)` | `ch12:102–119` | `### Calibration Auxiliary Files...` split the LPGS/ESPA/LGAC bullet list. | **Fixed:** Moved subsection below `LGAC`. |
| `Gemini Helium (High)` | `ch12:170` | Undefined symbols under `SIQS`/`IIQS` formula (`SNF`, `ANF`, `N_DF`, `N_CF`, `DFBP`, `CFBP`, `PCD`, `CRC`, `BQA`). | **Fixed:** Extracted into a callout with full symbol table and `0–9` clamping note. |
| `Gemini Helium (High)` | `ch12:59, 170` | Raw `[Irish 2000]` citation and unreferenced `LSDS-1724` control number. | **Fixed:** Attributed explicitly via `@usgs2024l7handbook` and `@usgs2022l9handbook`. |
| `Gemini Helium (High)` | `ch19:174–176` | `Feb 2017` row appeared above `Mar 2015` and `Sep 27, 2016` in chronology table. | **Fixed:** Reordered chronologically. |
| `Gemini Helium (High)` | `ch03/06/07/09/10/11/12/13/14/15/19/appC` | Unexpanded acronyms on first use per chapter (`NSTC-3`, `CPF`, `ULA`, `VSFB`, `I&T`, `LMOC`, `EROS`, `DOY`, `NIST`, `YB71`, `SZA`, `LMIN`, `VNIR`, `LE90`, `BRDF`, `LP DAAC`, `HDF-EOS`, `MODIS`, `SLA`, `JPL`, `UT1/UTC`, `UTM`, `BIH`, `GLS2000`, `SPOT`, `B2B`, `DOI`, `JPEG`, `ST`, `ETOPO5`, `CMGDEM`, `LDCMLUT`, `ASTER GED`, `GEOS FP-IT`, `MERRA-2`, `SSM`, `MOU`, `PIN`, `FWHM`, `CEOS`, `MODTRAN`, `ESUN`, etc.). | **Fixed:** Expanded on first use across all 12 modified files. |
| `Gemini Helium (High)` | `ch12:102` | Unflagged `GPS` collision (Geometric Processing Subsystem vs. Global Positioning System). | **Fixed:** Disambiguated inline. |
| `Gemini Helium (High)` | `appendices/E-glossary-acronyms.qmd` | New Stage 12 terms absent from Appendix E. | **Fixed:** Added **59** core Stage 12 terms alphabetically (`464 → 523` rows), verified live via `scripts/glossary_links.py --apply` (**522 verified links**: `GCMD=130`, `Wikt=106`, `Wiki=286`; **440** GCMD concepts). |
| `Gemini Helium (High)` | `ch12:116`, `ch12:170`, `ch13:80` | Overly dense paragraphs hurt beginner-to-expert readability. | **Fixed:** Converted L1/L2 file manifest into `tbl-ch12-c2-manifest`, `SIQS`/`IIQS`/ACCA into a callout, and 10 coordinate frames into a numbered list. |
| `Gemini Helium (High)` | `README.md`, `index.qmd`, `appC:83` | Stale pointers omitting `BUGS.md` Part II and Stage 12; ETM+ `ESUN` buried in TIRS `NEΔT` caption. | **Fixed:** Updated `README.md` & `index.qmd`; gave ETM+ `ESUN` its own subsection in Appendix C. |

### P2 — Minor Polish (9/9 Fixed)

- `ch09:154`: Explained `HHHHLLHLL` (`123456678` ordering repeating Format 1/2 Band 6); glossed `"minimum saturation radiances"` as lowest guaranteed non-saturating $L_{\max}$.
- `ch10:173, 177`: Clarified NASA GSFC's NIST-traceable `GLAMR` facility (not NIST-owned) and `"during commissioning"` for `15` dual-orbit lunar scans.
- `ch11:81, 133`: Replaced pre-existing `≤` with `$\le$`; updated `Backup Multi-Satellite Operations Center [bLMOC]`.
- `ch12:110–113`: Updated L7 pattern `L7CPFYYYYMMDD_yyyymmdd.nn` (no underscore), split long monospace tokens across backticked segments for clean PDF wrapping, and noted USGS casing convention.
- `ch13:80, 202`: Converted orbital-frame vectors to LaTeX (`+\mathbf{Y} = \mathbf{Z} \times \mathbf{v}_{\mathrm{inertial}} = -\mathbf{h}`); expanded `align. qtrly.` → `quarterly alignment`.
- `appC`: Standardized `Tab.` → `Table`; trimmed `tbl-appC-oli-tirs` caption by moving FWHM nm and measured L8 SNRs to supplemental note below the table.
- `BUGS.md`: Replaced abbreviated `.../` PDF links with full clickable URLs and noted `pdftotext -layout`.

### Post-Render Visual PDF Inspection Fixes (2 Additional Book-Wide Fixes)
- **70 Greek-in-`\mathrm{...}` LuaLaTeX glyph drops across 9 files:** Visual inspection of rendered PDF pages `168`, `202`, and `376` revealed that LuaLaTeX (`unicode-math`) silently dropped `\mu` and `\Delta` whenever placed *inside* `\mathrm{...}` (printing `W m−2 sr−1 m−1` and `NET` instead of `W m−2 sr−1 µm−1` and `NEΔT`). Moved `\mu` and `\Delta` outside `\mathrm{...}` across all **70** occurrences in `index.qmd`, `ch01`, `ch08`, `ch09`, `ch10`, `ch12`, `ch18`, `appC`, and `appE` (`0` remaining).
- **`tbl-ch12-naming` header collision (`ch12:160`, PDF p. 205):** Moved the two long concrete scene IDs from the table header row into the caption so column headers never overlap.

---

## Verified Clean Checks
- `code/ch12_qa_pixel_and_wrs2.py` (`decode_sr_qa_aerosol`): exact bit-for-bit match to `LSDS-2082` Table 6-4.
- `bib/ch01.bib`, `bib/ch06.bib`, `bib/ch10.bib`: exact match to title/signature pages and CR numbers of all three handbooks.
- `BUGS.md` Part II: zero unredacted PII (`L7-DUH-3` properly redacted), zero grounding redirects, contiguous IDs summing to **132 issues** (`50 + 40 + 42`).

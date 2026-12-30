# Stage 0 Multi-Model Adversarial Review Report

**Stage**: `stage-0b` (Quarto Scaffold, Governance, Validation Tooling & Book Architecture)  
**Reviewers (Distinct LLM Models)**:
- **Reviewer A (Technical, Physics & Architecture Adversary)**: `Gemini 4 Hydrogen (High)`
- **Reviewer B (Pedagogy, Completeness & Academic Style Adversary)**: `Gemini Helium (High)`

---

## Summary Counts
- **P0 (Blocking)**: 3 (Reviewer A: stray `.html` files & HTML build failure; `validate_book.py` missing `merge_bib --check`; `--stage` normalization crash)
- **P1 (Major)**: 12 (4 Technical/Validation from Reviewer A; 8 Pedagogy/Governance/Completeness from Reviewer B)
- **P2 (Minor)**: 12 (3 from Reviewer A; 9 from Reviewer B)

---

## Consolidated Findings & Dispositions

| ID | Source | Severity | Finding Summary | Disposition & Verification |
|:---|:---|:---|:---|:---|
| A-P0-1 | Reviewer A | P0 | Stray root/chapter/appendix `.html` files + HTML render collision | **FIXED**: Removed stray `.html` & `site_libs/`; updated `.gitignore`; standardized `quarto render` for simultaneous HTML + PDF build. |
| A-P0-2 | Reviewer A | P0 | `validate_book.py` did not verify `references.bib` sync against `bib/*.bib` | **FIXED**: Integrated `merge_bib(..., check_only=True)` directly into `validate_book.py`. |
| A-P0-3 | Reviewer A | P0 | `validate_book.py --stage` crashed on `stage-0b` and lacked stage `8` | **FIXED**: Added `normalize_stage()` supporting `0..8`, `stage-0a..stage-8`, and `all`. |
| A-P1-1 | Reviewer A | P1 | Explicit assignment needed for bus thermal control, SEU/rad-hardening, WBVTR/SSR compression, WRS-1/2/3 math, Collection 1→2, uncertainty budgets, user software | **FIXED**: Locked into Stage 2–5 chapter scopes & `LEDGER.md` architecture record. |
| A-P1-2 | Reviewer A | P1 | `validate_book.py` missed narrative `@key`, truncated Wikipedia parens, omitted `reviews/` & `data/` scans, skipped primary URLs | **FIXED**: Upgraded `validate_book.py` regexes, added `reviews/` & `data/` secret/redirect scanning, added `curl`-based primary URL checks & Appendices A–D checks. |
| A-P1-3 | Reviewer A | P1 | `append_ledger.py` lacked validation of `type`, UTC timestamp, string non-emptiness, and concurrency lock | **FIXED**: Added strict schema checks in `load_ledger()` and `fcntl.flock()` in `append_entry()`. |
| A-P1-4 | Reviewer A | P1 | `merge_bib.py` matched `%`-commented `@` lines and allowed empty `bib/` | **FIXED**: Added `strip_comment_lines()` and non-empty `bib_dir` guard. |
| B-P1-1 | Reviewer B | P1 | `index.qmd` exposed beginners to unexplained acronyms & specialist terms | **FIXED**: Added full acronym legend, unit glosses, and cross-references in `index.qmd`. |
| B-P1-2 | Reviewer B | P1 | `#tbl-master-fleet` and 2025–2026 events lacked primary citations & baseline labels | **FIXED**: Added primary USGS/NASA/ASPRS citations in `bib/index.bib` and explicit baseline note. |
| B-P1-3 | Reviewer B | P1 | Cold-start primers missing before Ch. 4, 8, 11, 13, 14 | **FIXED**: Mandated beginner primers at opening of Ch. 1, 4, 8, 11, 13, 14 and Deep Dive callouts in `AGENTS.md`. |
| B-P1-4 | Reviewer B | P1 | `Ch. 15` overloaded (algorithms + software + all science domains + forensics); `Ch. 10` needed calibration scope clarity | **FIXED**: Expanded Part V to 3 chapters (19 chapters total: Ch. 14 Cloud, Ch. 15 Algorithms & User Software, Ch. 16 Science Domains & Societal Impact); retitled Ch. 10 explicitly. |
| B-P1-5 | Reviewer B | P1 | `AGENTS.md` §3 lacked FCB/ATBD/LST/GAO/CRS primary-source list, non-Wikipedia rule, table citations, archival-gap notation, L10 hedging | **FIXED**: Codified all rules in `AGENTS.md` §3. |
| B-P1-6 | Reviewer B | P1 | `LEDGER.md` `seq: 2,3` used generic `"model":"coordinator"` | **FIXED**: Updated `AGENTS.md` §1.2 rule and logged exact coordinator model tier in `LEDGER.md`. |
| B-P1-7 | Reviewer B | P1 | Media block lacked scholarly Further Reading requirement and explicit appendix scoping | **FIXED**: Updated `AGENTS.md` §3.7, `validate_book.py`, and `index.qmd` (added 3 scholarly refs + `gfUYFPWYwXI` 50-year documentary). |
| B-P1-8 | Reviewer B | P1 | Major topics in Topic-Gap Matrix lacked explicit chapter ownership | **FIXED**: Recorded full Topic-Gap Ownership Matrix in `LEDGER.md` architecture update. |
| A-P2 / B-P2 | Both | P2 | Table precision (L2/L6/L7 status, corporate lineage), `rglob` in pytest, `index.qmd` track mapping, LST naming | **FIXED**: Applied in `index.qmd`, `tests/test_code_examples.py`, and `AGENTS.md`. |

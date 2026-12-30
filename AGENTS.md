# AGENTS.md — Operational Governance for *The Landsat Program* Reference Book

This repository contains the academic reference book *The Landsat Program: Politics, Engineering, Data Systems, and Global Earth Observation* along with reproducible Python code, verification scripts, orbital catalog snapshots, and multi-model adversarial review logs.

Every AI agent and contributor operating in this repository **MUST** obey the following rules.

---

## 1. Mandatory `LEDGER.md` JSONL Protocol

`LEDGER.md` is an append-only **JSON Lines (`.jsonl`)** audit log of all prompts, deep topic analyses, architectural decisions, subagent prompts, primary-source research verifications, drafts, adversarial reviews, remediations, verifications, and git commits.

### Format Rules
1. **Strict JSONL only**: Every non-empty line in `LEDGER.md` MUST be a single valid JSON object on one line. Do **not** add Markdown headings, prose, or code fences (` ``` `) to `LEDGER.md`.
2. **Required schema** for every entry:
   ```json
   {"seq":1,"timestamp":"2026-12-30T04:45:47Z","stage":"stage-0a","type":"user_prompt","actor":"user","model":"human","summary":"...","details":{}}
   ```
   - `seq` (int): Strictly contiguous `1, 2, 3, ...`.
   - `timestamp` (str): ISO-8601 UTC timestamp (`YYYY-MM-DDTHH:MM:SSZ`).
   - `stage` (str): Construction stage (`stage-0a`, `stage-0b`, `stage-1`, ..., `stage-8`).
   - `type` (str): One of `user_prompt`, `decision`, `topic_analysis`, `subagent_prompt`, `research`, `draft`, `adversarial_review`, `remediation`, `verification`, `commit`.
   - `actor` (str): `user`, `coordinator`, or the subagent role name.
   - `model` (str): Exact model identifier used (e.g., `human`, `Gemini 4 Neon (High)`, `Gemini 4 Hydrogen (High)`, `Gemini Helium (High)`, `pro`, `flash`). Never log generic placeholders like `"agent"` or `"coordinator"` for `draft`, `adversarial_review`, or `remediation` entries.
   - `summary` (str): Concise one-line description.
   - `details` (object): Structured metadata (e.g., files touched, findings count, commit plan, verification outputs).
3. **Single-writer rule**: Parallel subagents MUST NOT edit `LEDGER.md` directly (to prevent interleaved writes or duplicate `seq` numbers). Only the coordinator appends to `LEDGER.md` via:
   ```bash
   python3 scripts/append_ledger.py --stage <stage> --type <type> --actor <actor> --model <model> --summary "<summary>" --details '<json>'
   ```
4. **Validation**: Before every commit, validate `LEDGER.md` with:
   ```bash
   jq -e . LEDGER.md > /dev/null
   python3 scripts/append_ledger.py --validate-only
   ```

---

## 2. Multi-Model Adversarial Review Requirement

1. **No self-review**: No stage may be reviewed solely by the model that drafted it.
2. **At least two distinct LLM models per stage**: Every stage (`stage-0b` through `stage-8`) must undergo parallel adversarial review by at least two subagents running on **different** LLM models:
   - **Technical, Physics & Factual Adversary**: Independently verifies hardware specifications (CPUs, RAM, storage, solar arrays, batteries, propulsion, frequencies, bit rates, optical/detector parameters, orbital elements), equations, code, and primary references.
   - **Pedagogy, Completeness & Academic Style Adversary**: Audits beginner-to-expert progression, glossary/jargon clarity, required topics (people, companies, failures, software, Wikipedia + verified YouTube links), cross-chapter consistency, and academic tone.
3. **Review artifacts**: All findings and dispositions must be written to `reviews/stage-<N>-adversarial-review.md` and logged in `LEDGER.md`.
4. **Blocking severity rule**: All **P0 (critical factual/math/build/broken-link errors)** and **P1 (major omissions, unexplained jargon, or structural inconsistencies)** findings MUST be remediated and re-verified before committing the stage.

---

## 3. Primary References, Pedagogical Standards, and Link Hygiene

1. **Authoritative primary sources**: Cite primary peer-reviewed literature, NASA NTRS reports, USGS Data Users Handbooks / Fact Sheets / Open-File Reports / Format Control Books (FCBs) / Algorithm Theoretical Basis Documents (ATBDs) / Collection 2 documentation, Landsat Science Team (LST) reports, Cal/Val workshop proceedings, NOAA/NASA Failure Review Board reports, GAO/NASA OIG audits, Congressional/CRS reports, NASA–USGS MOUs, and statutory texts (`P.L. 98-365`, `P.L. 102-555`). **Never** cite Wikipedia, blogs, or secondary news sites as primary evidence for hardware specifications, dates, or policy facts.
2. **Epistemic honesty & standardized archival-gap notation**: Never fabricate or extrapolate specifications. If a low-level subsystem detail (e.g., an internal memory chip size for a retired spacecraft) is absent from public primary documentation, write `[Archival gap: not reported in public primary documentation]`.
3. **Planned/future mission hedging**: All Landsat 10 (restructured Landsat Next) parameters must be explicitly labeled as *preliminary/target baseline as of 2026* and anchored to dated NASA/USGS sources.
4. **Quantitative tables**: Every specification table must carry row-level or column-level primary citations and an explicit data-cutoff or snapshot date.
5. **Beginner-to-expert pedagogy**:
   - Open every major technical domain (**Ch. 1, Ch. 4, Ch. 8, Ch. 11, Ch. 13, Ch. 14**) with a jargon-free, first-principles primer before introducing equations or subsystem specifications.
   - Isolate heavy mathematical derivations (e.g., radiative transfer integrals, $J_2$ perturbation proofs, quaternion kinematics) in clearly labeled "Mathematical Deep Dive" callouts.
   - Expand every acronym on first use per chapter, define every symbol beneath each equation with SI units, and register new technical terms in Appendix E.
   - Use Pandoc `citeproc` author-date citations consistently across HTML and PDF.
6. **Zero grounding redirect URLs**: Never write `vertexaisearch.cloud.google.com/grounding-api-redirect/...` URLs into any file. Always resolve and cite canonical primary URLs (`doi.org`, `usgs.gov`, `nasa.gov`, `ntrs.nasa.gov`, `celestrak.org`, `en.wikipedia.org/wiki/...`, `youtube.com/watch?v=...`).
7. **Every chapter/appendix media & reading block**: `index.qmd`, every numbered chapter (Ch. 1–19), and Appendices A–D (optional for Appendix E Glossary) must include a `## Further Reading, Wikipedia, and Video Resources` section with:
   - At least **2 scholarly primary Further Reading citations** (`[@key]`),
   - At least **2 verified `en.wikipedia.org/wiki/...` links** (HTTP 200), and
   - At least **1 verified `youtube.com/watch?v=...` link** (discovered via video search, verified via YouTube oEmbed, annotated with channel and publication year).
8. **Bibliography workflow**: Chapter authors write per-chapter BibTeX files in `bib/chXX.bib` (or `bib/appX.bib`). The coordinator runs `python3 scripts/merge_bib.py` to compile `references.bib` cleanly without merge conflicts.

---

## 4. Code, Data, and Security Hygiene

1. **Reproducible Python & GEE examples**: All runnable code in `code/` must have offline-runnable unit/smoke tests under `tests/` and pass `pytest -v` without requiring cloud credentials or live network access (clearly distinguish offline-tested logic from optional live-cloud queries).
2. **`git secrets` compliance**: Global `git secrets` hooks are active. **Never** commit real or example strings matching AWS access keys (`AKIA...`), secret keys, or Google API keys (`AIza...`). Use `--no-sign-request`, `requester_pays=True`, or descriptive placeholders like `<YOUR_GCP_PROJECT>`.
3. **Authoritative Orbital Data**: NORAD/COSPAR catalog tables in Appendix B must match fetched CelesTrak SATCAT/GP snapshots stored in `data/satcat_landsat.json` and `data/tle_landsat.txt` with explicit fetch timestamps.

---

## 5. Commit Discipline

Commit at every logical stage (`stage-0a`, `stage-0b`, `stage-1`, ..., `stage-8`) only after:
1. Merging bibliography fragments (`python3 scripts/merge_bib.py`),
2. Running `python3 scripts/validate_book.py --stage <N> --check-urls`,
3. Running `pytest -v` (when code is added or modified),
4. Completing and remediating the multi-model adversarial review,
5. Rendering the entire Quarto book (`quarto render`, producing both HTML and PDF cleanly in `_book/`), and
6. Recording the stage decisions, reviews, remediations, and verification results in `LEDGER.md`.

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
   - `stage` (str): Construction stage (e.g., `stage-0a`, `stage-0b`, `stage-1`, ..., `stage-8`).
   - `type` (str): One of `user_prompt`, `decision`, `topic_analysis`, `subagent_prompt`, `research`, `draft`, `adversarial_review`, `remediation`, `verification`, `commit`.
   - `actor` (str): `user`, `coordinator`, or the subagent role name.
   - `model` (str): Exact model identifier used (e.g., `human`, `Gemini 4 Neon (High)`, `Gemini 4 Hydrogen (High)`, `pro`, `flash`).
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
   - **Pedagogy, Completeness & Academic Style Adversary**: Audits beginner-to-expert progression, glossary/jargon clarity, required topics (people, companies, failures, software, Wikipedia + verified YouTube links), cross-chapter consistency, and academic rigor.
3. **Review artifacts**: All findings and dispositions must be written to `reviews/stage-<N>-adversarial-review.md` and logged in `LEDGER.md`.
4. **Blocking severity rule**: All **P0 (critical factual/math/build/broken-link errors)** and **P1 (major omissions, unexplained jargon, or structural inconsistencies)** findings MUST be remediated and re-verified before committing the stage.

---

## 3. Primary References, Accuracy, and Link Hygiene

1. **Academic precision & epistemic honesty**: Cite primary peer-reviewed literature, NASA NTRS reports, USGS Data Users Handbooks / Fact Sheets / Open-File Reports, NOAA/NASA Failure Review Board reports, and statutory texts (`P.L. 98-365`, `P.L. 102-555`). If a low-level subsystem detail (e.g., an internal memory chip capacity for a retired spacecraft) is absent from public primary documentation, state the archival gap explicitly—never fabricate or extrapolate specs.
2. **Zero grounding redirect URLs**: Never write `vertexaisearch.cloud.google.com/grounding-api-redirect/...` URLs into any file. Always resolve and cite canonical primary URLs (`doi.org`, `usgs.gov`, `nasa.gov`, `ntrs.nasa.gov`, `celestrak.org`, `en.wikipedia.org/wiki/...`, `youtube.com/watch?v=...`).
3. **Every chapter/appendix media block**: Every numbered chapter (and major technical appendix) must include a `## Further Reading, Wikipedia, and Video Resources` section with:
   - At least 2 verified `en.wikipedia.org/wiki/...` links (HTTP 200), and
   - At least 1 verified `youtube.com/watch?v=...` link (discovered via video search and verified via YouTube oEmbed).
4. **Bibliography workflow**: Chapter authors write per-chapter BibTeX files in `bib/chXX.bib` (or `bib/appX.bib`). The coordinator runs `python3 scripts/merge_bib.py` to compile `references.bib` cleanly without merge conflicts.

---

## 4. Code, Data, and Security Hygiene

1. **Reproducible Python & GEE examples**: All runnable code in `code/` must have unit/smoke tests under `tests/` and pass `pytest -v`.
2. **`git secrets` compliance**: Global `git secrets` hooks are active. **Never** commit real or example strings matching AWS access keys (`AKIA...`), secret keys, or Google API keys (`AIza...`). Use `--no-sign-request`, `requester_pays=True`, or descriptive placeholders like `<YOUR_GCP_PROJECT>`.
3. **Authoritative Orbital Data**: NORAD/COSPAR catalog tables in Appendix B must match fetched CelesTrak SATCAT/GP snapshots stored in `data/satcat_landsat.json` and `data/tle_landsat.txt` with explicit fetch timestamps.

---

## 5. Commit Discipline

Commit at every logical stage (`stage-0a`, `stage-0b`, `stage-1`, ..., `stage-8`) only after:
1. Merging bibliography fragments (`python3 scripts/merge_bib.py`),
2. Running `python3 scripts/validate_book.py --stage <N> --check-urls`,
3. Running `pytest -v` (when code is added or modified),
4. Completing and remediating the multi-model adversarial review,
5. Rendering the Quarto book (`quarto render --to html` and `quarto render --to pdf`), and
6. Recording the stage decisions, reviews, remediations, and verification results in `LEDGER.md`.

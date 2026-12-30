#!/usr/bin/env python3
"""Fetch, search, apply, validate, and audit NASA GCMD KMS keywords for the Landsat book."""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import re
import sys
import urllib.request
from pathlib import Path

SCHEMES = [
    "sciencekeywords",
    "platforms",
    "instruments",
    "projects",
    "providers",
    "DataFormat",
    "ProjectionName",
    "rucontenttype",
    "horizontalresolutionrange",
    "temporalresolutionrange",
    "ProductLevelId",
]

SCHEME_LABELS = {
    "sciencekeywords": "Science",
    "platforms": "Platforms",
    "instruments": "Instruments",
    "projects": "Projects",
    "providers": "Providers",
    "DataFormat": "Data Formats",
    "ProjectionName": "Projections",
    "rucontenttype": "URL Types",
    "horizontalresolutionrange": "Spatial Res.",
    "temporalresolutionrange": "Temporal Res.",
    "ProductLevelId": "Product Levels",
}

SCHEME_ORDER = list(SCHEME_LABELS.keys())
GKV_BASE = "https://gkv-keyword.earthdatacloud.nasa.gov/scheme"
KMS_BASE = "https://cmr.earthdata.nasa.gov/kms/concepts/concept_scheme"

GKV_LINK_RE = re.compile(
    r"\[([^\]]+)\]\(https://gkv-keyword\.earthdatacloud\.nasa\.gov/scheme/([A-Za-z0-9_]+)/([0-9a-fA-F-]{36})\)"
)
GKV_URL_RE = re.compile(
    r"https://gkv-keyword\.earthdatacloud\.nasa\.gov/scheme/([A-Za-z0-9_]+)/([0-9a-fA-F-]{36})"
)
LEGACY_GKV_RE = re.compile(r"https?://gcmd\.earthdata\.nasa\.gov/KeywordViewer/")
KEYWORD_LINE_PREFIX = "**NASA GCMD Keywords:**"
HEADING_ANCHOR_RE = re.compile(r"\s*\{#[^}]+\}\s*$")


def content_files() -> list[Path]:
    files = [Path("index.qmd")]
    files.extend(sorted(Path("chapters").glob("*.qmd")))
    for name in (
        "A-diy-ground-station.qmd",
        "B-orbital-catalog.qmd",
        "C-spectral-sensor-reference.qmd",
        "D-code-reproducibility.qmd",
    ):
        p = Path("appendices") / name
        if p.exists():
            files.append(p)
    return files


def strip_anchor(heading_text: str) -> str:
    return HEADING_ANCHOR_RE.sub("", heading_text).strip()


def fetch_schemes(cache_dir: Path, schemes: list[str] = SCHEMES) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    for sc in schemes:
        url = f"{KMS_BASE}/{sc}?format=csv&page_size=2000"
        req = urllib.request.Request(url, headers={"User-Agent": "LandsatBookGCMD/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read().decode("utf-8")
        (cache_dir / f"{sc}.csv").write_text(data, encoding="utf-8")
        rows = list(csv.reader(data.splitlines()))
        print(f"Fetched {sc:26s} | {len(rows)-2:5d} rows | {rows[0][0] if rows else ''}")


def load_kms_cache(cache_dir: Path) -> tuple[dict, dict[tuple[str, str], dict]]:
    meta: dict = {"keyword_version": "", "revision": "", "schemes": {}}
    concepts: dict[tuple[str, str], dict] = {}
    for sc in SCHEMES:
        csv_path = cache_dir / f"{sc}.csv"
        if not csv_path.exists():
            continue
        rows = list(csv.reader(csv_path.open(encoding="utf-8")))
        if len(rows) < 2:
            continue
        banner = rows[0]
        ver = banner[0].split(":", 1)[1].strip() if banner and ":" in banner[0] else ""
        rev = banner[1].split(":", 1)[1].strip() if len(banner) > 1 and ":" in banner[1] else ""
        if ver and not meta["keyword_version"]:
            meta["keyword_version"] = ver
        if rev and not meta["revision"]:
            meta["revision"] = rev
        meta["schemes"][sc] = {"count": len(rows) - 2, "version": ver, "revision": rev}

        hdr = rows[1]
        if "UUID" not in hdr:
            continue
        uid_idx = hdr.index("UUID")
        long_idx = hdr.index("Long_Name") if "Long_Name" in hdr else None
        short_idx = hdr.index("Short_Name") if "Short_Name" in hdr else None

        for r in rows[2:]:
            if len(r) <= uid_idx:
                continue
            uid = r[uid_idx].strip().lower()
            if not uid:
                continue
            non_uid = [x.strip() for x in r[:uid_idx]]
            if sc == "sciencekeywords":
                path_parts = [x for x in non_uid if x]
                label = path_parts[-1] if path_parts else ""
                full_path = " > ".join(path_parts)
                long_name = ""
            elif sc in {"platforms", "instruments", "providers"}:
                short = r[short_idx].strip() if short_idx is not None else ""
                long_name = r[long_idx].strip() if long_idx is not None else ""
                hierarchy = [x.strip() for x in r[: (short_idx or uid_idx)] if x.strip()]
                label = short or (hierarchy[-1] if hierarchy else long_name)
                path_parts = hierarchy + ([short] if short else [])
                full_path = " > ".join(path_parts)
            elif sc == "projects":
                short = r[short_idx].strip() if short_idx is not None else ""
                long_name = r[long_idx].strip() if long_idx is not None else ""
                bucket = r[0].strip()
                label = short or bucket
                full_path = " > ".join(x for x in (bucket, short) if x)
            else:
                path_parts = [x for x in non_uid if x]
                label = path_parts[-1] if path_parts else ""
                full_path = " > ".join(path_parts)
                long_name = ""

            concepts[(sc, uid)] = {
                "scheme": sc,
                "uuid": uid,
                "label": label,
                "full_path": full_path,
                "long_name": long_name,
            }
    return meta, concepts


def parse_subsections(path: Path) -> list[dict]:
    """Return all top-level ## subsections outside fenced code and callout blocks."""
    lines = path.read_text(encoding="utf-8").splitlines()
    in_fence = False
    fence_char = ""
    fence_len = 0
    callout_depth = 0
    heads: list[tuple[int, str]] = []
    for idx, line in enumerate(lines):
        m_f = re.match(r"^(`{3,}|~{3,})", line)
        if m_f:
            marker = m_f.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len and line.strip() == marker:
                in_fence = False
            continue
        if in_fence:
            continue
        if re.match(r"^:{3,}\s*\{", line):
            callout_depth += 1
            continue
        if re.match(r"^:{3,}\s*$", line) and callout_depth > 0:
            callout_depth -= 1
            continue
        if callout_depth > 0:
            continue
        if line.startswith("## "):
            heads.append((idx, line[3:].strip()))

    result: list[dict] = []
    for i, (start_idx, raw_title) in enumerate(heads):
        end_idx = heads[i + 1][0] if i + 1 < len(heads) else len(lines)
        clean_title = strip_anchor(raw_title)
        is_fr = "Further Reading, Wikipedia, and Video Resources" in clean_title
        result.append(
            {
                "file": str(path),
                "line": start_idx + 1,
                "start_idx": start_idx,
                "end_idx": end_idx,
                "raw_heading": raw_title,
                "heading": clean_title,
                "substantive": not is_fr,
            }
        )
    return result


def cmd_list_subsections() -> int:
    out = []
    total_sub = 0
    for f in content_files():
        subs = [s for s in parse_subsections(f) if s["substantive"]]
        total_sub += len(subs)
        out.append(
            {
                "file": str(f),
                "count": len(subs),
                "subsections": [
                    {"line": s["line"], "heading": s["heading"], "raw_heading": s["raw_heading"]}
                    for s in subs
                ],
            }
        )
    print(json.dumps({"total_files": len(out), "total_substantive": total_sub, "files": out}, indent=2))
    return 0


def cmd_search(cache_dir: Path, pattern: str, scheme: str | None, limit: int) -> int:
    _, concepts = load_kms_cache(cache_dir)
    rx = re.compile(pattern, re.I)
    hits = 0
    for (sc, uid), c in concepts.items():
        if scheme and sc != scheme:
            continue
        hay = f"{c['label']} | {c['full_path']} | {c['long_name']}"
        if rx.search(hay):
            extra = f" ({c['long_name']})" if c["long_name"] and c["long_name"] != c["label"] else ""
            print(f"{sc} | {uid} | {c['label']} | {c['full_path']}{extra}")
            hits += 1
            if hits >= limit:
                break
    if hits == 0:
        print("(no matches)")
    return 0


def format_keyword_block(items: list[dict], concepts: dict[tuple[str, str], dict]) -> str:
    grouped: dict[str, list[str]] = {}
    seen: set[tuple[str, str]] = set()
    for it in items:
        sc = it["scheme"]
        uid = it["uuid"].strip().lower()
        if (sc, uid) in seen:
            continue
        seen.add((sc, uid))
        c = concepts[(sc, uid)]
        label = c["label"].replace("[", "(").replace("]", ")")
        url = f"{GKV_BASE}/{sc}/{uid}"
        grouped.setdefault(sc, []).append(f"[{label}]({url})")

    parts = []
    for sc in SCHEME_ORDER:
        if sc in grouped:
            parts.append(f"*{SCHEME_LABELS[sc]}:* {', '.join(grouped[sc])}")
    return f"{KEYWORD_LINE_PREFIX} " + "; ".join(parts) + "."


def apply_to_file(path: Path, file_mapping: dict[str, list[dict]], concepts: dict[tuple[str, str], dict]) -> tuple[int, list[str]]:
    text = path.read_text(encoding="utf-8")
    had_trailing_nl = text.endswith("\n")
    lines = text.splitlines()
    subs = [s for s in parse_subsections(path) if s["substantive"]]

    # Normalize mapping keys by stripping {#sec-...} anchors
    norm_map: dict[str, list[dict]] = {strip_anchor(k): v for k, v in file_mapping.items()}
    errors: list[str] = []

    # Process in reverse so line indices stay valid
    applied = 0
    for s in reversed(subs):
        heading = s["heading"]
        if heading not in norm_map:
            errors.append(f"{path}: missing mapping for subsection {heading!r} (line {s['line']})")
            continue
        items = norm_map[heading]
        if not items:
            errors.append(f"{path}: empty mapping for subsection {heading!r}")
            continue
        for it in items:
            key = (it["scheme"], it["uuid"].strip().lower())
            if key not in concepts:
                errors.append(f"{path} [{heading}]: unknown KMS concept {key}")
        if errors:
            continue

        block = format_keyword_block(items, concepts)
        body = lines[s["start_idx"] + 1 : s["end_idx"]]

        # Remove any existing GCMD keyword line (idempotency)
        body = [ln for ln in body if not ln.startswith(KEYWORD_LINE_PREFIX)]

        # Trim trailing blank lines
        while body and body[-1].strip() == "":
            body.pop()

        # If a horizontal rule `---` sits at the very end, insert GCMD line right before it
        trailing_hr: list[str] = []
        if body and body[-1].strip() == "---":
            trailing_hr = ["", body.pop()]
            while body and body[-1].strip() == "":
                body.pop()

        # Verify we aren't leaving an unclosed code fence or callout block
        fence_open = False
        callout_depth = 0
        for ln in body:
            if re.match(r"^(`{3,}|~{3,})", ln):
                fence_open = not fence_open
            elif not fence_open:
                if re.match(r"^:{3,}\s*\{", ln):
                    callout_depth += 1
                elif re.match(r"^:{3,}\s*$", ln) and callout_depth > 0:
                    callout_depth -= 1
        if fence_open:
            errors.append(f"{path} [{heading}]: unclosed code fence detected")
            continue
        if callout_depth != 0:
            errors.append(f"{path} [{heading}]: unclosed callout block (depth={callout_depth})")
            continue

        new_body = body + ["", block] + trailing_hr + [""]
        lines[s["start_idx"] + 1 : s["end_idx"]] = new_body
        applied += 1

    if errors:
        return applied, errors

    new_text = "\n".join(lines) + ("\n" if had_trailing_nl or True else "")
    path.write_text(new_text, encoding="utf-8")
    return applied, []


def cmd_apply(mapping_path: Path, cache_dir: Path, snapshot_path: Path) -> int:
    meta, concepts = load_kms_cache(cache_dir)
    if not concepts:
        print(f"ERROR: No KMS concepts loaded from {cache_dir}", file=sys.stderr)
        return 1

    raw = json.loads(mapping_path.read_text(encoding="utf-8"))
    all_errors: list[str] = []
    used_keys: set[tuple[str, str]] = set()

    # Pre-validate ALL entries before touching any file
    files = content_files()
    file_strs = {str(f): f for f in files}
    for f_str in file_strs:
        if f_str not in raw:
            all_errors.append(f"Mapping missing file {f_str}")
            continue
        f_map = {strip_anchor(k): v for k, v in raw[f_str].items()}
        subs = [s for s in parse_subsections(file_strs[f_str]) if s["substantive"]]
        for s in subs:
            if s["heading"] not in f_map:
                all_errors.append(f"{f_str}: missing subsection {s['heading']!r}")
                continue
            items = f_map[s["heading"]]
            if not items:
                all_errors.append(f"{f_str}: empty keyword list for {s['heading']!r}")
            for it in items:
                key = (it["scheme"], it["uuid"].strip().lower())
                if key not in concepts:
                    all_errors.append(f"{f_str} [{s['heading']}]: invalid (scheme, uuid) = {key}")
                else:
                    used_keys.add(key)

    if all_errors:
        for e in all_errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1

    total_applied = 0
    for f_str, f in file_strs.items():
        n, errs = apply_to_file(f, raw[f_str], concepts)
        if errs:
            all_errors.extend(errs)
        total_applied += n

    if all_errors:
        for e in all_errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1

    # Also include any UUIDs referenced in BUGS.md if it exists
    bugs_path = Path("BUGS.md")
    if bugs_path.exists():
        for sc, uid in GKV_URL_RE.findall(bugs_path.read_text(encoding="utf-8")):
            k = (sc, uid.lower())
            if k in concepts:
                used_keys.add(k)

    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snap_concepts = {
        f"{sc}/{uid}": concepts[(sc, uid)]
        for sc, uid in sorted(used_keys)
    }
    snapshot = {
        "source": "NASA CMR KMS API (https://cmr.earthdata.nasa.gov/kms)",
        "viewer_base": GKV_BASE,
        "keyword_version": meta["keyword_version"],
        "revision": meta["revision"],
        "fetched_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "concept_count": len(snap_concepts),
        "concepts": snap_concepts,
    }
    snapshot_path.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Applied GCMD keywords to {total_applied} subsections across {len(file_strs)} files.")
    print(f"Wrote {snapshot_path} with {len(snap_concepts)} unique verified concepts (KMS v{meta['keyword_version']}).")
    return 0


def sync_snapshot_with_bugs(cache_dir: Path, snapshot_path: Path) -> int:
    """Ensure any valid GKV UUIDs cited in BUGS.md are recorded in the offline snapshot."""
    bugs_path = Path("BUGS.md")
    if not bugs_path.exists() or not snapshot_path.exists():
        return 0
    meta, concepts = load_kms_cache(cache_dir)
    snap = json.loads(snapshot_path.read_text(encoding="utf-8"))
    snap_concepts = snap.get("concepts", {})
    added = 0
    for sc, uid in GKV_URL_RE.findall(bugs_path.read_text(encoding="utf-8")):
        uid_l = uid.lower()
        k = f"{sc}/{uid_l}"
        if k not in snap_concepts and (sc, uid_l) in concepts:
            snap_concepts[k] = concepts[(sc, uid_l)]
            added += 1
    if added:
        snap["concepts"] = dict(sorted(snap_concepts.items()))
        snap["concept_count"] = len(snap_concepts)
        if meta["keyword_version"]:
            snap["keyword_version"] = meta["keyword_version"]
        snapshot_path.write_text(json.dumps(snap, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Added {added} BUGS.md concepts to {snapshot_path} (total {len(snap_concepts)}).")
    return 0


def validate_repo(snapshot_path: Path = Path("data/gcmd_used_concepts.json")) -> list[str]:
    errors: list[str] = []
    if not snapshot_path.exists():
        return [f"Missing GCMD snapshot file: {snapshot_path}"]
    snap = json.loads(snapshot_path.read_text(encoding="utf-8"))
    known: dict[str, dict] = snap.get("concepts", {})

    total_sub = 0
    covered_sub = 0
    total_links = 0

    for f in content_files():
        txt = f.read_text(encoding="utf-8")
        if LEGACY_GKV_RE.search(txt):
            errors.append(f"{f}: contains legacy gcmd.earthdata.nasa.gov/KeywordViewer/ URL")

        lines = txt.splitlines()
        subs = [s for s in parse_subsections(f) if s["substantive"]]
        for s in subs:
            total_sub += 1
            body = lines[s["start_idx"] + 1 : s["end_idx"]]
            kw_lines = [ln for ln in body if ln.startswith(KEYWORD_LINE_PREFIX)]
            if len(kw_lines) == 0:
                errors.append(f"{f}:{s['line']}: missing '{KEYWORD_LINE_PREFIX}' in ## {s['heading']}")
                continue
            if len(kw_lines) > 1:
                errors.append(f"{f}:{s['line']}: multiple '{KEYWORD_LINE_PREFIX}' blocks in ## {s['heading']}")
            covered_sub += 1

            seen_in_sub: set[str] = set()
            for kw_ln in kw_lines:
                matches = GKV_LINK_RE.findall(kw_ln)
                if not matches:
                    errors.append(f"{f}:{s['line']}: no valid GKV links in '{KEYWORD_LINE_PREFIX}' for ## {s['heading']}")
                for label, sc, uid in matches:
                    uid_l = uid.lower()
                    k = f"{sc}/{uid_l}"
                    total_links += 1
                    if k in seen_in_sub:
                        errors.append(f"{f}:{s['line']}: duplicate GCMD link {k} in ## {s['heading']}")
                    seen_in_sub.add(k)
                    if k not in known:
                        errors.append(f"{f}:{s['line']}: unknown GCMD concept {k} (not in {snapshot_path})")
                    else:
                        exp_label = known[k]["label"].replace("[", "(").replace("]", ")")
                        if label != exp_label:
                            errors.append(f"{f}:{s['line']}: label mismatch for {k}: got {label!r}, expected {exp_label!r}")

    bugs_path = Path("BUGS.md")
    if bugs_path.exists():
        btxt = bugs_path.read_text(encoding="utf-8")
        # Ignore documented example of legacy URL inside code/backticks
        for m in GKV_URL_RE.finditer(btxt):
            sc, uid = m.group(1), m.group(2).lower()
            if uid == "00000000-0000-0000-0000-000000000000":
                continue
            k = f"{sc}/{uid}"
            if k not in known:
                errors.append(f"BUGS.md: concept {k} not found in {snapshot_path}")

    if not errors:
        print(
            f"[PASS] GCMD validation: {covered_sub}/{total_sub} substantive subsections covered, "
            f"{total_links} links, {len(known)} verified concepts (KMS v{snap.get('keyword_version', '?')})"
        )
    return errors


def cmd_audit_bugs(cache_dir: Path, live_check: bool) -> int:
    meta, concepts = load_kms_cache(cache_dir)
    report: dict = {
        "kms_version": meta["keyword_version"],
        "kms_revision": meta["revision"],
        "scheme_counts": {k: v["count"] for k, v in meta["schemes"].items()},
        "duplicate_short_names": {},
        "specific_checks": {},
        "missing_terms": {},
        "live_checks": {},
    }

    # Check exact duplicates inside key schemes
    for sc in ("platforms", "instruments", "projects"):
        by_label: dict[str, list[dict]] = {}
        for (s, uid), c in concepts.items():
            if s == sc and c["label"]:
                by_label.setdefault(c["label"].upper(), []).append(c)
        dups = {
            lbl: [{"uuid": x["uuid"], "path": x["full_path"], "long_name": x["long_name"]} for x in lst]
            for lbl, lst in sorted(by_label.items())
            if len(lst) > 1
        }
        report["duplicate_short_names"][sc] = {
            k: v for k, v in dups.items()
            if k in {"LANDSAT", "NIMBUS", "ATLAS", "GNSS RECEIVER", "LANDSAT-7", "LANDSAT 7", "DMSP", "GOES", "NOAA", "MODIS", "AVIRIS", "LIDAR", "GPS"}
        }

    # Specific naming/metadata checks
    inspect_uuids = {
        "EnMAP": ("platforms", "edd3cc77-31a1-4ed3-8da4-64a9554aa6fa"),
        "VIIRS": ("instruments", "dd7c719e-5767-4ceb-b83a-66c1401dab4a"),
        "OLCI": ("instruments", "65ed042c-df53-4afb-8b6a-1ea16958015d"),
        "Sentinel-2 MSI": ("instruments", "fc57a9a0-a287-4bcf-a517-20811b55596b"),
        "SWOT": ("platforms", "63b6f3d6-3e9a-40c9-ae91-13f580c7b6c3"),
        "SPOT-1": ("platforms", "807f2f4d-1c2e-43ed-87f2-17d7dcced093"),
        "WORLDVIEW-3": ("platforms", "dfb49f10-0755-464f-96b1-fc037802c86d"),
        "CBERS-1": ("platforms", "0303de56-025a-416c-8a2e-ac14979dc455"),
        "CBERS-4A": ("platforms", "3c6f91fd-5abc-4007-ad96-cc585b38b1b1"),
        "Urban Heat Island": ("sciencekeywords", "5ce8b673-cdb9-4000-ad00-774d1c67c1b1"),
        "AWS (provider)": ("providers", "37e8cd0f-4d14-4f87-8c23-b33fb3b89c12"),
        "LANDSAT 7 (project)": ("projects", "2152ab3d-a5fe-4878-b607-be79b6584088"),
        "LANDSAT-7 (project)": ("projects", "3e2cc17e-c2c4-4451-905b-e44381447f71"),
        "NAD83 / UTM zone 17N": ("ProjectionName", "175c8ba4-4e82-4017-a3eb-2513a3899332"),
    }
    for name, k in inspect_uuids.items():
        if k in concepts:
            report["specific_checks"][name] = concepts[k]

    # Verify missing terms across expected schemes
    missing_checks = {
        "platforms": [
            r"\bLANDSAT[- ]?10\b", r"\bLANDSAT NEXT\b", r"\bRESOURCESAT\b", r"\bTRISHNA\b",
            r"\bLSTM\b", r"\bCHIME\b", r"\bSBG\b", r"\bTDRSS\b", r"\bTDRS\b", r"\bSUPERDOVE\b", r"\bNEON\b",
            r"\bRADCALNET\b",
        ],
        "instruments": [
            r"\bLANDIS\b", r"\bETM\b(?!\+)", r"\bMUX\b", r"\bHYMAP\b", r"\bNIROPS\b", r"\bMULTIGAS\b",
            r"\bCIMEL\b", r"\bNEON AOP\b", r"\bTILTMETER", r"\bNISAR\b",
        ],
        "projects": [
            r"\bOPENET\b", r"\bMTBS\b", r"\bNLCD\b", r"\bLCMAP\b", r"\bPRODES\b", r"\bDETER\b",
            r"\bRADCALNET\b", r"\bSLI\b", r"SUSTAINABLE LAND IMAGING", r"\b3DEP\b", r"\bNAIP\b",
            r"\bLIMA\b", r"\bGOLIVE\b", r"\bITS_LIVE\b", r"\bCDL\b", r"\bLACIE\b", r"\bLANDSAT[- ]?8\b",
            r"\bLANDSAT[- ]?9\b", r"\bSNOTEL\b", r"\bAMERIFLUX\b", r"\bFLUXNET\b",
        ],
        "providers": [
            r"AMAZON WEB SERVICES", r"\bMAXAR\b", r"\bEOSAT\b", r"\bNORTHROP GRUMMAN\b",
            r"\bBAE SYSTEMS\b", r"\bBALL AEROSPACE\b", r"\bUSGS/EROS\b", r"\bUSFS\b",
        ],
        "DataFormat": [
            r"\bSTAC\b", r"\bGEOPARQUET\b", r"\bCLOUD OPTIMIZED GEOTIFF\b",
        ],
        "ProjectionName": [
            r"\bWRS-?[123]\b", r"\bWORLDWIDE REFERENCE SYSTEM\b", r"\bMGRS\b", r"\bWGS\s*84\b", r"\bUTM\b",
        ],
        "sciencekeywords": [
            r"BURN SEVERITY", r"IMPERVIOUS", r"THERMOKARST", r"NORMALIZED BURN RATIO",
            r"TASSELED CAP", r"CLOUD MASK", r"ORTHORECTIFICATION", r"ANALYSIS READY DATA",
            r"SYNTHETIC APERTURE RADAR", r"OPEN DATA", r"CLOUD COMPUTING", r"DATA FUSION",
            r"TIME SERIES", r"MALARIA", r"CHOLERA", r"HUMAN RIGHTS", r"WATER RIGHTS",
            r"ENVIRONMENTAL LAW", r"EVAPOTRANSPIRATION", r"LAND SURFACE TEMPERATURE",
            r"RADIOMETRIC CALIBRATION", r"SPACECRAFT", r"PROPULSION", r"TELEMETRY", r"RADIO FREQUENCY",
        ],
    }
    for sc, patterns in missing_checks.items():
        sc_items = [c for (s, _), c in concepts.items() if s == sc]
        out_sc = {}
        for pat in patterns:
            rx = re.compile(pat, re.I)
            hits = [
                f"{c['label']} ({c['uuid']})"
                for c in sc_items
                if rx.search(f"{c['label']} | {c['full_path']} | {c['long_name']}")
            ]
            out_sc[pat] = {"count": len(hits), "sample": hits[:3]}
        report["missing_terms"][sc] = out_sc

    if live_check:
        # Check legacy redirect drops path & invalid UUID returns 200
        try:
            req = urllib.request.Request(
                "https://gcmd.earthdata.nasa.gov/KeywordViewer/scheme/sciencekeywords/a956d045-3b12-441c-8a18-fac7d33b2b4e",
                headers={"User-Agent": "Mozilla/5.0"},
                method="HEAD",
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                report["live_checks"]["legacy_viewer_redirect"] = {"status": r.status, "final_url": r.geturl()}
        except Exception as exc:  # noqa: BLE001
            report["live_checks"]["legacy_viewer_redirect"] = {"error": str(exc)}
        try:
            req = urllib.request.Request(
                f"{GKV_BASE}/sciencekeywords/00000000-0000-0000-0000-000000000000",
                headers={"User-Agent": "Mozilla/5.0"},
                method="HEAD",
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                report["live_checks"]["invalid_uuid_status"] = r.status
        except Exception as exc:  # noqa: BLE001
            report["live_checks"]["invalid_uuid_status"] = {"error": str(exc)}

    print(json.dumps(report, indent=2))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="NASA GCMD KMS/GKV tooling for Landsat book")
    p.add_argument("--cache-dir", type=Path, default=Path("/tmp/gcmd_v25_5"))
    p.add_argument("--snapshot", type=Path, default=Path("data/gcmd_used_concepts.json"))
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--list-subsections", action="store_true")
    p.add_argument("--search", type=str)
    p.add_argument("--scheme", type=str)
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--apply", type=Path)
    p.add_argument("--sync-bugs", action="store_true")
    p.add_argument("--validate", action="store_true")
    p.add_argument("--audit-bugs", action="store_true")
    p.add_argument("--live-check", action="store_true")
    args = p.parse_args()

    if args.fetch:
        fetch_schemes(args.cache_dir)
        return 0
    if args.list_subsections:
        return cmd_list_subsections()
    if args.search is not None:
        return cmd_search(args.cache_dir, args.search, args.scheme, args.limit)
    if args.apply is not None:
        return cmd_apply(args.apply, args.cache_dir, args.snapshot)
    if args.sync_bugs:
        return sync_snapshot_with_bugs(args.cache_dir, args.snapshot)
    if args.audit_bugs:
        return cmd_audit_bugs(args.cache_dir, args.live_check)
    if args.validate:
        errs = validate_repo(args.snapshot)
        if errs:
            for e in errs:
                print(f"[FAIL] {e}", file=sys.stderr)
            return 1
        return 0
    p.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

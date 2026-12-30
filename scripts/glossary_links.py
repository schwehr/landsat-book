#!/usr/bin/env python3
"""Verify, snapshot, apply, and validate NASA GCMD, Wiktionary, and Wikipedia links in Appendix E."""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gcmd_tools import GKV_BASE, load_kms_cache  # noqa: E402

GLOSSARY_PATH = Path("appendices/E-glossary-acronyms.qmd")
SNAPSHOT_PATH = Path("data/glossary_links_snapshot.json")
GCMD_SNAPSHOT_PATH = Path("data/gcmd_used_concepts.json")
USER_AGENT = "LandsatBookGlossary/1.0 (https://github.com/schwehr/landsat-book; schwehr@gmail.com)"

FORBIDDEN_GCMD = {
    ("providers", "37e8cd0f-4d14-4f87-8c23-b33fb3b89c12"),  # WeatherBug AWS
    ("projects", "f6ee137c-80ea-4ca3-85d3-21d331671a98"),   # Norwegian ARD
    ("instruments", "2380ecc6-b5ae-4ad8-a56a-9740166465aa"),  # Star Tracker under Radar Altimeters
    ("instruments", "b08d8f27-9552-45f8-b5b1-f2ce993811ff"),  # STR under Radar Altimeters
    ("instruments", "18919103-a3e9-4c28-a5cb-81c76e3baeaa"),  # SWARM-STR under Radar Altimeters
    ("instruments", "e1539872-b5fd-43e9-b67b-7b4252885aa0"),  # UTIG IMU under Radar Altimeters
    ("instruments", "f0aac4fb-b886-4333-a947-3fede8da1f5b"),  # airborne ATLAS
    ("platforms", "3cc4a1e8-3b94-4567-90b3-32137aec2d9e"),   # duplicate parent Landsat
    ("projects", "2152ab3d-a5fe-4878-b607-be79b6584088"),    # duplicate LANDSAT 7
    ("providers", "2112a825-73c6-4b75-b33c-cc6e705a39ce"),   # ESA/ED Ecological Society
    ("providers", "5fea4160-25a7-44b5-bfba-ef140fdffaf4"),   # duplicate bare USGS
    ("providers", "97d229ff-6693-4b97-bc16-33ab5c9f1661"),   # duplicate DOI
    ("DataFormat", "c0158436-501c-47e5-9a92-6416ef81d0b9"),  # CEOS tape format, not agency forum
}

TABLE_HEADER_RE = re.compile(r"^\|\s*Term / Acronym\s*\|")
ROW_RE = re.compile(r"^\|\s*\*\*([^*]+)\*\*\s*\|")


def _mw_url(site: str, title: str) -> str:
    slug = title.replace(" ", "_")
    # Keep common readable URL characters unescaped per MediaWiki convention
    encoded = urllib.parse.quote(slug, safe="(),-.:/_'")
    return f"https://{site}/wiki/{encoded}"


def _batch_verify_mediawiki(site: str, titles: list[str], check_disambig: bool) -> dict[str, dict]:
    """Query MediaWiki API in batches of 40 titles and resolve redirects."""
    unique = sorted({t for t in titles if t})
    result: dict[str, dict] = {}
    for i in range(0, len(unique), 40):
        chunk = unique[i : i + 40]
        params = {
            "action": "query",
            "titles": "|".join(chunk),
            "redirects": "1",
            "format": "json",
        }
        if check_disambig:
            params["prop"] = "pageprops|description"
            params["ppprop"] = "disambiguation"
        url = f"https://{site}/w/api.php?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        q = data.get("query", {})
        norm_map = {n["from"]: n["to"] for n in q.get("normalized", [])}
        redir_map = {r["from"]: r["to"] for r in q.get("redirects", [])}
        pages = {}
        for p in q.get("pages", {}).values():
            pages[p["title"]] = p

        for orig in chunk:
            cur = orig
            cur = norm_map.get(cur, cur)
            seen = set()
            while cur in redir_map and cur not in seen:
                seen.add(cur)
                cur = redir_map[cur]
            p = pages.get(cur, {})
            missing = "missing" in p or not p.get("pageid")
            disambig = "disambiguation" in p.get("pageprops", {}) if check_disambig else False
            result[orig] = {
                "exists": not missing,
                "canonical_title": cur if not missing else None,
                "disambiguation": disambig,
                "description": p.get("description", ""),
                "url": _mw_url(site, cur) if (not missing and not disambig) else None,
            }
    return result


def format_links_cell(entry: dict) -> str:
    parts: list[str] = []
    if entry.get("gcmd"):
        g = entry["gcmd"]
        parts.append(f"[GCMD]({g['url']})")
    if entry.get("wiktionary"):
        w = entry["wiktionary"]
        parts.append(f"[Wikt]({w['url']})")
    if entry.get("wikipedia"):
        wp = entry["wikipedia"]
        parts.append(f"[Wiki]({wp['url']})")
    return " · ".join(parts) if parts else "—"


def cmd_apply(mapping_path: Path, cache_dir: Path) -> int:
    meta, concepts = load_kms_cache(cache_dir)
    raw: dict[str, dict] = json.loads(mapping_path.read_text(encoding="utf-8"))

    wp_titles = [v["wikipedia"] for v in raw.values() if v.get("wikipedia")]
    wt_titles = [v["wiktionary"] for v in raw.values() if v.get("wiktionary")]
    print(f"Verifying {len(set(wp_titles))} Wikipedia titles and {len(set(wt_titles))} Wiktionary titles via API...")
    wp_check = _batch_verify_mediawiki("en.wikipedia.org", wp_titles, check_disambig=True)
    wt_check = _batch_verify_mediawiki("en.wiktionary.org", wt_titles, check_disambig=False)

    errors: list[str] = []
    resolved: dict[str, dict] = {}
    used_gcmd: dict[str, dict] = {}

    for term, item in raw.items():
        g_out = None
        if item.get("gcmd"):
            sc = item["gcmd"]["scheme"]
            uid = item["gcmd"]["uuid"].strip().lower()
            if (sc, uid) in FORBIDDEN_GCMD:
                errors.append(f"{term}: forbidden GCMD homonym/duplicate {(sc, uid)}")
            elif (sc, uid) not in concepts:
                errors.append(f"{term}: unknown GCMD concept {(sc, uid)}")
            else:
                c = concepts[(sc, uid)]
                g_out = {
                    "scheme": sc,
                    "uuid": uid,
                    "label": c["label"],
                    "url": f"{GKV_BASE}/{sc}/{uid}",
                }
                used_gcmd[f"{sc}/{uid}"] = c

        wt_out = None
        if item.get("wiktionary"):
            t = item["wiktionary"]
            res = wt_check[t]
            if not res["exists"]:
                errors.append(f"{term}: Wiktionary page missing: {t!r}")
            else:
                wt_out = {"title": res["canonical_title"], "url": res["url"]}

        wp_out = None
        if item.get("wikipedia"):
            t = item["wikipedia"]
            res = wp_check[t]
            if not res["exists"]:
                errors.append(f"{term}: Wikipedia page missing: {t!r}")
            elif res["disambiguation"]:
                errors.append(f"{term}: Wikipedia page is a disambiguation page: {t!r} -> {res['canonical_title']!r}")
            else:
                wp_out = {
                    "title": res["canonical_title"],
                    "url": res["url"],
                    "description": res["description"],
                }

        resolved[term] = {"gcmd": g_out, "wiktionary": wt_out, "wikipedia": wp_out}

    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1

    # Rewrite Appendix E tables cleanly (idempotent for 4-col or 5-col existing tables)
    lines = GLOSSARY_PATH.read_text(encoding="utf-8").splitlines()
    new_lines: list[str] = []
    in_callout = False
    in_main_table = False
    updated_rows = 0
    missing_terms: list[str] = []

    for ln in lines:
        if ln.startswith(":::"):
            in_callout = not in_callout
            new_lines.append(ln)
            continue
        if in_callout:
            new_lines.append(ln)
            continue

        if TABLE_HEADER_RE.match(ln):
            in_main_table = True
            new_lines.append("| Term / Acronym | Full Name | Concise Definition | Ch. | Links |")
            continue
        if in_main_table and re.match(r"^\|\s*:?---+", ln):
            new_lines.append("| :---------- | :--------------- | :-------------------------------- | :---------- | :------------------ |")
            continue
        if in_main_table and ln.startswith("| **"):
            m = ROW_RE.match(ln)
            if not m:
                new_lines.append(ln)
                continue
            term = m.group(1).strip()
            parts = [c.strip() for c in ln.strip().strip("|").split("|")]
            if term not in resolved:
                missing_terms.append(term)
                new_lines.append(ln)
                continue
            link_cell = format_links_cell(resolved[term])
            new_lines.append(f"| {parts[0]} | {parts[1]} | {parts[2]} | {parts[3]} | {link_cell} |")
            updated_rows += 1
            continue
        if in_main_table and not ln.startswith("|"):
            in_main_table = False

        new_lines.append(ln)

    if missing_terms:
        print(f"[FAIL] Missing mappings for glossary terms: {missing_terms}", file=sys.stderr)
        return 1

    GLOSSARY_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

    gcmd_n = sum(1 for v in resolved.values() if v["gcmd"])
    wt_n = sum(1 for v in resolved.values() if v["wiktionary"])
    wp_n = sum(1 for v in resolved.values() if v["wikipedia"])
    any_n = sum(1 for v in resolved.values() if v["gcmd"] or v["wiktionary"] or v["wikipedia"])

    snap = {
        "source": "NASA GCMD KMS v25.5 + en.wiktionary.org + en.wikipedia.org MediaWiki APIs",
        "gcmd_keyword_version": meta["keyword_version"],
        "gcmd_revision": meta["revision"],
        "verified_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "row_count": len(resolved),
        "counts": {
            "gcmd": gcmd_n,
            "wiktionary": wt_n,
            "wikipedia": wp_n,
            "rows_with_any_link": any_n,
            "total_links": gcmd_n + wt_n + wp_n,
        },
        "entries": dict(sorted(resolved.items())),
    }
    SNAPSHOT_PATH.write_text(json.dumps(snap, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")

    # Sync any new GCMD UUIDs into data/gcmd_used_concepts.json
    if GCMD_SNAPSHOT_PATH.exists():
        gsnap = json.loads(GCMD_SNAPSHOT_PATH.read_text(encoding="utf-8"))
        added = 0
        for k, v in used_gcmd.items():
            if k not in gsnap["concepts"]:
                gsnap["concepts"][k] = v
                added += 1
        if added:
            gsnap["concepts"] = dict(sorted(gsnap["concepts"].items()))
            gsnap["concept_count"] = len(gsnap["concepts"])
            GCMD_SNAPSHOT_PATH.write_text(json.dumps(gsnap, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(f"Added {added} new glossary GCMD concepts to {GCMD_SNAPSHOT_PATH} (total {gsnap['concept_count']}).")

    print(
        f"Updated {updated_rows} glossary rows in {GLOSSARY_PATH}: "
        f"GCMD={gcmd_n}, Wiktionary={wt_n}, Wikipedia={wp_n}, "
        f"any_link={any_n}/{updated_rows}, total={gcmd_n + wt_n + wp_n}"
    )
    return 0


def extract_badge_links(cell: str) -> list[tuple[str, str]]:
    """Parse [GCMD|Wikt|Wiki](url) links safely allowing balanced parentheses inside URLs."""
    results: list[tuple[str, str]] = []
    pos = 0
    pat = re.compile(r"\[(GCMD|Wikt|Wiki)\]\(")
    while True:
        m = pat.search(cell, pos)
        if not m:
            break
        badge = m.group(1)
        start = m.end()
        depth = 1
        i = start
        while i < len(cell) and depth > 0:
            if cell[i] == "(":
                depth += 1
            elif cell[i] == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        if depth == 0:
            results.append((badge, cell[start:i]))
            pos = i + 1
        else:
            break
    return results


def validate_glossary_links(
    glossary_path: Path = GLOSSARY_PATH,
    snapshot_path: Path = SNAPSHOT_PATH,
    gcmd_snapshot_path: Path = GCMD_SNAPSHOT_PATH,
) -> list[str]:
    errors: list[str] = []
    if not snapshot_path.exists():
        return [f"Missing glossary links snapshot: {snapshot_path}"]
    snap = json.loads(snapshot_path.read_text(encoding="utf-8"))
    entries: dict[str, dict] = snap.get("entries", {})
    gcmd_known: dict = {}
    if gcmd_snapshot_path.exists():
        gcmd_known = json.loads(gcmd_snapshot_path.read_text(encoding="utf-8")).get("concepts", {})

    lines = glossary_path.read_text(encoding="utf-8").splitlines()
    in_callout = False
    seen_terms: set[str] = set()
    link_counts = {"GCMD": 0, "Wikt": 0, "Wiki": 0}

    for idx, ln in enumerate(lines, 1):
        if ln.startswith(":::"):
            in_callout = not in_callout
            continue
        if in_callout or not ln.startswith("| **"):
            continue
        m = ROW_RE.match(ln)
        if not m:
            continue
        term = m.group(1).strip()
        seen_terms.add(term)
        parts = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(parts) != 5:
            errors.append(f"{glossary_path}:{idx}: row {term!r} has {len(parts)} columns (expected 5)")
            continue
        if term not in entries:
            errors.append(f"{glossary_path}:{idx}: term {term!r} missing from {snapshot_path}")
            continue
        links_cell = parts[4]
        expected = format_links_cell(entries[term])
        if links_cell != expected:
            errors.append(f"{glossary_path}:{idx}: link cell mismatch for {term!r}")
        for badge, url in extract_badge_links(links_cell):
            link_counts[badge] += 1
            if badge == "GCMD":
                gm = re.match(r"^https://gkv-keyword\.earthdatacloud\.nasa\.gov/scheme/([A-Za-z0-9_]+)/([0-9a-f-]{36})$", url)
                if not gm:
                    errors.append(f"{glossary_path}:{idx}: bad GCMD URL for {term!r}: {url}")
                else:
                    key = (gm.group(1), gm.group(2))
                    if key in FORBIDDEN_GCMD:
                        errors.append(f"{glossary_path}:{idx}: forbidden GCMD homonym/duplicate for {term!r}: {key}")
                    if gcmd_known and f"{gm.group(1)}/{gm.group(2)}" not in gcmd_known:
                        errors.append(f"{glossary_path}:{idx}: GCMD URL not in {gcmd_snapshot_path}: {url}")
            elif badge == "Wikt" and not url.startswith("https://en.wiktionary.org/wiki/"):
                errors.append(f"{glossary_path}:{idx}: bad Wiktionary URL for {term!r}: {url}")
            elif badge == "Wiki" and not url.startswith("https://en.wikipedia.org/wiki/"):
                errors.append(f"{glossary_path}:{idx}: bad Wikipedia URL for {term!r}: {url}")

    if len(seen_terms) != len(entries):
        errors.append(f"Glossary row count {len(seen_terms)} != snapshot entry count {len(entries)}")

    if not errors:
        total = sum(link_counts.values())
        print(
            f"[PASS] Glossary links validation: {len(seen_terms)} rows, {total} links "
            f"(GCMD={link_counts['GCMD']}, Wikt={link_counts['Wikt']}, Wiki={link_counts['Wiki']})"
        )
    return errors


def main() -> int:
    p = argparse.ArgumentParser(description="Manage NASA GCMD, Wiktionary, and Wikipedia links in Appendix E")
    p.add_argument("--cache-dir", type=Path, default=Path("/tmp/gcmd_v25_5"))
    p.add_argument("--apply", type=Path)
    p.add_argument("--validate", action="store_true")
    args = p.parse_args()

    if args.apply is not None:
        return cmd_apply(args.apply, args.cache_dir)
    if args.validate:
        errs = validate_glossary_links()
        if errs:
            for e in errs:
                print(f"[FAIL] {e}", file=sys.stderr)
            return 1
        return 0
    p.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

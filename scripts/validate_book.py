#!/usr/bin/env python3
"""Validate LEDGER.md, bibliography sync, citations, secret safety, completeness, and URLs."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from append_ledger import load_ledger  # noqa: E402
from merge_bib import merge_bib, parse_bib_entries  # noqa: E402

STAGE_DOC_MAP = {
    "0": ["index.qmd"],
    "1": [
        "index.qmd",
        "chapters/01-foundations-physics-orbits.qmd",
        "chapters/02-origins-politics-erts.qmd",
        "chapters/03-commercialization-open-data-policy.qmd",
    ],
    "2": [
        "chapters/04-spacecraft-generation1-l1-l3.qmd",
        "chapters/05-spacecraft-generation2-l4-l6.qmd",
        "chapters/06-spacecraft-generation3-l7.qmd",
        "chapters/07-spacecraft-generation4-l8-l9.qmd",
    ],
    "3": [
        "chapters/08-sensors-rbv-mss.qmd",
        "chapters/09-sensors-tm-etm-etmplus.qmd",
        "chapters/10-sensors-oli-tirs.qmd",
    ],
    "4": [
        "chapters/11-communications-protocols-ground-stations.qmd",
        "chapters/12-operations-planning-software.qmd",
        "chapters/13-geolocation-orthorectification.qmd",
    ],
    "5": [
        "chapters/14-cloud-platforms-data-access.qmd",
        "chapters/15-algorithms-user-software.qmd",
        "chapters/16-science-domains-societal-impact.qmd",
    ],
    "6": [
        "chapters/17-global-influence-comparisons.qmd",
        "chapters/18-future-landsat10-sli.qmd",
        "chapters/19-people-organizations-chronology.qmd",
    ],
    "7": [
        "appendices/A-diy-ground-station.qmd",
        "appendices/B-orbital-catalog.qmd",
        "appendices/C-spectral-sensor-reference.qmd",
        "appendices/D-code-reproducibility.qmd",
        "appendices/E-glossary-acronyms.qmd",
    ],
    "8": [],
    "9": [
        "chapters/00a-introduction-landsat-in-context.qmd",
        "chapters/00b-current-use-cases-and-sensor-synergy.qmd",
    ],
    "10": [],
    "11": [],
    "12": [],
}

FORBIDDEN_URL_RE = re.compile(r"vertexaisearch\.cloud\.google\.com/grounding-api-redirect", re.I)
SECRET_PATTERNS = [
    re.compile(r"(A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}"),
    re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    re.compile(r"ya29\.[0-9A-Za-z_-]+"),
]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"https?://[^\s<>\"'`{}]+")
CITE_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])@([A-Za-z0-9_:\-]+)")
MD_LINK_URL_RE = re.compile(r"\]\((https?://[^)\s]+(?:\([^)]*\)[^)\s]*)*)\)")
YT_RE = re.compile(r"https://(?:www\.)?youtube\.com/watch\?v=[A-Za-z0-9_\-]+")
PLACEHOLDER_RE = re.compile(r"\b(?:TBD|TODO|FIXME)\b|<!--\s*STUB:")


def normalize_stage(raw_stage: str) -> str:
    s = raw_stage.strip().lower()
    if s == "all":
        return "all"
    if s.startswith("stage-"):
        s = s[len("stage-"):]
    if s in {"0a", "0b"}:
        return "0"
    if s in STAGE_DOC_MAP:
        return s
    raise ValueError(f"Unsupported stage {raw_stage!r}")


def docs_for_stage(stage: str) -> list[Path]:
    norm = normalize_stage(stage)
    max_s = 12 if norm == "all" else int(norm)
    seen: list[str] = []
    for s in range(0, max_s + 1):
        for p in STAGE_DOC_MAP.get(str(s), []):
            if p not in seen:
                seen.append(p)
    return [Path(p) for p in seen]


def strip_trailing_punct(url: str) -> str:
    url = url.rstrip(".,;:}")
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1]
    return url


def extract_urls(text: str) -> list[str]:
    found: set[str] = set()
    for m in MD_LINK_URL_RE.finditer(text):
        found.add(strip_trailing_punct(m.group(1)))
    for m in URL_RE.finditer(text):
        found.add(strip_trailing_punct(m.group(0)))
    return sorted(found)


_HOST_LOCKS: dict[str, threading.Lock] = {}
_HOST_LOCKS_GUARD = threading.Lock()
_HOST_LAST_CALL: dict[str, float] = {}


def _pace_host(url: str) -> None:
    host = urllib.parse.urlparse(url).netloc.lower()
    if "usgs.gov" in host:
        min_gap = 0.5
    elif any(d in host for d in ("ntrs.nasa.gov", "nasa.gov")):
        min_gap = 0.25
    else:
        return
    with _HOST_LOCKS_GUARD:
        lock = _HOST_LOCKS.setdefault(host, threading.Lock())
    with lock:
        now = time.monotonic()
        last = _HOST_LAST_CALL.get(host, 0.0)
        wait = min_gap - (now - last)
        if wait > 0:
            time.sleep(wait)
        _HOST_LAST_CALL[host] = time.monotonic()


def _load_url_cache(cache_path: Path, ttl_seconds: int = 86400) -> dict[str, dict]:
    if not cache_path.exists():
        return {}
    try:
        raw = json.loads(cache_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {}
        now = time.time()
        return {
            u: meta
            for u, meta in raw.items()
            if isinstance(meta, dict) and (now - float(meta.get("ts", 0))) < ttl_seconds
        }
    except Exception:  # noqa: BLE001
        return {}


def check_single_url(url: str) -> tuple[str, str, str]:
    """Return (url, status_level ['OK'|'WARN'|'FAIL'], message)."""
    clean_url = strip_trailing_punct(url)
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
    if "youtube.com/watch" in clean_url or "youtu.be/" in clean_url:
        oembed = (
            "https://www.youtube.com/oembed?url="
            + urllib.parse.quote(clean_url, safe="")
            + "&format=json"
        )
        req = urllib.request.Request(oembed, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                ok = resp.status == 200 and "title" in data
                return clean_url, ("OK" if ok else "FAIL"), f"oEmbed ({data.get('title', '')[:45]})"
        except Exception as exc:  # noqa: BLE001
            return clean_url, "FAIL", f"YouTube oEmbed failed: {exc}"

    # Use curl HEAD first (falling back to 1-byte GET if 405), with pacing & retries
    code_str = ""
    proc_returncode = 1
    proc_stderr = ""
    use_get = False
    for attempt in range(4):
        _pace_host(clean_url)
        cmd = [
            "curl",
            "-sSL",
            "--max-time",
            "20",
            "-A",
            headers["User-Agent"],
            "-o",
            "/dev/null",
            "-w",
            "%{http_code}",
        ]
        if use_get:
            cmd.extend(["-r", "0-0"])
        else:
            cmd.append("-I")
        cmd.append(clean_url)
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        proc_returncode = proc.returncode
        proc_stderr = proc.stderr
        code_str = proc.stdout.strip()
        if proc_returncode == 0 and code_str.isdigit():
            code = int(code_str)
            if 200 <= code < 400:
                return clean_url, "OK", f"HTTP {code}"
            if code in {403, 405} and not use_get:
                use_get = True
                continue
            if code in {429, 502, 503, 504} and attempt < 3:
                time.sleep(1.5 * (attempt + 1))
                continue
            if code in {403, 418, 429} and ("doi.org" in clean_url or "sciencedirect" in clean_url or "wiley" in clean_url or "tandfonline" in clean_url):
                return clean_url, "WARN", f"HTTP {code} (publisher bot-protection)"
            return clean_url, "FAIL", f"HTTP {code}"
        if attempt < 3:
            time.sleep(1.5 * (attempt + 1))
    return clean_url, "FAIL", f"curl exit {proc_returncode}: {proc_stderr.strip()[:80]}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Landsat reference book repository")
    parser.add_argument("--stage", default="0", help="Stage (0..12, stage-0a..stage-12, or 'all')")
    parser.add_argument("--check-urls", action="store_true", help="Verify Wikipedia, YouTube, and primary URLs")
    parser.add_argument("--refresh-urls", action="store_true", help="Ignore 24h .url_cache.json verified-OK cache")
    parser.add_argument("--min-words", type=int, default=1800, help="Min words for completed chapters")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    # 1. Validate LEDGER.md
    try:
        ledger_entries = load_ledger(Path("LEDGER.md"))
        print(f"[PASS] LEDGER.md: {len(ledger_entries)} valid JSONL records")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"LEDGER.md validation failed: {exc}")

    # 2. Check references.bib sync with bib/*.bib and load keys
    if merge_bib(Path("bib"), Path("references.bib"), check_only=True) != 0:
        errors.append("references.bib is out of sync with bib/*.bib")

    bib_path = Path("references.bib")
    bib_keys: set[str] = set()
    bib_urls: list[str] = []
    if bib_path.exists():
        bib_text = bib_path.read_text(encoding="utf-8")
        for k, _ in parse_bib_entries(bib_text, bib_path):
            bib_keys.add(k)
        bib_urls = extract_urls(bib_text)
        print(f"[PASS] references.bib: {len(bib_keys)} citation keys loaded")
    else:
        errors.append("references.bib missing")

    # 3. Scan repo files (including reviews/ and data/) for forbidden URLs & secret patterns
    scan_dirs = [Path("chapters"), Path("appendices"), Path("code"), Path("scripts"), Path("tests"), Path("reviews"), Path("data"), Path("bib")]
    text_files = [Path("index.qmd"), Path("README.md")]
    if Path("BUGS.md").exists():
        text_files.append(Path("BUGS.md"))
    for d in scan_dirs:
        if d.exists():
            text_files.extend(
                p for p in d.rglob("*")
                if p.is_file() and p.suffix in {".qmd", ".md", ".py", ".js", ".bib", ".json", ".txt"}
            )

    for tf in text_files:
        content = tf.read_text(encoding="utf-8", errors="ignore")
        if tf.name != "validate_book.py" and FORBIDDEN_URL_RE.search(content):
            errors.append(f"{tf}: contains forbidden grounding-api-redirect URL")
        for pat in SECRET_PATTERNS:
            if pat.search(content):
                errors.append(f"{tf}: matches git-secrets pattern {pat.pattern}")

    # 4. Validate active stage documents
    target_docs = docs_for_stage(args.stage)
    urls_to_check: set[str] = set(bib_urls)
    non_bib_prefixes = ("tbl-", "fig-", "sec-", "eq-", "lst-", "app-", "wrn-", "nte-", "tip-", "imp-", "cau-")

    for doc in target_docs:
        if not doc.exists():
            errors.append(f"Missing expected document: {doc}")
            continue
        txt = doc.read_text(encoding="utf-8")
        if PLACEHOLDER_RE.search(txt):
            errors.append(f"{doc}: contains TBD/TODO/STUB marker")

        words = len(re.findall(r"\b\w+\b", txt))
        if doc.parent.name == "chapters" and words < args.min_words:
            errors.append(f"{doc}: word count {words} < minimum {args.min_words}")

        # Strip fenced code, inline code, URLs, and emails before citation check
        stripped = re.sub(r"```.*?```", "", txt, flags=re.S)
        stripped = re.sub(r"`[^`\n]+`", "", stripped)
        stripped = URL_RE.sub("", stripped)
        stripped = EMAIL_RE.sub("", stripped)
        # Remove YAML header if present
        if stripped.startswith("---"):
            parts = stripped.split("---", 2)
            if len(parts) == 3:
                stripped = parts[2]

        found_cites: list[str] = []
        for m in CITE_TOKEN_RE.finditer(stripped):
            key = m.group(1)
            if key.startswith(non_bib_prefixes):
                continue
            found_cites.append(key)
            if key not in bib_keys:
                errors.append(f"{doc}: undefined BibTeX citation @{key}")

        if (doc.parent.name == "chapters" or doc.name in {"A-diy-ground-station.qmd", "B-orbital-catalog.qmd", "C-spectral-sensor-reference.qmd"}) and len(found_cites) < 3:
            errors.append(f"{doc}: only {len(found_cites)} primary citations (require >= 3)")

        # Media & Further Reading checks
        doc_urls = extract_urls(txt)
        wiki_links = [u for u in doc_urls if u.startswith("https://en.wikipedia.org/wiki/")]
        yt_links = [u for u in doc_urls if YT_RE.match(u)]
        requires_media = (
            doc.name == "index.qmd"
            or doc.parent.name == "chapters"
            or doc.name in {"A-diy-ground-station.qmd", "B-orbital-catalog.qmd", "C-spectral-sensor-reference.qmd", "D-code-reproducibility.qmd"}
        )
        if requires_media:
            if len(wiki_links) < 2:
                errors.append(f"{doc}: requires >= 2 Wikipedia links, found {len(wiki_links)}")
            if len(yt_links) < 1:
                errors.append(f"{doc}: requires >= 1 YouTube link, found {len(yt_links)}")
            if "## Further Reading, Wikipedia, and Video Resources" not in txt:
                errors.append(f"{doc}: missing '## Further Reading, Wikipedia, and Video Resources' section")
            else:
                fr_section = txt.split("## Further Reading, Wikipedia, and Video Resources", 1)[1]
                fr_cites = CITE_TOKEN_RE.findall(URL_RE.sub("", fr_section))
                fr_bib_cites = [c for c in fr_cites if not c.startswith(non_bib_prefixes)]
                if len(fr_bib_cites) < 2:
                    errors.append(f"{doc}: Further Reading section requires >= 2 scholarly citations, found {len(fr_bib_cites)}")

        for u in doc_urls:
            urls_to_check.add(u)

    if args.check_urls and urls_to_check:
        cache_path = Path(".url_cache.json")
        cache = {} if args.refresh_urls else _load_url_cache(cache_path)
        sorted_urls = sorted(strip_trailing_punct(u) for u in urls_to_check)
        # Deduplicate after stripping trailing punctuation
        sorted_urls = sorted(set(sorted_urls))
        cached_urls = [u for u in sorted_urls if u in cache]
        uncached_urls = [u for u in sorted_urls if u not in cache]
        print(
            f"Checking {len(sorted_urls)} URLs "
            f"({len(cached_urls)} cached OK within 24h, {len(uncached_urls)} live)..."
        )
        for url in cached_urls:
            print(f"  [URL OK] {url} -> cached ({cache[url].get('msg', 'OK')})")
        if uncached_urls:
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(check_single_url, uncached_urls))
            updated = False
            for url, level, msg in results:
                if level == "OK":
                    print(f"  [URL OK] {url} -> {msg}")
                    cache[url] = {"ts": time.time(), "msg": msg}
                    updated = True
                elif level == "WARN":
                    warnings.append(f"URL WARN {url}: {msg}")
                else:
                    errors.append(f"Broken URL {url}: {msg}")
            if updated:
                cache_path.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if args.stage.strip().lower() in {"all", "10", "stage-10"} and Path("data/gcmd_used_concepts.json").exists():
        from gcmd_tools import validate_repo as validate_gcmd  # noqa: E402
        errors.extend(validate_gcmd(Path("data/gcmd_used_concepts.json")))

    if args.stage.strip().lower() in {"all", "11", "stage-11"} and Path("data/glossary_links_snapshot.json").exists():
        from glossary_links import validate_glossary_links  # noqa: E402
        errors.extend(validate_glossary_links())

    for w in warnings:
        print(f"[WARN] {w}")
    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1

    print(f"[PASS] Validation succeeded for stage={args.stage} ({len(target_docs)} documents)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Chapter 14: Cloud-native Landsat Collection 2 access, STAC parsing, and URI helpers.

Offline-runnable reference module (Python standard library only; zero network
calls, zero credentials required) providing:
  (a) USGS Collection 2 Product ID parsing and deterministic mapping to official
      ``s3://usgs-landsat`` (us-west-2, requester-pays) and LandsatLook HTTPS
      Cloud-Optimized GeoTIFF (COG) URLs;
  (b) A lightweight SpatioTemporal Asset Catalog (STAC) Item JSON parser
      supporting both STAC 1.0 (``eo:bands``/``raster:bands``) and STAC 1.1
      unified ``bands`` metadata as well as ``alternate.s3.href`` links;
  (c) Official USGS Collection 2 Level-2 linear scaling and ``QA_PIXEL`` masking
      helpers matching ``code/gee/landsat_c2_composite.js``;
  (d) A quantitative HTTP byte-range vs. full-bundle transfer ratio calculator;
  (e) Safely parameterized, non-executing reference templates for ``boto3``,
      AWS CLI (``--request-payer requester`` vs. ``--no-sign-request``),
      ``pystac-client`` + ``planetary-computer`` SAS signing, and the Earth Engine
      Python API (using ``<YOUR_GCP_PROJECT>`` placeholder).

No credentials, API keys, or secret-like literals are contained in this module.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import json
import math
import re
from typing import Any


# ---------------------------------------------------------------------------
# Canonical Cloud Endpoints & Collection 2 Level-2 Constants
# ---------------------------------------------------------------------------
USGS_LANDSAT_BUCKET = "usgs-landsat"
USGS_LANDSAT_REGION = "us-west-2"
USGS_LANDSAT_S3_ROOT = f"s3://{USGS_LANDSAT_BUCKET}/"
USGS_LANDSATLOOK_HTTP_ROOT = "https://landsatlook.usgs.gov/data/"
USGS_STAC_API_URL = "https://landsatlook.usgs.gov/stac-server"

MPC_STAC_API_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
MPC_SAS_TOKEN_ENDPOINT = (
    "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"
)
ELEMENT84_STAC_API_URL = "https://earth-search.aws.element84.com/v1"

# Official USGS Collection 2 Level-2 linear scaling coefficients (LSDS-1619)
C2_SR_SCALE = 0.0000275
C2_SR_OFFSET = -0.2
C2_ST_SCALE = 0.00341802
C2_ST_OFFSET = 149.0

# Landsat Collection 2 Level-1/Level-2 product ID pattern
_C2_PRODUCT_ID_RE = re.compile(
    r"^L(?P<sensor>[COTEM])(?P<sat>\d{2})_"
    r"(?P<level>L1TP|L1GT|L1GS|L2SP|L2SR)_"
    r"(?P<path>\d{3})(?P<row>\d{3})_"
    r"(?P<acq>\d{8})_(?P<proc>\d{8})_"
    r"(?P<coll>02)_(?P<tier>T1|T2|RT)$"
)

# Sensor-family prefix used inside s3://usgs-landsat/collection02/...
_S3_SENSOR_GROUPS: dict[str, str] = {
    "C": "oli-tirs",  # Combined OLI/TIRS (Landsat 8-9)
    "O": "oli-tirs",  # OLI-only (Landsat 8-9)
    "T_L89": "oli-tirs",  # TIRS-only (Landsat 8-9)
    "T_L45": "tm",    # Thematic Mapper (Landsat 4-5)
    "E": "etm",       # ETM+ (Landsat 7)
    "M": "mss",       # MSS (Landsat 1-5)
}


# ---------------------------------------------------------------------------
# Reference Workflow Templates (Documentation Only — Not Executed Offline)
# ---------------------------------------------------------------------------
BOTO3_REQUESTER_PAYS_TEMPLATE = """\
import boto3

# Official USGS bucket is requester-pays in us-west-2 (Oregon).
# Uses standard AWS credential chain (IAM role, SSO, or env); never hardcode keys.
s3 = boto3.client("s3", region_name="us-west-2")
response = s3.list_objects_v2(
    Bucket="usgs-landsat",
    Prefix="collection02/level-2/standard/oli-tirs/2021/044/034/"
           "LC08_L2SP_044034_20210815_20210824_02_T1/",
    RequestPayer="requester",
)
for obj in response.get("Contents", []):
    print(obj["Key"], obj["Size"])
"""

AWS_CLI_REQUESTER_PAYS_TEMPLATE = """\
# Requester-pays read from official USGS Collection 2 bucket (us-west-2):
aws s3 ls \\
  s3://usgs-landsat/collection02/level-2/standard/oli-tirs/2021/044/034/ \\
  --region us-west-2 \\
  --request-payer requester

# Anonymous public read pattern (ONLY for non-requester-pays open buckets,
# e.g., Sentinel-2 COGs on s3://sentinel-cogs — fails on s3://usgs-landsat!):
aws s3 ls s3://sentinel-cogs/sentinel-s2-l2a-cogs/ --no-sign-request
"""

MPC_PYSTAC_TEMPLATE = """\
import planetary_computer
import pystac_client

# STAC discovery is free and anonymous; asset downloads require a short-lived
# Azure Blob Shared Access Signature (SAS) token appended by sign_inplace.
catalog = pystac_client.Client.open(
    "https://planetarycomputer.microsoft.com/api/stac/v1",
    modifier=planetary_computer.sign_inplace,
)
search = catalog.search(
    collections=["landsat-c2-l2"],
    bbox=[-122.6, 37.3, -121.6, 38.1],
    datetime="2025-06-01/2025-09-30",
    query={"eo:cloud_cover": {"lt": 20}},
)
items = search.item_collection()
# Signed HTTPS COG href is valid temporarily (~24 h for anonymous tokens):
signed_red_href = items[0].assets["red"].href
"""

GEE_PYTHON_TEMPLATE = """\
import ee

# Replace <YOUR_GCP_PROJECT> with a registered Earth Engine Cloud project ID.
ee.Authenticate()
ee.Initialize(project="<YOUR_GCP_PROJECT>")

l8 = (
    ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
    .filterBounds(ee.Geometry.Point([-122.42, 37.77]))
    .filterDate("2025-06-01", "2025-09-30")
    .filter(ee.Filter.lt("CLOUD_COVER", 20))
)
print("Matched scenes:", l8.size().getInfo())
"""


# ---------------------------------------------------------------------------
# Collection 2 Product ID Parsing & S3 / HTTPS URL Resolution
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ParsedC2Product:
    """Structured metadata extracted from a Landsat Collection 2 Product ID."""

    product_id: str
    sensor_code: str
    satellite: int
    processing_level: str
    level_folder: str
    sensor_group: str
    wrs_path: int
    wrs_row: int
    acquisition_date: date
    processing_date: date
    collection: str
    tier: str
    processing_category: str = "standard"


def parse_c2_product_id(product_id: str) -> ParsedC2Product:
    """Parse a Landsat Collection 2 scene-based Product ID.

    Supports L1TP/L1GT/L1GS (``level-1``) and L2SP/L2SR (``level-2``) IDs.
    """
    clean = product_id.strip()
    m = _C2_PRODUCT_ID_RE.match(clean)
    if not m:
        raise ValueError(f"Not a valid Landsat Collection 2 Product ID: {product_id!r}")

    g = m.groupdict()
    sensor = g["sensor"]
    sat = int(g["sat"])
    level = g["level"]

    if sensor == "T":
        sensor_group = _S3_SENSOR_GROUPS["T_L89"] if sat >= 8 else _S3_SENSOR_GROUPS["T_L45"]
    else:
        sensor_group = _S3_SENSOR_GROUPS[sensor]

    level_folder = "level-2" if level.startswith("L2") else "level-1"
    acq = date(int(g["acq"][0:4]), int(g["acq"][4:6]), int(g["acq"][6:8]))
    proc = date(int(g["proc"][0:4]), int(g["proc"][4:6]), int(g["proc"][6:8]))

    return ParsedC2Product(
        product_id=clean,
        sensor_code=sensor,
        satellite=sat,
        processing_level=level,
        level_folder=level_folder,
        sensor_group=sensor_group,
        wrs_path=int(g["path"]),
        wrs_row=int(g["row"]),
        acquisition_date=acq,
        processing_date=proc,
        collection=g["coll"],
        tier=g["tier"],
    )


def resolve_usgs_s3_prefix(product_id: str) -> str:
    """Return the canonical ``s3://usgs-landsat/collection02/.../`` directory URI."""
    p = parse_c2_product_id(product_id)
    return (
        f"{USGS_LANDSAT_S3_ROOT}collection{p.collection}/"
        f"{p.level_folder}/{p.processing_category}/{p.sensor_group}/"
        f"{p.acquisition_date.year:04d}/{p.wrs_path:03d}/{p.wrs_row:03d}/"
        f"{p.product_id}/"
    )


def resolve_cog_urls(product_id: str, band_suffix: str) -> dict[str, str]:
    """Build S3 and LandsatLook HTTPS COG URLs for a given band or QA asset suffix.

    Example suffixes: ``"SR_B4.TIF"``, ``"ST_B10.TIF"``, ``"QA_PIXEL.TIF"``,
    ``"MTL.json"``.
    """
    clean_suffix = band_suffix.lstrip("_").strip()
    if not clean_suffix:
        raise ValueError("band_suffix must be non-empty.")
    s3_prefix = resolve_usgs_s3_prefix(product_id)
    filename = f"{product_id.strip()}_{clean_suffix}"
    s3_uri = f"{s3_prefix}{filename}"
    return {
        "filename": filename,
        "s3_uri": s3_uri,
        "https_landsatlook_url": s3_to_landsatlook_http(s3_uri),
        "region": USGS_LANDSAT_REGION,
        "requester_pays": "true",
    }


def landsatlook_http_to_s3(https_url: str) -> str:
    """Convert a LandsatLook HTTPS asset URL to its ``s3://usgs-landsat/`` URI."""
    if not https_url.startswith(USGS_LANDSATLOOK_HTTP_ROOT):
        raise ValueError(
            f"URL must start with {USGS_LANDSATLOOK_HTTP_ROOT!r}, got {https_url!r}"
        )
    key = https_url[len(USGS_LANDSATLOOK_HTTP_ROOT):]
    return f"{USGS_LANDSAT_S3_ROOT}{key}"


def s3_to_landsatlook_http(s3_uri: str) -> str:
    """Convert an ``s3://usgs-landsat/`` URI to its LandsatLook HTTPS mirror URL."""
    if not s3_uri.startswith(USGS_LANDSAT_S3_ROOT):
        raise ValueError(
            f"URI must start with {USGS_LANDSAT_S3_ROOT!r}, got {s3_uri!r}"
        )
    key = s3_uri[len(USGS_LANDSAT_S3_ROOT):]
    return f"{USGS_LANDSATLOOK_HTTP_ROOT}{key}"


# ---------------------------------------------------------------------------
# STAC Item JSON Parser (STAC v1.0 and v1.1 Compatible)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class StacAsset:
    """Parsed subset of a STAC Asset entry."""

    key: str
    href: str
    media_type: str | None
    title: str | None
    roles: tuple[str, ...]
    alternate_s3_href: str | None
    band_names: tuple[str, ...]


@dataclass(frozen=True)
class StacItemSummary:
    """Structured summary parsed from a STAC Item GeoJSON Feature."""

    item_id: str
    stac_version: str
    collection: str | None
    acquisition_datetime: str | None
    bbox: tuple[float, ...]
    cloud_cover_pct: float | None
    wrs_path: int | None
    wrs_row: int | None
    tier: str | None
    assets: dict[str, StacAsset]


def _extract_band_names(asset_dict: dict[str, Any]) -> tuple[str, ...]:
    """Read band names from STAC 1.1 ``bands`` or legacy STAC 1.0 ``eo:bands``."""
    names: list[str] = []
    if isinstance(asset_dict.get("bands"), list):
        for b in asset_dict["bands"]:
            if isinstance(b, dict) and b.get("name"):
                names.append(str(b["name"]))
    elif isinstance(asset_dict.get("eo:bands"), list):
        for b in asset_dict["eo:bands"]:
            if isinstance(b, dict) and b.get("name"):
                names.append(str(b["name"]))
    return tuple(names)


def parse_stac_item(item_input: dict[str, Any] | str) -> StacItemSummary:
    """Parse a STAC Item (dict or JSON string) into a typed ``StacItemSummary``."""
    data = json.loads(item_input) if isinstance(item_input, str) else item_input
    if not isinstance(data, dict) or data.get("type") != "Feature":
        raise ValueError("STAC Item must be a GeoJSON Feature object.")
    if "id" not in data or "assets" not in data:
        raise ValueError("STAC Item missing required 'id' or 'assets' field.")

    props = data.get("properties") or {}
    raw_assets = data.get("assets") or {}
    parsed_assets: dict[str, StacAsset] = {}
    for key, asset in raw_assets.items():
        if not isinstance(asset, dict) or "href" not in asset:
            continue
        alt = asset.get("alternate") or {}
        alt_s3 = None
        if isinstance(alt, dict) and isinstance(alt.get("s3"), dict):
            alt_s3 = alt["s3"].get("href")
        roles_raw = asset.get("roles") or []
        parsed_assets[key] = StacAsset(
            key=key,
            href=str(asset["href"]),
            media_type=asset.get("type"),
            title=asset.get("title"),
            roles=tuple(str(r) for r in roles_raw),
            alternate_s3_href=str(alt_s3) if alt_s3 else None,
            band_names=_extract_band_names(asset),
        )

    wrs_path = props.get("landsat:wrs_path")
    wrs_row = props.get("landsat:wrs_row")
    cloud = props.get("eo:cloud_cover")
    bbox_raw = data.get("bbox") or ()

    return StacItemSummary(
        item_id=str(data["id"]),
        stac_version=str(data.get("stac_version", "unknown")),
        collection=str(data["collection"]) if data.get("collection") else None,
        acquisition_datetime=str(props["datetime"]) if props.get("datetime") else None,
        bbox=tuple(float(x) for x in bbox_raw),
        cloud_cover_pct=float(cloud) if cloud is not None else None,
        wrs_path=int(wrs_path) if wrs_path is not None else None,
        wrs_row=int(wrs_row) if wrs_row is not None else None,
        tier=str(props["landsat:collection_category"])
        if props.get("landsat:collection_category")
        else None,
        assets=parsed_assets,
    )


# ---------------------------------------------------------------------------
# Collection 2 Level-2 Scaling & QA_PIXEL Masking Helpers
# ---------------------------------------------------------------------------
def scale_surface_reflectance(dn: float) -> float:
    """Convert Collection 2 Level-2 reflectance DN to unitless surface reflectance."""
    return dn * C2_SR_SCALE + C2_SR_OFFSET


def scale_surface_temperature_k(dn: float) -> float:
    """Convert Collection 2 Level-2 thermal DN (ST_B10/ST_B6) to Kelvin."""
    return dn * C2_ST_SCALE + C2_ST_OFFSET


def scale_surface_temperature_c(dn: float) -> float:
    """Convert Collection 2 Level-2 thermal DN to degrees Celsius."""
    return scale_surface_temperature_k(dn) - 273.15


def qa_pixel_is_clear_l89(qa_value: int, *, mask_snow: bool = False) -> bool:
    """Return True if a Landsat 8/9 ``QA_PIXEL`` value passes the Chapter 14 mask.

    Matches ``maskAndScaleLandsatC2L2`` in ``code/gee/landsat_c2_composite.js``:
    masks Fill (bit 0), Dilated Cloud (bit 1), Cirrus (bit 2), Cloud (bit 3),
    Cloud Shadow (bit 4), and optionally Snow (bit 5).
    """
    if not isinstance(qa_value, int) or isinstance(qa_value, bool):
        raise TypeError("qa_value must be an int.")
    if not (0 <= qa_value <= 0xFFFF):
        raise ValueError(f"qa_value must be uint16 (0..65535), got {qa_value}.")
    mask_bits = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4)
    if mask_snow:
        mask_bits |= 1 << 5
    return (qa_value & mask_bits) == 0


# ---------------------------------------------------------------------------
# COG HTTP Byte-Range Transfer Model
# ---------------------------------------------------------------------------
def estimate_cog_transfer_ratio(
    scene_width_px: int = 7600,
    scene_height_px: int = 7800,
    total_bands_in_bundle: int = 10,
    requested_bands: int = 3,
    window_px: int = 512,
    tile_px: int = 512,
    bytes_per_px: int = 2,
    ifd_overhead_bytes: int = 16384,
) -> dict[str, float]:
    """Compare ideal uncompressed bytes read via COG tiles vs. full scene bundle.

    Assumes an aligned square window spanning ``ceil(window_px / tile_px)^2``
    internal COG tiles per requested band, plus one header/IFD range request.
    """
    if min(scene_width_px, scene_height_px, total_bands_in_bundle, requested_bands, window_px, tile_px, bytes_per_px) <= 0:
        raise ValueError("All geometric and byte parameters must be positive.")
    tiles_per_side = math.ceil(window_px / tile_px)
    tiles_per_band = tiles_per_side * tiles_per_side
    cog_bytes = requested_bands * (ifd_overhead_bytes + tiles_per_band * tile_px * tile_px * bytes_per_px)
    bundle_bytes = total_bands_in_bundle * scene_width_px * scene_height_px * bytes_per_px
    return {
        "tiles_per_band": float(tiles_per_band),
        "cog_bytes": float(cog_bytes),
        "bundle_bytes": float(bundle_bytes),
        "fraction_of_bundle": cog_bytes / bundle_bytes,
        "reduction_factor": bundle_bytes / cog_bytes,
    }


# ---------------------------------------------------------------------------
# Offline Demonstration
# ---------------------------------------------------------------------------
_SAMPLE_STAC_ITEM: dict[str, Any] = {
    "type": "Feature",
    "stac_version": "1.1.0",
    "id": "LC08_L2SP_044034_20210815_20210824_02_T1",
    "collection": "landsat-c2-l2",
    "bbox": [-123.02, 36.39, -120.75, 38.55],
    "geometry": {"type": "Polygon", "coordinates": []},
    "properties": {
        "datetime": "2021-08-15T18:45:40.123456Z",
        "eo:cloud_cover": 2.41,
        "landsat:wrs_path": "044",
        "landsat:wrs_row": "034",
        "landsat:collection_category": "T1",
    },
    "assets": {
        "red": {
            "href": (
                "https://landsatlook.usgs.gov/data/collection02/level-2/standard/"
                "oli-tirs/2021/044/034/LC08_L2SP_044034_20210815_20210824_02_T1/"
                "LC08_L2SP_044034_20210815_20210824_02_T1_SR_B4.TIF"
            ),
            "type": "image/tiff; application=geotiff; profile=cloud-optimized",
            "title": "Red Band (B4)",
            "roles": ["data", "reflectance"],
            "bands": [{"name": "B4", "common_name": "red"}],
            "alternate": {
                "s3": {
                    "href": (
                        "s3://usgs-landsat/collection02/level-2/standard/oli-tirs/"
                        "2021/044/034/LC08_L2SP_044034_20210815_20210824_02_T1/"
                        "LC08_L2SP_044034_20210815_20210824_02_T1_SR_B4.TIF"
                    )
                }
            },
        },
        "qa_pixel": {
            "href": (
                "https://landsatlook.usgs.gov/data/collection02/level-2/standard/"
                "oli-tirs/2021/044/034/LC08_L2SP_044034_20210815_20210824_02_T1/"
                "LC08_L2SP_044034_20210815_20210824_02_T1_QA_PIXEL.TIF"
            ),
            "type": "image/tiff; application=geotiff; profile=cloud-optimized",
            "title": "Pixel Quality Assessment Band",
            "roles": ["metadata", "cloud"],
        },
    },
}


def main() -> None:
    """Run an offline demonstration of STAC parsing, URI mapping, and COG sizing."""
    sample_id = "LC08_L2SP_044034_20210815_20210824_02_T1"
    print("=== USGS Collection 2 S3 / HTTPS COG URL Resolution ===")
    resolved = resolve_cog_urls(sample_id, "SR_B4.TIF")
    print(f"  Product ID : {sample_id}")
    print(f"  S3 URI     : {resolved['s3_uri']}")
    print(f"  HTTPS URL  : {resolved['https_landsatlook_url']}")
    roundtrip = landsatlook_http_to_s3(resolved["https_landsatlook_url"])
    assert roundtrip == resolved["s3_uri"], "Round-trip URI conversion mismatch!"

    print("\n=== STAC Item JSON Parsing (Offline Snapshot) ===")
    summary = parse_stac_item(_SAMPLE_STAC_ITEM)
    print(
        f"  Item {summary.item_id} (STAC {summary.stac_version}) | "
        f"P{summary.wrs_path:03d}/R{summary.wrs_row:03d} | "
        f"Cloud={summary.cloud_cover_pct:.2f}% | Tier={summary.tier}"
    )
    red = summary.assets["red"]
    print(f"  Asset 'red' bands={red.band_names}, alternate_s3={red.alternate_s3_href}")

    print("\n=== Collection 2 Scaling & QA_PIXEL Masking ===")
    print(f"  SR(DN=14545)  = {scale_surface_reflectance(14545):.4f}")
    print(f"  ST(DN=44180)  = {scale_surface_temperature_k(44180):.2f} K "
          f"({scale_surface_temperature_c(44180):.2f} C)")
    print(f"  QA_PIXEL 21824 (clear land) -> clear={qa_pixel_is_clear_l89(21824)}")
    print(f"  QA_PIXEL 22280 (cloud)      -> clear={qa_pixel_is_clear_l89(22280)}")

    print("\n=== COG Byte-Range Streaming vs. Full Bundle (Ideal Uncompressed) ===")
    ratio = estimate_cog_transfer_ratio()
    print(
        f"  3-band 512x512 read: {ratio['cog_bytes'] / 1e6:.2f} MB vs. "
        f"10-band bundle: {ratio['bundle_bytes'] / 1e6:.1f} MB "
        f"({ratio['reduction_factor']:.1f}x reduction, "
        f"{ratio['fraction_of_bundle'] * 100:.2f}% transferred)"
    )


if __name__ == "__main__":
    main()

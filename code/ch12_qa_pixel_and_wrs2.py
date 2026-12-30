#!/usr/bin/env python3
"""Chapter 12: Collection 2 QA_PIXEL / QA_RADSAT decoding, WRS-2 phase, and scene ID parsing.

Offline-runnable reference module providing:
  (a) Bitmask decoding for Landsat Collection 2 ``QA_PIXEL`` (16-bit unsigned)
      and ``QA_RADSAT`` (16-bit unsigned) per official USGS LSDS-1618 / LSDS-1619
      specifications, with explicit handling of Landsat 8-9 vs. Landsat 4-7 flags;
  (b) Nominal spherical-Earth Worldwide Reference System-2 (WRS-2) ground-track
      phase calculations (233 paths, 16-day repeat cycle, Path 1 descending node
      at 64.60 deg W, 248 rows with Row 60 at the descending equator);
  (c) Scene identifier parsing for both Collection 1/2 Product IDs
      (e.g. ``LC08_L2SP_044034_20210815_20210824_02_T1``) and legacy Entity IDs
      (e.g. ``LC80440342021227LGN00``).

Requires only the Python standard library; no network access or credentials needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import math
import re


# ---------------------------------------------------------------------------
# Official USGS Collection 2 QA_PIXEL Bit Index (LSDS-1618 / LSDS-1619)
# ---------------------------------------------------------------------------
QA_PIXEL_SINGLE_BITS: dict[str, int] = {
    "fill": 0,
    "dilated_cloud": 1,
    "cirrus": 2,         # High-confidence cirrus (Landsat 8-9 only; reserved on L4-7)
    "cloud": 3,
    "cloud_shadow": 4,
    "snow": 5,
    "clear": 6,          # 1 when cloud and dilated cloud bits are NOT set
    "water": 7,
}

# 2-bit confidence field LSB positions and code labels
QA_PIXEL_CONFIDENCE_FIELDS: dict[str, tuple[int, dict[int, str]]] = {
    "cloud_confidence": (8, {0: "None", 1: "Low", 2: "Medium", 3: "High"}),
    "cloud_shadow_confidence": (10, {0: "None", 1: "Low", 2: "Reserved", 3: "High"}),
    "snow_ice_confidence": (12, {0: "None", 1: "Low", 2: "Reserved", 3: "High"}),
    "cirrus_confidence": (14, {0: "None", 1: "Low", 2: "Reserved", 3: "High"}),
}

# ---------------------------------------------------------------------------
# Official USGS Collection 2 QA_RADSAT Bit Index (LSDS-1618 / LSDS-1619)
# ---------------------------------------------------------------------------
QA_RADSAT_BITS_L89: dict[int, str] = {
    0: "band_1_saturated",
    1: "band_2_saturated",
    2: "band_3_saturated",
    3: "band_4_saturated",
    4: "band_5_saturated",
    5: "band_6_saturated",
    6: "band_7_saturated",
    8: "band_9_saturated",
    11: "terrain_occlusion",  # Landsat 8-9 only
}

QA_RADSAT_BITS_L47: dict[int, str] = {
    0: "band_1_saturated",
    1: "band_2_saturated",
    2: "band_3_saturated",
    3: "band_4_saturated",
    4: "band_5_saturated",
    5: "band_6L_saturated",   # Thermal low gain
    6: "band_7_saturated",
    8: "band_6H_saturated",   # Thermal high gain (L7 ETM+; unused on L4-5 TM)
    9: "dropped_pixel",       # Landsat 1-7 only
}


def _validate_uint16(value: int, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} must be an int, got {type(value).__name__}.")
    if not (0 <= value <= 0xFFFF):
        raise ValueError(f"{name} must be in [0, 65535], got {value}.")
    return value


def decode_qa_pixel(value: int, sensor: str = "L8-9") -> dict[str, object]:
    """Decode a 16-bit Landsat Collection 2 ``QA_PIXEL`` value into named flags.

    Parameters
    ----------
    value:
        Unsigned 16-bit integer pixel value (0..65535).
    sensor:
        Either ``"L8-9"`` (default) or ``"L4-7"``. On ``"L4-7"``, cirrus flags
        are flagged as ``None`` (not populated by TM/ETM+).
    """
    qa = _validate_uint16(value, "QA_PIXEL")
    if sensor not in ("L8-9", "L4-7"):
        raise ValueError(f"Unsupported sensor '{sensor}'; expected 'L8-9' or 'L4-7'.")

    result: dict[str, object] = {"raw": qa, "binary": f"{qa:016b}", "sensor": sensor}

    for name, bit in QA_PIXEL_SINGLE_BITS.items():
        flag = bool((qa >> bit) & 1)
        if name == "cirrus" and sensor == "L4-7":
            result[name] = None
        else:
            result[name] = flag

    for name, (shift, labels) in QA_PIXEL_CONFIDENCE_FIELDS.items():
        code = (qa >> shift) & 0b11
        if name == "cirrus_confidence" and sensor == "L4-7":
            result[name] = None
            result[f"{name}_label"] = "Not Applicable (L4-7)"
        else:
            result[name] = code
            result[f"{name}_label"] = labels[code]

    return result


def is_clear_pixel(
    value: int,
    *,
    max_cloud_conf: int = 1,
    allow_cirrus: bool = False,
    allow_water: bool = True,
    allow_snow: bool = True,
    sensor: str = "L8-9",
) -> bool:
    """Return True if a ``QA_PIXEL`` value passes configurable clear-sky screening."""
    decoded = decode_qa_pixel(value, sensor=sensor)
    if not decoded["clear"]:
        return False
    if decoded["fill"] or decoded["dilated_cloud"] or decoded["cloud"] or decoded["cloud_shadow"]:
        return False
    if int(decoded["cloud_confidence"]) > max_cloud_conf:  # type: ignore[arg-type]
        return False
    if not allow_cirrus and sensor == "L8-9" and decoded["cirrus"]:
        return False
    if not allow_water and decoded["water"]:
        return False
    if not allow_snow and decoded["snow"]:
        return False
    return True


def encode_qa_pixel(
    *,
    fill: bool = False,
    dilated_cloud: bool = False,
    cirrus: bool = False,
    cloud: bool = False,
    cloud_shadow: bool = False,
    snow: bool = False,
    clear: bool = False,
    water: bool = False,
    cloud_conf: int = 0,
    shadow_conf: int = 0,
    snow_conf: int = 0,
    cirrus_conf: int = 0,
) -> int:
    """Construct a 16-bit Collection 2 ``QA_PIXEL`` integer from individual flags."""
    for label, level in (
        ("cloud_conf", cloud_conf),
        ("shadow_conf", shadow_conf),
        ("snow_conf", snow_conf),
        ("cirrus_conf", cirrus_conf),
    ):
        if not (0 <= level <= 3):
            raise ValueError(f"{label} must be in [0, 3], got {level}.")

    qa = 0
    flags = {
        0: fill,
        1: dilated_cloud,
        2: cirrus,
        3: cloud,
        4: cloud_shadow,
        5: snow,
        6: clear,
        7: water,
    }
    for bit, active in flags.items():
        if active:
            qa |= 1 << bit

    qa |= (cloud_conf & 0b11) << 8
    qa |= (shadow_conf & 0b11) << 10
    qa |= (snow_conf & 0b11) << 12
    qa |= (cirrus_conf & 0b11) << 14
    return qa


def decode_qa_radsat(value: int, sensor: str = "L8-9") -> dict[str, object]:
    """Decode a 16-bit Landsat Collection 2 ``QA_RADSAT`` value.

    A value of ``0`` indicates no band saturation (and no terrain occlusion on
    Landsat 8-9, or no dropped pixel on Landsat 4-7).
    """
    qa = _validate_uint16(value, "QA_RADSAT")
    if sensor == "L8-9":
        bit_map = QA_RADSAT_BITS_L89
    elif sensor == "L4-7":
        bit_map = QA_RADSAT_BITS_L47
    else:
        raise ValueError(f"Unsupported sensor '{sensor}'; expected 'L8-9' or 'L4-7'.")

    flags = {name: bool((qa >> bit) & 1) for bit, name in bit_map.items()}
    active = [name for name, is_set in flags.items() if is_set]
    return {
        "raw": qa,
        "binary": f"{qa:016b}",
        "sensor": sensor,
        "any_flag_set": qa != 0,
        "active_flags": active,
        "flags": flags,
    }


SR_QA_AEROSOL_LEVELS: dict[int, str] = {
    0: "Climatology",
    1: "Low",
    2: "Medium",
    3: "High",
}


def decode_sr_qa_aerosol(value: int) -> dict[str, object]:
    """Decode an 8-bit Collection 2 ``SR_QA_AEROSOL`` pixel (LSDS-2082 Table 6-4)."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"SR_QA_AEROSOL must be an int, got {type(value).__name__}.")
    if not (0 <= value <= 0xFF):
        raise ValueError(f"SR_QA_AEROSOL must be in [0, 255], got {value}.")
    level_code = (value >> 6) & 0b11
    return {
        "raw": value,
        "binary": f"{value:08b}",
        "fill": bool((value >> 0) & 1),
        "valid_aerosol_retrieval": bool((value >> 1) & 1),
        "water": bool((value >> 2) & 1),
        "interpolated_aerosol": bool((value >> 5) & 1),
        "aerosol_level": level_code,
        "aerosol_level_label": SR_QA_AEROSOL_LEVELS[level_code],
    }


# ---------------------------------------------------------------------------
# WRS-2 Ground-Track Phase & Nominal Timing Helpers (Landsat 4-9)
# ---------------------------------------------------------------------------
WRS2_NUM_PATHS = 233
WRS2_REPEAT_DAYS = 16
WRS2_NUM_ROWS = 248
WRS2_EQUATOR_DESC_ROW = 60
WRS2_EQUATOR_ASC_ROW = 184
WRS2_PATH1_DESC_LON_DEG = -64.60     # 64.60 deg W descending equatorial crossing
WRS2_INCLINATION_DEG = 98.22         # Nominal sun-synchronous inclination
WRS2_ORBIT_PERIOD_MIN = (WRS2_REPEAT_DAYS * 1440.0) / WRS2_NUM_PATHS  # ~98.884 min
WRS2_PATH_SPACING_DEG = 360.0 / WRS2_NUM_PATHS  # ~1.545064 deg westward per path


def _wrap_lon_180(lon_deg: float) -> float:
    return ((lon_deg + 180.0) % 360.0) - 180.0


def wrs2_path_for_orbit(orbit_index: int) -> int:
    """Return the WRS-2 path (1..233) for 0-based orbit index starting at Path 1.

    Each successive orbit shifts the descending node 16 paths westward:
    ``P_{k} = ((k * 16) mod 233) + 1``.
    """
    if not isinstance(orbit_index, int) or isinstance(orbit_index, bool):
        raise TypeError("orbit_index must be an int.")
    return ((orbit_index * WRS2_REPEAT_DAYS) % WRS2_NUM_PATHS) + 1


def wrs2_orbit_in_cycle(path: int) -> int:
    """Return the 0-based orbit number (0..232) within the 16-day cycle for ``path``.

    Solves ``(k * 16) mod 233 == path - 1``. Because ``gcd(16, 233) == 1``,
    the multiplicative inverse exists and is unique: ``16^-1 mod 233 == 102``
    (check: ``16 * 102 = 1632 = 7 * 233 + 1``).
    """
    if not (1 <= path <= WRS2_NUM_PATHS):
        raise ValueError(f"WRS-2 path must be in [1, {WRS2_NUM_PATHS}], got {path}.")
    inv_16 = pow(WRS2_REPEAT_DAYS, -1, WRS2_NUM_PATHS)
    return ((path - 1) * inv_16) % WRS2_NUM_PATHS


def wrs2_elapsed_time_from_path1(path: int) -> timedelta:
    """Return nominal elapsed time from Path 1 descending node to ``path``."""
    k = wrs2_orbit_in_cycle(path)
    minutes = k * WRS2_ORBIT_PERIOD_MIN
    return timedelta(minutes=minutes)


def wrs2_days_between_paths(from_path: int, to_path: int) -> float:
    """Return nominal days (0 <= d < 16) from ``from_path`` to ``to_path`` overpass."""
    k_from = wrs2_orbit_in_cycle(from_path)
    k_to = wrs2_orbit_in_cycle(to_path)
    delta_orbits = (k_to - k_from) % WRS2_NUM_PATHS
    return (delta_orbits * WRS2_ORBIT_PERIOD_MIN) / 1440.0


def wrs2_descending_node_lon(path: int) -> float:
    """Return nominal descending-node equatorial crossing longitude (deg E, [-180, 180))."""
    if not (1 <= path <= WRS2_NUM_PATHS):
        raise ValueError(f"WRS-2 path must be in [1, {WRS2_NUM_PATHS}], got {path}.")
    return _wrap_lon_180(WRS2_PATH1_DESC_LON_DEG - (path - 1) * WRS2_PATH_SPACING_DEG)


def wrs2_ascending_node_lon(path: int) -> float:
    """Return nominal ascending-node longitude (deg E) half an orbit after descending node.

    In half an orbit, the Earth rotates westward by half the per-orbit shift
    (8 paths = 12.36 deg), placing the ascending node 180 - 12.36 = 167.64 deg
    east (equivalently 192.36 deg west) of the descending crossing.
    """
    desc_lon = wrs2_descending_node_lon(path)
    half_orbit_earth_rot_deg = 0.5 * WRS2_REPEAT_DAYS * WRS2_PATH_SPACING_DEG
    return _wrap_lon_180(desc_lon - 180.0 - half_orbit_earth_rot_deg)


def wrs2_pass_direction(row: int) -> str:
    """Classify a WRS-2 row (1..248) as descending (daytime) or ascending (nighttime)."""
    if not (1 <= row <= WRS2_NUM_ROWS):
        raise ValueError(f"WRS-2 row must be in [1, {WRS2_NUM_ROWS}], got {row}.")
    if 1 <= row <= 122:
        return "descending"
    if 123 <= row <= 248:
        return "ascending"
    return "unknown"


def wrs2_row_center_lat_approx(row: int, inclination_deg: float = WRS2_INCLINATION_DEG) -> float:
    """Approximate geocentric nadir latitude (deg N) of a WRS-2 row center.

    Uses a spherical-Earth circular orbit anchored at Row 60 = descending equator
    (0 deg) and Row 184 = ascending equator (0 deg) with 248 uniformly spaced rows.
    """
    if not (1 <= row <= WRS2_NUM_ROWS):
        raise ValueError(f"WRS-2 row must be in [1, {WRS2_NUM_ROWS}], got {row}.")
    u_desc_rad = math.radians((row - WRS2_EQUATOR_DESC_ROW) * (360.0 / WRS2_NUM_ROWS))
    sin_lat = -math.sin(math.radians(inclination_deg)) * math.sin(u_desc_rad)
    sin_lat = max(-1.0, min(1.0, sin_lat))
    lat = math.degrees(math.asin(sin_lat))
    return 0.0 if abs(lat) < 1e-12 else lat


# ---------------------------------------------------------------------------
# Landsat Product ID (Collection 1/2) & Legacy Entity ID Parser
# ---------------------------------------------------------------------------
SENSOR_CODES: dict[str, str] = {
    "C": "OLI/TIRS (combined)",
    "O": "OLI-only",
    "T": "TIRS-only (L8-9) or TM (L4-5)",
    "E": "ETM+",
    "M": "MSS",
}

PROCESSING_LEVEL_DESCRIPTIONS: dict[str, str] = {
    "L1TP": "Level-1 Precision and Terrain Corrected",
    "L1GT": "Level-1 Systematic Terrain Corrected",
    "L1GS": "Level-1 Systematic Corrected",
    "L2SP": "Level-2 Science Product (Surface Reflectance + Surface Temperature)",
    "L2SR": "Level-2 Surface Reflectance Only",
}

COLLECTION_TIER_DESCRIPTIONS: dict[str, str] = {
    "T1": "Tier 1 (RMSE <= 12 m; time-series analysis ready)",
    "T2": "Tier 2 (did not meet Tier 1 geometric/radiometric criteria)",
    "RT": "Real-Time (predicted ephemeris; pending reprocessing to T1/T2)",
}

_PRODUCT_ID_RE = re.compile(
    r"^L(?P<sensor>[COTEM])(?P<satellite>\d{2})_"
    r"(?P<level>L1TP|L1GT|L1GS|L2SP|L2SR)_"
    r"(?P<path>\d{3})(?P<row>\d{3})_"
    r"(?P<acq_date>\d{8})_"
    r"(?P<proc_date>\d{8})_"
    r"(?P<collection>\d{2})_"
    r"(?P<tier>T1|T2|RT)$"
)

_ENTITY_ID_RE = re.compile(
    r"^L(?P<sensor>[COTEM])(?P<satellite>[1-9])"
    r"(?P<path>\d{3})(?P<row>\d{3})"
    r"(?P<year>\d{4})(?P<doy>\d{3})"
    r"(?P<gsi>[A-Z0-9]{3})(?P<version>\d{2})$"
)


@dataclass(frozen=True)
class ParsedLandsatId:
    """Structured representation of a Landsat Product ID or legacy Entity ID."""

    raw_id: str
    format_type: str              # "product_id" or "entity_id"
    sensor_code: str
    sensor_name: str
    satellite: int
    wrs_path: int
    wrs_row: int
    acquisition_date: date
    processing_level: str | None = None
    processing_date: date | None = None
    collection_number: str | None = None
    tier: str | None = None
    ground_station_id: str | None = None
    archive_version: str | None = None


def _resolve_sensor_name(sensor_code: str, satellite: int) -> str:
    if sensor_code == "T":
        return "TIRS-only" if satellite >= 8 else "TM"
    return SENSOR_CODES[sensor_code]


def parse_landsat_id(identifier: str) -> ParsedLandsatId:
    """Parse a Landsat Collection 1/2 Product ID or legacy Entity ID string."""
    clean = identifier.strip()

    match_prod = _PRODUCT_ID_RE.match(clean)
    if match_prod:
        g = match_prod.groupdict()
        sat = int(g["satellite"])
        acq = date(int(g["acq_date"][0:4]), int(g["acq_date"][4:6]), int(g["acq_date"][6:8]))
        proc = date(int(g["proc_date"][0:4]), int(g["proc_date"][4:6]), int(g["proc_date"][6:8]))
        return ParsedLandsatId(
            raw_id=clean,
            format_type="product_id",
            sensor_code=g["sensor"],
            sensor_name=_resolve_sensor_name(g["sensor"], sat),
            satellite=sat,
            wrs_path=int(g["path"]),
            wrs_row=int(g["row"]),
            acquisition_date=acq,
            processing_level=g["level"],
            processing_date=proc,
            collection_number=g["collection"],
            tier=g["tier"],
        )

    match_ent = _ENTITY_ID_RE.match(clean)
    if match_ent:
        g = match_ent.groupdict()
        sat = int(g["satellite"])
        year = int(g["year"])
        doy = int(g["doy"])
        max_doy = 366 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 365
        if not (1 <= doy <= max_doy):
            raise ValueError(f"Day of year {doy} is out of range for year {year}.")
        acq = date(year, 1, 1) + timedelta(days=doy - 1)
        return ParsedLandsatId(
            raw_id=clean,
            format_type="entity_id",
            sensor_code=g["sensor"],
            sensor_name=_resolve_sensor_name(g["sensor"], sat),
            satellite=sat,
            wrs_path=int(g["path"]),
            wrs_row=int(g["row"]),
            acquisition_date=acq,
            ground_station_id=g["gsi"],
            archive_version=g["version"],
        )

    raise ValueError(f"Unrecognized Landsat Product ID or Entity ID format: '{identifier}'.")


def main() -> None:
    """Run an offline demonstration of QA decoding, WRS-2 phase, and ID parsing."""
    print("=== Landsat Collection 2 QA_PIXEL Decoder Demo ===")
    sample_values = {
        "Clear land (L8-9, cloud_conf=Low)": encode_qa_pixel(clear=True, cloud_conf=1, shadow_conf=1, snow_conf=1, cirrus_conf=1),
        "Clear water (L8-9, cloud_conf=Low)": encode_qa_pixel(clear=True, water=True, cloud_conf=1, shadow_conf=1, snow_conf=1, cirrus_conf=1),
        "High-conf cloud + dilated (L8-9)": encode_qa_pixel(dilated_cloud=True, cloud=True, cloud_conf=3, shadow_conf=1, snow_conf=1, cirrus_conf=1),
        "USGS canonical L8-9 value 21824": 21824,
    }
    for label, val in sample_values.items():
        dec = decode_qa_pixel(val, sensor="L8-9")
        print(
            f"  {label}: {val} (0b{dec['binary']}) -> "
            f"clear={dec['clear']}, water={dec['water']}, cloud={dec['cloud']}, "
            f"cloud_conf={dec['cloud_confidence_label']}, "
            f"pass_filter={is_clear_pixel(val)}"
        )

    print("\n=== QA_RADSAT Decoder Demo ===")
    radsat_l89 = (1 << 1) | (1 << 11)  # Band 2 saturated + Terrain Occlusion
    dec_r89 = decode_qa_radsat(radsat_l89, sensor="L8-9")
    print(f"  L8-9 QA_RADSAT={radsat_l89} (0b{dec_r89['binary']}): {dec_r89['active_flags']}")
    radsat_l47 = (1 << 5) | (1 << 8) | (1 << 9)  # B6L + B6H + dropped pixel
    dec_r47 = decode_qa_radsat(radsat_l47, sensor="L4-7")
    print(f"  L4-7 QA_RADSAT={radsat_l47} (0b{dec_r47['binary']}): {dec_r47['active_flags']}")

    print("\n=== WRS-2 Ground-Track Phase Demo ===")
    print(f"  Orbit period: {WRS2_ORBIT_PERIOD_MIN:.4f} min | Path spacing: {WRS2_PATH_SPACING_DEG:.4f} deg")
    print(f"  First 5 orbits from Path 1: {[wrs2_path_for_orbit(k) for k in range(5)]}")
    for p, r in ((1, 60), (44, 34), (44, 184)):
        print(
            f"  Path {p:03d}, Row {r:03d}: orbit_in_cycle={wrs2_orbit_in_cycle(p):3d}, "
            f"desc_lon={wrs2_descending_node_lon(p):7.2f} E, "
            f"asc_lon={wrs2_ascending_node_lon(p):7.2f} E, "
            f"approx_lat={wrs2_row_center_lat_approx(r):+6.2f} N ({wrs2_pass_direction(r)})"
        )
    print(f"  Nominal days from Path 044 to Path 043: {wrs2_days_between_paths(44, 43):.2f} d")

    print("\n=== Scene Identifier Parser Demo ===")
    for sample_id in (
        "LC08_L2SP_044034_20210815_20210824_02_T1",
        "LC80440342021227LGN00",
    ):
        parsed = parse_landsat_id(sample_id)
        print(f"  {sample_id} -> {parsed}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Appendix B: Offline Landsat orbital catalog parser, J2 precession, and plotter.

Reads the repository's authoritative CelesTrak snapshots:
- ``data/satcat_landsat.json`` (8 cataloged Landsat payloads, fetched 2026-12-30T06:22:18Z)
- ``data/tle_landsat.txt`` (7 active GP/TLE sets; Landsat 4 decayed 2025-10-08)

Provides reusable, offline-testable functions:
1. ``tle_checksum(line)`` — standard modulo-10 checksum verification.
2. ``parse_tle_file(path)`` — parses 3-line element sets and derives Keplerian
   semi-major axis, perigee/apogee altitudes, and period.
3. ``j2_secular_rates(a_km, e, inc_deg)`` — first-order secular J2 nodal
   precession (dOmega/dt) and apsidal precession (domega/dt) in deg/day.
4. ``propagate_ground_track(tle, duration_s, dt_s)`` — Keplerian + J2-secular
   one-orbit ground-track propagator (lat, lon) in degrees.
5. ``plot_orbital_altitudes_history(satcat_path, output_path)`` — generates
   ``figures/figB_orbital_altitudes_history.png`` at 300 DPI.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np


# Fundamental WGS 84 / EGM96 Earth constants (consistent with Ch. 1)
MU_EARTH_KM3_S2 = 398_600.4418       # km^3 s^-2, GM_Earth
R_EARTH_EQ_KM = 6_378.137            # km, WGS 84 equatorial radius
J2_EARTH = 1.08262668e-3             # dimensionless, zonal harmonic J2
SECONDS_PER_DAY = 86_400.0           # s day^-1
OMEGA_EARTH_RAD_S = 7.2921150e-5     # rad s^-1, sidereal rotation rate
SUN_SYNC_RATE_DEG_DAY = 360.0 / 365.2422  # +0.985647 deg/day

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SATCAT_PATH = ROOT_DIR / "data" / "satcat_landsat.json"
DEFAULT_TLE_PATH = ROOT_DIR / "data" / "tle_landsat.txt"
DEFAULT_FIG_PATH = ROOT_DIR / "figures" / "figB_orbital_altitudes_history.png"

# Nominal operational mission altitudes (km) from USGS WRS-1 / WRS-2 baselines
NOMINAL_ALTITUDE_KM: dict[int, float] = {
    6126: 917.0,   # Landsat 1 (ERTS-1), WRS-1
    7615: 917.0,   # Landsat 2, WRS-1
    10702: 917.0,  # Landsat 3, WRS-1
    13367: 705.0,  # Landsat 4, WRS-2
    14780: 705.0,  # Landsat 5, WRS-2
    25682: 705.0,  # Landsat 7, WRS-2
    39084: 705.0,  # Landsat 8, WRS-2
    49260: 705.0,  # Landsat 9, WRS-2
}


@dataclass(frozen=True)
class TLERecord:
    """Parsed NORAD/CelesTrak Two-Line Element set with derived Keplerian terms."""

    name: str
    norad_id: int
    classification: str
    intl_designator: str
    epoch_year: int
    epoch_day: float
    mean_motion_dot_rev_day2: float
    bstar_str: str
    element_set_no: int
    rev_at_epoch: int
    inc_deg: float
    raan_deg: float
    ecc: float
    argp_deg: float
    mean_anom_deg: float
    mean_motion_rev_day: float
    semi_major_axis_km: float
    perigee_km: float
    apogee_km: float
    period_min: float
    line1: str
    line2: str
    checksum_ok: bool


def tle_checksum(line: str) -> int:
    """Compute the standard NORAD modulo-10 checksum over columns 1-68 of a TLE line."""
    clean = line.rstrip("\r\n")
    if len(clean) < 68:
        raise ValueError(f"TLE line shorter than 68 characters: {len(clean)}")
    total = 0
    for ch in clean[:68]:
        if ch.isdigit():
            total += int(ch)
        elif ch == "-":
            total += 1
    return total % 10


def _decode_epoch_year(two_digit_year: int) -> int:
    """Convert NORAD 2-digit TLE year to 4-digit year (1957-2056 window)."""
    return 1900 + two_digit_year if two_digit_year >= 57 else 2000 + two_digit_year


def parse_tle_file(path: str | Path = DEFAULT_TLE_PATH) -> list[TLERecord]:
    """Parse a CelesTrak 3LE/TLE text file into ``TLERecord`` objects.

    Comment lines beginning with ``#`` and blank lines are skipped. Each
    element set consists of an optional title line followed by Line 1 and
    Line 2 (fixed 69-column format).
    """
    tle_path = Path(path)
    raw_lines = [
        ln.rstrip("\r\n")
        for ln in tle_path.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.lstrip().startswith("#")
    ]

    records: list[TLERecord] = []
    idx = 0
    while idx < len(raw_lines):
        if raw_lines[idx].startswith("1 "):
            name = f"NORAD {raw_lines[idx][2:7].strip()}"
            line1 = raw_lines[idx]
            line2 = raw_lines[idx + 1]
            idx += 2
        else:
            name = raw_lines[idx].strip()
            line1 = raw_lines[idx + 1]
            line2 = raw_lines[idx + 2]
            idx += 3

        if not (line1.startswith("1 ") and line2.startswith("2 ")):
            raise ValueError(f"Invalid TLE pair for {name!r}")

        norad_id = int(line1[2:7])
        if norad_id != int(line2[2:7]):
            raise ValueError(f"Mismatched NORAD IDs in TLE for {name!r}")

        chk1 = int(line1[68]) == tle_checksum(line1)
        chk2 = int(line2[68]) == tle_checksum(line2)

        classification = line1[7]
        intl_designator = line1[9:17].strip()
        epoch_year = _decode_epoch_year(int(line1[18:20]))
        epoch_day = float(line1[20:32])
        mean_motion_dot = float(line1[33:43])
        bstar_str = line1[53:61].strip()
        element_set_no = int(line1[64:68])

        inc_deg = float(line2[8:16])
        raan_deg = float(line2[17:25])
        ecc = float("0." + line2[26:33].strip())
        argp_deg = float(line2[34:42])
        mean_anom_deg = float(line2[43:51])
        mean_motion_rev_day = float(line2[52:63])
        rev_at_epoch = int(line2[63:68])

        n_rad_s = mean_motion_rev_day * 2.0 * math.pi / SECONDS_PER_DAY
        semi_major_axis_km = (MU_EARTH_KM3_S2 / (n_rad_s ** 2)) ** (1.0 / 3.0)
        perigee_km = semi_major_axis_km * (1.0 - ecc) - R_EARTH_EQ_KM
        apogee_km = semi_major_axis_km * (1.0 + ecc) - R_EARTH_EQ_KM
        period_min = 1440.0 / mean_motion_rev_day

        records.append(
            TLERecord(
                name=name,
                norad_id=norad_id,
                classification=classification,
                intl_designator=intl_designator,
                epoch_year=epoch_year,
                epoch_day=epoch_day,
                mean_motion_dot_rev_day2=mean_motion_dot,
                bstar_str=bstar_str,
                element_set_no=element_set_no,
                rev_at_epoch=rev_at_epoch,
                inc_deg=inc_deg,
                raan_deg=raan_deg,
                ecc=ecc,
                argp_deg=argp_deg,
                mean_anom_deg=mean_anom_deg,
                mean_motion_rev_day=mean_motion_rev_day,
                semi_major_axis_km=semi_major_axis_km,
                perigee_km=perigee_km,
                apogee_km=apogee_km,
                period_min=period_min,
                line1=line1,
                line2=line2,
                checksum_ok=(chk1 and chk2),
            )
        )
    return records


def j2_secular_rates(a_km: float, e: float, inc_deg: float) -> tuple[float, float]:
    """Return first-order secular J2 rates ``(dOmega_dt, domega_dt)`` in deg/day.

    Uses the standard zonal harmonic perturbation equations:
        dOmega/dt = -3/2 * J2 * (R_E / p)^2 * n * cos(i)
        domega/dt =  3/4 * J2 * (R_E / p)^2 * n * (5 cos^2(i) - 1)
    where p = a (1 - e^2) is the semi-latus rectum and n = sqrt(mu / a^3).
    """
    if a_km <= R_EARTH_EQ_KM:
        raise ValueError("Semi-major axis must exceed Earth equatorial radius.")
    if not (0.0 <= e < 1.0):
        raise ValueError("Eccentricity must satisfy 0 <= e < 1.")

    p_km = a_km * (1.0 - e ** 2)
    n_rad_s = math.sqrt(MU_EARTH_KM3_S2 / (a_km ** 3))
    inc_rad = math.radians(inc_deg)
    cos_i = math.cos(inc_rad)
    factor = J2_EARTH * ((R_EARTH_EQ_KM / p_km) ** 2) * n_rad_s

    domega_node_rad_s = -1.5 * factor * cos_i
    domega_peri_rad_s = 0.75 * factor * (5.0 * (cos_i ** 2) - 1.0)

    rad_s_to_deg_day = math.degrees(1.0) * SECONDS_PER_DAY
    return (
        domega_node_rad_s * rad_s_to_deg_day,
        domega_peri_rad_s * rad_s_to_deg_day,
    )


def _solve_kepler(mean_anom_rad: float, e: float, tol: float = 1e-12) -> float:
    """Solve Kepler's equation M = E - e sin(E) via Newton-Raphson iteration."""
    m = mean_anom_rad % (2.0 * math.pi)
    e_anom = m if e < 0.8 else math.pi
    for _ in range(30):
        f = e_anom - e * math.sin(e_anom) - m
        f_prime = 1.0 - e * math.cos(e_anom)
        delta = f / f_prime
        e_anom -= delta
        if abs(delta) < tol:
            break
    return e_anom


def propagate_ground_track(
    tle: TLERecord,
    duration_s: float | None = None,
    dt_s: float = 30.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Propagate a ground track ``(times_s, lat_deg, lon_deg)`` from a TLE epoch.

    Applies two-body Keplerian motion with first-order secular J2 nodal and
    apsidal precession over a uniformly rotating Earth (Greenwich sidereal
    offset set to 0 at epoch, returning relative ground-track longitude in
    ``[-180, 180]`` degrees when ``duration_s`` covers one orbit or less).
    """
    if duration_s is None:
        duration_s = tle.period_min * 60.0

    times_s = np.arange(0.0, duration_s + 0.5 * dt_s, dt_s, dtype=np.float64)
    n_rad_s = tle.mean_motion_rev_day * 2.0 * math.pi / SECONDS_PER_DAY
    raan_dot_deg_day, argp_dot_deg_day = j2_secular_rates(
        tle.semi_major_axis_km, tle.ecc, tle.inc_deg
    )
    raan_dot_rad_s = math.radians(raan_dot_deg_day) / SECONDS_PER_DAY
    argp_dot_rad_s = math.radians(argp_dot_deg_day) / SECONDS_PER_DAY

    inc_rad = math.radians(tle.inc_deg)
    raan0 = math.radians(tle.raan_deg)
    argp0 = math.radians(tle.argp_deg)
    m0 = math.radians(tle.mean_anom_deg)

    lat_deg = np.empty_like(times_s)
    lon_deg = np.empty_like(times_s)

    for idx, t in enumerate(times_s):
        e_anom = _solve_kepler(m0 + n_rad_s * t, tle.ecc)
        sin_nu = math.sqrt(1.0 - tle.ecc ** 2) * math.sin(e_anom) / (1.0 - tle.ecc * math.cos(e_anom))
        cos_nu = (math.cos(e_anom) - tle.ecc) / (1.0 - tle.ecc * math.cos(e_anom))
        nu = math.atan2(sin_nu, cos_nu)

        u = argp0 + argp_dot_rad_s * t + nu
        raan = raan0 + raan_dot_rad_s * t

        # Inertial unit position vector
        cos_u, sin_u = math.cos(u), math.sin(u)
        cos_raan, sin_raan = math.cos(raan), math.sin(raan)
        cos_i, sin_i = math.cos(inc_rad), math.sin(inc_rad)

        x_eci = cos_raan * cos_u - sin_raan * sin_u * cos_i
        y_eci = sin_raan * cos_u + cos_raan * sin_u * cos_i
        z_eci = sin_u * sin_i

        # Rotate into Earth-fixed frame relative to epoch Greenwich meridian
        gmst = OMEGA_EARTH_RAD_S * t
        cos_g, sin_g = math.cos(gmst), math.sin(gmst)
        x_ecef = cos_g * x_eci + sin_g * y_eci
        y_ecef = -sin_g * x_eci + cos_g * y_eci

        lat_deg[idx] = math.degrees(math.asin(max(-1.0, min(1.0, z_eci))))
        lon_deg[idx] = math.degrees(math.atan2(y_ecef, x_ecef))

    return times_s, lat_deg, lon_deg


def load_satcat(path: str | Path = DEFAULT_SATCAT_PATH) -> dict[str, Any]:
    """Load the CelesTrak SATCAT JSON snapshot."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def plot_orbital_altitudes_history(
    satcat_path: str | Path = DEFAULT_SATCAT_PATH,
    output_path: str | Path = DEFAULT_FIG_PATH,
) -> Path:
    """Create the 300 DPI nominal vs. Dec 30, 2026 altitude history figure."""
    satcat = load_satcat(satcat_path)
    records = satcat["records"]
    fetched_utc = satcat["fetched_utc"]

    # Build ordered y-axis slots (top = Landsat 1, bottom = Landsat 10 baseline)
    labels = [
        "Landsat 1 (ERTS-1)\n6126 | 1972-058A",
        "Landsat 2\n7615 | 1975-004A",
        "Landsat 3\n10702 | 1978-026A",
        "Landsat 4\n13367 | 1982-072A",
        "Landsat 5\n14780 | 1984-021A",
        "Landsat 6\nNo NORAD/COSPAR",
        "Landsat 7\n25682 | 1999-020A",
        "Landsat 8\n39084 | 2013-008A",
        "Landsat 9\n49260 | 2021-088A",
        "Landsat 10 (Target)\nPrelim. May 2026",
    ]
    rec_by_id = {int(r["NORAD_CAT_ID"]): r for r in records}
    slot_ids: list[int | None] = [6126, 7615, 10702, 13367, 14780, None, 25682, 39084, 49260, -10]

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.titlesize": 12.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
    })

    fig, ax = plt.subplots(figsize=(10.6, 7.1), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#fbfcfe")

    # Vertical reference lines for WRS-1, WRS-2, and WRS-3 (stop below top labels)
    ax.plot([917, 917], [-0.45, len(labels) - 0.35], color="#3b6ea5",
            linestyle=":", linewidth=1.2, alpha=0.8, zorder=1)
    ax.plot([705, 705], [-0.45, len(labels) - 0.35], color="#2a7f62",
            linestyle=":", linewidth=1.2, alpha=0.8, zorder=1)
    ax.plot([653, 653], [-0.45, len(labels) - 0.35], color="#c45c26",
            linestyle="--", linewidth=1.5, alpha=0.9, zorder=1)

    # Top labels for vertical reference lines (well above plotted rows)
    y_top_label = -0.52
    ax.text(917, y_top_label, "WRS-1\n917 km", ha="center", va="bottom",
            fontsize=8.2, color="#2b5580", fontweight="bold")
    ax.text(705, y_top_label, "WRS-2\n705 km", ha="center", va="bottom",
            fontsize=8.2, color="#1f614b", fontweight="bold")
    ax.text(653, y_top_label, "WRS-3*\n653 km", ha="center", va="bottom",
            fontsize=8.2, color="#a84616", fontweight="bold")

    # Helper bbox so text never gets struck through by vertical grid/reference lines
    txt_bg = dict(boxstyle="square,pad=0.14", facecolor="#fbfcfe", edgecolor="none", alpha=0.96)

    # Color mapping by operational status
    color_active = "#1b7a57"
    color_retired = "#4e6d8c"
    color_decayed = "#b83b3b"
    color_future = "#c45c26"

    for y, catnr in enumerate(slot_ids):
        # Horizontal subtle row guide
        ax.axhline(y, color="#e6ebf0", linewidth=0.7, zorder=0)

        if catnr is None:
            # Landsat 6 failed to orbit
            ax.text(
                520, y,
                "Failed to achieve orbit — Oct 5, 1993 (Titan II 23G-5); no NORAD/COSPAR entry",
                va="center", ha="center", fontsize=8.2, style="italic", color="#7a2a2a",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#fceeee", edgecolor="#d9a5a5", linewidth=0.8),
                zorder=5,
            )
            continue

        if catnr == -10:
            # Preliminary May 2026 Landsat 10 baseline marker
            ax.scatter([653], [y], marker="D", s=74, color=color_future, edgecolor="white",
                       linewidth=0.8, zorder=4)
            ax.text(668, y, "653 km target (WRS-3; LRD target Dec 2031)*",
                    va="center", ha="left", fontsize=8.1, color="#8f3b12",
                    fontweight="bold", bbox=txt_bg, zorder=5)
            continue

        rec = rec_by_id[catnr]
        nom = NOMINAL_ALTITUDE_KM[catnr]
        peri = float(rec["PERIGEE"])
        apo = float(rec["APOGEE"])
        ops = rec["OPS_STATUS_CODE"]
        mid = 0.5 * (peri + apo)

        # Draw drift arrow from nominal operational altitude to current/final apogee
        if abs(mid - nom) > 12.0:
            arrow_color = color_decayed if ops == "D" else "#7f8c9a"
            ax.annotate(
                "",
                xy=(apo + 6.0, y),
                xytext=(nom - 7.0, y),
                arrowprops=dict(arrowstyle="->", color=arrow_color, lw=1.15, ls="--", alpha=0.82),
                zorder=2,
            )

        # Nominal operational altitude marker
        ax.scatter([nom], [y], marker="o", s=40, facecolor="white",
                   edgecolor="#2c3e50", linewidth=1.35, zorder=3)

        # Perigee-apogee bar (square marker for near-circular orbits < 8 km span)
        span = apo - peri
        bar_color = color_active if ops == "+" else (color_decayed if ops == "D" else color_retired)
        if span >= 8:
            ax.barh(y, span, left=peri, height=0.38, color=bar_color, alpha=0.90,
                    edgecolor="#1f2933", linewidth=0.7, zorder=4)
        else:
            ax.scatter([mid], [y], marker="s", s=88, color=bar_color,
                       edgecolor="#1f2933", linewidth=0.7, zorder=4)

        # Clean, non-overlapping text labels positioned away from markers and arrows
        if catnr in (6126, 7615, 10702):
            txt = f"{int(peri)}–{int(apo)} km  (retired '-')"
            ax.text(peri - 12, y, txt, va="center", ha="right", fontsize=8.0,
                    color="#2f4356", bbox=txt_bg, zorder=5)
        elif catnr == 13367:
            txt = f"Final: {int(peri)}–{int(apo)} km  (decayed 2025-10-08, 'D')"
            ax.text(428, y - 0.27, txt, va="bottom", ha="center", fontsize=7.9,
                    color="#8f2424", fontweight="bold", bbox=txt_bg, zorder=5)
        elif catnr == 14780:
            txt = f"{int(peri)}–{int(apo)} km  (retired '-', 93 km ecc. span)"
            ax.text(peri - 12, y, txt, va="center", ha="right", fontsize=8.0,
                    color="#2f4356", bbox=txt_bg, zorder=5)
        elif catnr == 25682:
            txt = f"{int(peri)}–{int(apo)} km  (decomm. 2025-06-04, '-')"
            ax.text(720, y, txt, va="center", ha="left", fontsize=8.0,
                    color="#2f4356", bbox=txt_bg, zorder=5)
        elif catnr in (39084, 49260):
            txt = f"{int(peri)}–{int(apo)} km  (active '+', WRS-2)"
            ax.text(720, y, txt, va="center", ha="left", fontsize=8.0,
                    color="#155e43", fontweight="bold", bbox=txt_bg, zorder=5)

    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=8.4)
    ax.invert_yaxis()
    ax.set_xlim(95, 1025)
    ax.set_ylim(len(labels) - 0.35, -1.05)
    ax.set_xlabel("Orbit Altitude Above Earth Equatorial Radius (km)")
    ax.set_title("Landsat Fleet Orbital Altitudes: Nominal Operational vs. CelesTrak Snapshot", pad=12)
    ax.grid(axis="x", linestyle="-", linewidth=0.45, color="#dce3ea", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="white",
               markeredgecolor="#2c3e50", markeredgewidth=1.3, markersize=6.5,
               label="Nominal operational altitude"),
        Patch(facecolor=color_active, edgecolor="#1f2933", label="Active ('+') perigee–apogee"),
        Patch(facecolor=color_retired, edgecolor="#1f2933", label="Retired / non-ops ('-') on orbit"),
        Patch(facecolor=color_decayed, edgecolor="#1f2933", label="Decayed ('D') final SATCAT entry"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=color_future,
               markeredgecolor="white", markersize=7.0, label="Landsat 10 prelim. target*"),
    ]
    ax.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.48, -0.125),
              frameon=True, facecolor="white", edgecolor="#cfd8e3", fontsize=7.9, ncol=3)

    fig.text(
        0.02, 0.012,
        f"Source: CelesTrak SATCAT snapshot fetched {fetched_utc} (data/satcat_landsat.json). "
        "*Landsat 10 reflects the preliminary May 2026 NASA/USGS restructured baseline.",
        fontsize=7.6, color="#4a5568",
    )

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0.0, 0.04, 1.0, 1.0))
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    return out_path


def main() -> None:
    """Print parsed TLE diagnostics, J2 rates, checksums, and render Figure B.1."""
    tles = parse_tle_file(DEFAULT_TLE_PATH)
    print(f"Parsed {len(tles)} active TLE sets from {DEFAULT_TLE_PATH.name}")
    print(
        f"{'Name':<20} {'NORAD':>5} {'CHK':>3} {'a (km)':>9} {'e':>9} "
        f"{'i (deg)':>8} {'RAAN':>8} {'ArgP':>8} {'M':>8} {'n (r/d)':>10} "
        f"{'Peri':>6} {'Apo':>6} {'dRAAN/dt':>9} {'dArgP/dt':>9}"
    )
    for t in tles:
        d_raan, d_argp = j2_secular_rates(t.semi_major_axis_km, t.ecc, t.inc_deg)
        print(
            f"{t.name:<20} {t.norad_id:>5d} {'OK' if t.checksum_ok else 'BAD':>3} "
            f"{t.semi_major_axis_km:>9.3f} {t.ecc:>9.7f} {t.inc_deg:>8.4f} "
            f"{t.raan_deg:>8.4f} {t.argp_deg:>8.4f} {t.mean_anom_deg:>8.4f} "
            f"{t.mean_motion_rev_day:>10.8f} {t.perigee_km:>6.1f} {t.apogee_km:>6.1f} "
            f"{d_raan:>+9.4f} {d_argp:>+9.4f}"
        )

    # Demonstrate one-orbit ground-track propagation on Landsat 9
    l9 = next(t for t in tles if t.norad_id == 49260)
    times_s, lat_deg, lon_deg = propagate_ground_track(l9)
    print(
        f"\nLandsat 9 one-orbit ground track: {len(times_s)} samples, "
        f"duration {times_s[-1]/60.0:.2f} min, "
        f"lat range [{lat_deg.min():.2f}, {lat_deg.max():.2f}] deg"
    )

    fig_path = plot_orbital_altitudes_history(DEFAULT_SATCAT_PATH, DEFAULT_FIG_PATH)
    print(f"Saved figure to {fig_path}")


if __name__ == "__main__":
    main()

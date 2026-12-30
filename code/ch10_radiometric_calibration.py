#!/usr/bin/env python3
"""Chapter 10: Radiometric calibration, Level-1/Level-2 scaling, RTE LST, SBAF, and fleet spectra.

Implements core Landsat radiometric transformations across sensor generations:
  (a) MSS 6-bit nonlinear compression / decompression LUT (0..63 -> 0..127);
  (b) Collection 2 Level-1 DN -> TOA Spectral Radiance -> TOA Planetary Reflectance;
  (c) Collection 2 Level-2 DN -> Surface Reflectance and Surface Temperature;
  (d) Planck Brightness Temperature inversion and single-channel Radiative Transfer
      Equation (RTE) emissivity inversion (ASTER GED + atmospheric profile model);
  (e) Linear Spectral Band Adjustment Factor (SBAF) cross-sensor adjustment (ETM+ <-> OLI).

Generates ``figures/fig10_spectral_bands_all_gens.png`` at 300 DPI comparing MSS,
TM/ETM+, OLI/OLI-2 + TIRS/TIRS-2, Sentinel-2 MSI, and LandIS (May 2026 baseline)
spectral bandpasses over a schematic clear-sky atmospheric transmittance curve.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------------------------
# Collection 2 Level-2 Official Scaling Factors (USGS LSDS-1619)
# ---------------------------------------------------------------------------
C2_L2_SR_SCALE = 0.0000275
C2_L2_SR_OFFSET = -0.2
C2_L2_ST_SCALE = 0.00341802
C2_L2_ST_OFFSET = 149.0


@dataclass(frozen=True)
class ThermalCalibrationConstants:
    """Band-specific Planck linearization constants from Collection 2 MTL metadata."""

    mission: str
    band: str
    k1_w_m2_sr_um: float
    k2_k: float


# Representative Collection 2 MTL thermal constants (LSDS-1574 / LSDS-2082)
THERMAL_CONSTANTS: dict[tuple[str, str], ThermalCalibrationConstants] = {
    ("L8_TIRS", "B10"): ThermalCalibrationConstants("Landsat 8 TIRS", "B10", 774.8853, 1321.0789),
    ("L8_TIRS", "B11"): ThermalCalibrationConstants("Landsat 8 TIRS", "B11", 480.8883, 1201.1442),
    ("L9_TIRS2", "B10"): ThermalCalibrationConstants("Landsat 9 TIRS-2", "B10", 799.0284, 1329.2405),
    ("L9_TIRS2", "B11"): ThermalCalibrationConstants("Landsat 9 TIRS-2", "B11", 475.6581, 1198.3494),
}


# ---------------------------------------------------------------------------
# (a) MSS 6-Bit Nonlinear Decompression Lookup Table (0..63 -> 0..127)
# ---------------------------------------------------------------------------
def mss_decompression_lut() -> tuple[int, ...]:
    """Return a canonical 64-entry MSS decompression LUT (0..63 -> 0..127).

    Landsat 1-5 MSS compressed visible/NIR bands (MSS Bands 1-3, legacy 4-6)
    onboard using a 4-segment piecewise-linear approximation to a square-root
    response curve before 6-bit quantization (DN 0..63) to equalize shot-noise
    variance. Ground processing decompresses DN via a 64-element CPF table
    mapping 0..63 back onto a pseudo-7-bit linear scale 0..127. Note: operational
    ground pipelines use mission- and band-specific tables from each CPF.
    """
    # Four illustrative piecewise-linear decompression segments (slopes 1, ~1.83, ~2.71, ~3.78 -> 0..127)
    # Breakpoints at compressed DN = 0, 22, 40, 54, 63 give integer sums -> 127.
    lut: list[int] = []
    for q in range(64):
        if q <= 22:
            val = q                               # 0 -> 22  (slope 1, fine low-radiance steps)
        elif q <= 40:
            val = 22 + round(1.833333 * (q - 22)) # 22 -> 55 (slope ~1.83)
        elif q <= 54:
            val = 55 + round(2.714286 * (q - 40)) # 55 -> 93 (slope ~2.71)
        else:
            val = 93 + round(3.777778 * (q - 54)) # 93 -> 127 (slope ~3.78)
        lut.append(int(min(127, max(0, val))))
    return tuple(lut)


def decompress_mss_dn(dn_compressed: int | np.ndarray) -> int | np.ndarray:
    """Map compressed 6-bit MSS digital numbers (0..63) to 0..127 linear scale."""
    lut = np.asarray(mss_decompression_lut(), dtype=np.int32)
    arr = np.asarray(dn_compressed)
    if np.any(arr < 0) or np.any(arr > 63):
        raise ValueError("Compressed 6-bit MSS DN must lie in [0, 63].")
    out = lut[arr]
    if np.ndim(dn_compressed) == 0:
        return int(out)
    return out


# ---------------------------------------------------------------------------
# (b) Collection 2 Level-1 Radiance & TOA Planetary Reflectance
# ---------------------------------------------------------------------------
def dn_to_toa_radiance(
    dn: float | np.ndarray,
    radiance_mult: float,
    radiance_add: float,
) -> float | np.ndarray:
    """Convert Level-1 quantized DN (Q_cal) to TOA spectral radiance L_lambda."""
    return radiance_mult * dn + radiance_add


def dn_to_toa_reflectance_mtl(
    dn: float | np.ndarray,
    reflectance_mult: float,
    reflectance_add: float,
    sun_elevation_deg: float,
) -> float | np.ndarray:
    """Convert OLI/OLI-2 Level-1 DN to solar-angle-corrected TOA reflectance.

    In Landsat Collection 2 MTL metadata, REFLECTANCE_MULT_BAND_k and
    REFLECTANCE_ADD_BAND_k already incorporate the Earth-Sun distance factor d^2
    and solar exoatmospheric irradiance, requiring only division by sin(theta_elev)
    = cos(theta_s).
    """
    if not (0.0 < sun_elevation_deg <= 90.0):
        raise ValueError("Sun elevation angle must lie in (0, 90] degrees.")
    sin_elev = math.sin(math.radians(sun_elevation_deg))
    return (reflectance_mult * dn + reflectance_add) / sin_elev


def radiance_to_toa_reflectance(
    radiance: float | np.ndarray,
    earth_sun_dist_au: float,
    esun_w_m2_um: float,
    sun_zenith_deg: float,
) -> float | np.ndarray:
    """Convert TOA spectral radiance to TOA planetary reflectance (Chander et al. 2009)."""
    cos_sz = math.cos(math.radians(sun_zenith_deg))
    if cos_sz <= 0.0:
        raise ValueError("Sun zenith angle must be < 90 degrees.")
    return (math.pi * radiance * (earth_sun_dist_au ** 2)) / (esun_w_m2_um * cos_sz)


# ---------------------------------------------------------------------------
# (c) Collection 2 Level-2 Surface Reflectance & Surface Temperature
# ---------------------------------------------------------------------------
def c2_l2_surface_reflectance(
    dn: float | np.ndarray,
    mask_fill: bool = True,
) -> float | np.ndarray:
    """Scale Collection 2 Level-2 SR_Bk integer DN to surface reflectance."""
    arr = np.asarray(dn, dtype=np.float64)
    sr = C2_L2_SR_SCALE * arr + C2_L2_SR_OFFSET
    if mask_fill:
        sr = np.where(arr == 0, np.nan, sr)
    return float(sr) if np.ndim(dn) == 0 else sr


def c2_l2_surface_temperature_k(
    dn: float | np.ndarray,
    mask_fill: bool = True,
) -> float | np.ndarray:
    """Scale Collection 2 Level-2 ST_B10 integer DN to surface temperature (K)."""
    arr = np.asarray(dn, dtype=np.float64)
    st = C2_L2_ST_SCALE * arr + C2_L2_ST_OFFSET
    if mask_fill:
        st = np.where(arr == 0, np.nan, st)
    return float(st) if np.ndim(dn) == 0 else st


# ---------------------------------------------------------------------------
# (d) Planck Brightness Temperature & Single-Channel RTE Emissivity Inversion
# ---------------------------------------------------------------------------
def toa_radiance_to_brightness_temp_k(
    radiance: float | np.ndarray,
    k1: float,
    k2: float,
) -> float | np.ndarray:
    """Invert band-effective Planck relation to TOA brightness temperature (K)."""
    rad = np.asarray(radiance, dtype=np.float64)
    if np.any(rad <= 0.0):
        raise ValueError("TOA thermal radiance must be strictly positive.")
    tb = k2 / np.log((k1 / rad) + 1.0)
    return float(tb) if np.ndim(radiance) == 0 else tb


def brightness_temp_to_radiance(
    temp_k: float | np.ndarray,
    k1: float,
    k2: float,
) -> float | np.ndarray:
    """Evaluate band-effective Planck radiance L_lambda(T) from temperature (K)."""
    t_arr = np.asarray(temp_k, dtype=np.float64)
    if np.any(t_arr <= 0.0):
        raise ValueError("Temperature in Kelvin must be strictly positive.")
    rad = k1 / np.expm1(k2 / t_arr)
    return float(rad) if np.ndim(temp_k) == 0 else rad


def single_channel_rte_sensor_radiance(
    surface_temp_k: float | np.ndarray,
    emissivity: float | np.ndarray,
    tau_atm: float,
    l_up: float,
    l_down: float,
    k1: float,
    k2: float,
) -> float | np.ndarray:
    """Forward single-channel thermal radiative transfer equation (RTE).

    L_sensor = tau * [epsilon * B(T_s) + (1 - epsilon) * L_down] + L_up
    """
    b_ts = brightness_temp_to_radiance(surface_temp_k, k1, k2)
    return tau_atm * (emissivity * b_ts + (1.0 - emissivity) * l_down) + l_up


def single_channel_lst_invert(
    sensor_radiance: float | np.ndarray,
    emissivity: float | np.ndarray,
    tau_atm: float,
    l_up: float,
    l_down: float,
    k1: float,
    k2: float,
) -> float | np.ndarray:
    """Invert single-channel RTE to retrieve Land Surface Temperature T_s (K).

    Mirrors the Collection 2 single-channel algorithm (Cook et al. 2014), where
    surface emissivity epsilon is derived from ASTER GED and atmospheric terms
    (tau_atm, L_up, L_down) are interpolated from MERRA-2/GEOS-5 profiles via
    MODTRAN radiative transfer.
    """
    if not (0.0 < tau_atm <= 1.0):
        raise ValueError("Atmospheric transmittance tau_atm must lie in (0, 1].")
    eps = np.asarray(emissivity, dtype=np.float64)
    if np.any((eps <= 0.0) | (eps > 1.0)):
        raise ValueError("Surface emissivity must lie in (0, 1].")
    l_surf_rad = (np.asarray(sensor_radiance, dtype=np.float64) - l_up) / tau_atm
    b_ts = (l_surf_rad - (1.0 - eps) * l_down) / eps
    ts = toa_radiance_to_brightness_temp_k(b_ts, k1, k2)
    if np.ndim(sensor_radiance) == 0 and np.ndim(emissivity) == 0:
        return float(ts)
    return ts


# ---------------------------------------------------------------------------
# (e) Spectral Band Adjustment Factor (SBAF) Cross-Calibration (ETM+ <-> OLI)
# ---------------------------------------------------------------------------
# Representative linear SBAF coefficients (rho_OLI = slope * rho_ETMplus + offset)
# for arid PICS/vegetation harmonization (cf. Chander et al. 2013; Mishra et al. 2014).
SBAF_ETM_TO_OLI_PICS: dict[str, tuple[float, float]] = {
    "Blue": (1.012, -0.0014),
    "Green": (0.986, 0.0018),
    "Red": (1.004, -0.0009),
    "NIR": (1.028, -0.0032),
    "SWIR-1": (0.994, 0.0011),
    "SWIR-2": (0.981, 0.0020),
}


def apply_sbaf_linear(
    rho_source: float | np.ndarray,
    slope: float,
    offset: float = 0.0,
) -> float | np.ndarray:
    """Apply a linear Spectral Band Adjustment Factor: rho_target = slope * rho_source + offset."""
    return slope * rho_source + offset


def invert_sbaf_linear(
    rho_target: float | np.ndarray,
    slope: float,
    offset: float = 0.0,
) -> float | np.ndarray:
    """Invert linear SBAF mapping back to the source sensor reflectance scale."""
    if slope == 0.0:
        raise ValueError("SBAF slope cannot be zero.")
    return (rho_target - offset) / slope


# ---------------------------------------------------------------------------
# (f) Multi-Generation Spectral Bandpass Comparison Figure (300 DPI)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SpectralBandSpec:
    """Spectral bandpass [min_um, max_um] and category for plotting."""

    label: str
    min_um: float
    max_um: float
    category: str  # "VSWIR", "Pan", "Atmos", "RedEdge", "TIR"


def _schematic_transmittance(wavelength_um: np.ndarray) -> np.ndarray:
    """Clear-sky atmospheric transmittance profile matching Ch. 1 radiative physics."""
    lam = np.clip(wavelength_um, 0.25, 15.0)
    tau_r = 0.008569 * (lam ** -4) * (1.0 + 0.0113 * (lam ** -2) + 0.00013 * (lam ** -4))
    absorbers = [
        (0.27, 0.042, 18.0),
        (0.60, 0.045, 0.04),
        (0.762, 0.008, 0.95),
        (0.820, 0.012, 0.30),  # H2O band avoided by OLI Band 5 narrowing
        (0.94, 0.032, 0.72),
        (1.13, 0.035, 1.05),
        (1.38, 0.055, 6.50),
        (1.88, 0.060, 7.00),
        (2.01, 0.025, 0.70),
        (2.70, 0.140, 14.0),
        (4.26, 0.180, 18.0),
        (6.25, 1.050, 16.0),
        (9.60, 0.220, 0.75),
        (15.0, 1.050, 12.0),
    ]
    tau_gas = np.zeros_like(lam, dtype=np.float64)
    for center, width, strength in absorbers:
        tau_gas += strength * np.exp(-0.5 * ((lam - center) / width) ** 2)
    tau_cont = 0.08 * np.exp(-0.5 * ((lam - 11.0) / 3.5) ** 2)
    return np.clip(np.exp(-tau_r) * np.exp(-(tau_gas + tau_cont)), 0.0, 1.0)


def build_sensor_band_catalog() -> dict[str, list[SpectralBandSpec]]:
    """Return spectral bandpasses (um) across Landsat generations and Sentinel-2 MSI."""
    return {
        "MSS (L1–L5)": [
            SpectralBandSpec("B1", 0.50, 0.60, "VSWIR"),
            SpectralBandSpec("B2", 0.60, 0.70, "VSWIR"),
            SpectralBandSpec("B3", 0.70, 0.80, "VSWIR"),
            SpectralBandSpec("B4", 0.80, 1.10, "VSWIR"),
        ],
        "TM / ETM+ (L4–L7)": [
            SpectralBandSpec("B1", 0.45, 0.52, "VSWIR"),
            SpectralBandSpec("B2", 0.52, 0.60, "VSWIR"),
            SpectralBandSpec("B3", 0.63, 0.69, "VSWIR"),
            SpectralBandSpec("B4", 0.76, 0.90, "VSWIR"),
            SpectralBandSpec("Pan", 0.52, 0.90, "Pan"),
            SpectralBandSpec("B5", 1.55, 1.75, "VSWIR"),
            SpectralBandSpec("B7", 2.08, 2.35, "VSWIR"),
            SpectralBandSpec("B6", 10.40, 12.50, "TIR"),
        ],
        "OLI/TIRS (L8–L9)": [
            SpectralBandSpec("B1", 0.433, 0.453, "VSWIR"),
            SpectralBandSpec("B2", 0.450, 0.515, "VSWIR"),
            SpectralBandSpec("B3", 0.525, 0.600, "VSWIR"),
            SpectralBandSpec("B4", 0.630, 0.680, "VSWIR"),
            SpectralBandSpec("Pan", 0.500, 0.680, "Pan"),
            SpectralBandSpec("B5", 0.845, 0.885, "VSWIR"),
            SpectralBandSpec("B9", 1.360, 1.390, "Atmos"),
            SpectralBandSpec("B6", 1.560, 1.660, "VSWIR"),
            SpectralBandSpec("B7", 2.100, 2.300, "VSWIR"),
            SpectralBandSpec("B10", 10.60, 11.19, "TIR"),
            SpectralBandSpec("B11", 11.50, 12.51, "TIR"),
        ],
        "Sentinel-2 MSI": [
            SpectralBandSpec("B1", 0.433, 0.453, "VSWIR"),
            SpectralBandSpec("B2", 0.458, 0.523, "VSWIR"),
            SpectralBandSpec("B3", 0.543, 0.578, "VSWIR"),
            SpectralBandSpec("B4", 0.650, 0.680, "VSWIR"),
            SpectralBandSpec("B5", 0.698, 0.713, "RedEdge"),
            SpectralBandSpec("B6", 0.733, 0.748, "RedEdge"),
            SpectralBandSpec("B7", 0.773, 0.793, "RedEdge"),
            SpectralBandSpec("B8", 0.785, 0.900, "VSWIR"),
            SpectralBandSpec("B8A", 0.855, 0.875, "VSWIR"),
            SpectralBandSpec("B9", 0.935, 0.955, "Atmos"),
            SpectralBandSpec("B10", 1.360, 1.390, "Atmos"),
            SpectralBandSpec("B11", 1.565, 1.655, "VSWIR"),
            SpectralBandSpec("B12", 2.100, 2.280, "VSWIR"),
        ],
        "LandIS (L10, May 2026)": [
            SpectralBandSpec("B1", 0.402, 0.422, "Atmos"),
            SpectralBandSpec("B2", 0.433, 0.453, "VSWIR"),
            SpectralBandSpec("B3", 0.4575, 0.5225, "VSWIR"),
            SpectralBandSpec("B4", 0.5425, 0.5775, "VSWIR"),
            SpectralBandSpec("B5", 0.585, 0.615, "VSWIR"),
            SpectralBandSpec("B6", 0.610, 0.630, "VSWIR"),
            SpectralBandSpec("B7", 0.640, 0.660, "VSWIR"),
            SpectralBandSpec("B8", 0.650, 0.680, "VSWIR"),
            SpectralBandSpec("B9", 0.6975, 0.7125, "RedEdge"),
            SpectralBandSpec("B10", 0.7325, 0.7475, "RedEdge"),
            SpectralBandSpec("B11", 0.7845, 0.8995, "VSWIR"),
            SpectralBandSpec("B12", 0.855, 0.875, "VSWIR"),
            SpectralBandSpec("B13", 0.935, 0.955, "Atmos"),
            SpectralBandSpec("B14", 0.975, 0.995, "VSWIR"),
            SpectralBandSpec("B15", 1.025, 1.045, "VSWIR"),
            SpectralBandSpec("B16", 1.080, 1.100, "VSWIR"),
            SpectralBandSpec("B17", 1.360, 1.390, "Atmos"),
            SpectralBandSpec("B18", 1.565, 1.655, "VSWIR"),
            SpectralBandSpec("B19", 2.0255, 2.0505, "VSWIR"),
            SpectralBandSpec("B20", 2.088, 2.128, "VSWIR"),
            SpectralBandSpec("B21", 2.191, 2.231, "VSWIR"),
            SpectralBandSpec("B22", 8.175, 8.425, "TIR"),
            SpectralBandSpec("B23", 8.425, 8.775, "TIR"),
            SpectralBandSpec("B24", 8.925, 9.275, "TIR"),
            SpectralBandSpec("B25", 11.025, 11.575, "TIR"),
            SpectralBandSpec("B26", 11.725, 12.275, "TIR"),
        ],
    }


def generate_spectral_bands_figure(out_path: Path) -> None:
    """Generate figures/fig10_spectral_bands_all_gens.png at 300 DPI."""
    catalog = build_sensor_band_catalog()
    sensor_order = [
        "MSS (L1–L5)",
        "TM / ETM+ (L4–L7)",
        "OLI/TIRS (L8–L9)",
        "Sentinel-2 MSI",
        "LandIS (L10, May 2026)",
    ]
    row_y = {name: 4.5 - idx * 0.90 for idx, name in enumerate(sensor_order)}

    cat_colors = {
        "VSWIR": "#1f78b4",
        "RedEdge": "#33a02c",
        "Atmos": "#6a3d9a",
        "Pan": "#999999",
        "TIR": "#d95f02",
    }

    fig, (ax_vswir, ax_tir) = plt.subplots(
        1, 2, figsize=(12.2, 6.2), sharey=True,
        gridspec_kw={"width_ratios": [2.45, 1.0], "wspace": 0.06},
    )

    lam_v = np.linspace(0.38, 2.42, 1200)
    lam_t = np.linspace(7.80, 13.00, 600)
    trans_v = _schematic_transmittance(lam_v)
    trans_t = _schematic_transmittance(lam_t)

    # Background atmospheric transmittance mapped onto y in [0.0, 5.1] (0..100% -> 0..4.9)
    for ax, lam_grid, trans in ((ax_vswir, lam_v, trans_v), (ax_tir, lam_t, trans_t)):
        ax.fill_between(lam_grid, 0.0, trans * 4.85, color="#cfe8f7", alpha=0.55, zorder=1)
        ax.plot(lam_grid, trans * 4.85, color="#6baed6", lw=1.1, alpha=0.85, zorder=2)
        for y in row_y.values():
            ax.axhline(y, color="#dddddd", lw=0.7, zorder=0)

    # Draw band rectangles
    for s_name in sensor_order:
        y0 = row_y[s_name]
        for b in catalog[s_name]:
            is_tir = b.max_um > 4.0
            ax = ax_tir if is_tir else ax_vswir
            color = cat_colors[b.category]

            if b.category == "Pan":
                rect_y = y0 - 0.31
                rect_h = 0.17
                alpha = 0.55
            else:
                rect_y = y0 - 0.11
                rect_h = 0.30
                alpha = 0.88

            width = max(b.max_um - b.min_um, 0.014)
            rect = mpatches.Rectangle(
                (b.min_um, rect_y), width, rect_h,
                facecolor=color, edgecolor="#1c1c1c", linewidth=0.55, alpha=alpha, zorder=4,
            )
            ax.add_patch(rect)

            # Selective clean labels for major bands to prevent overlap
            xc = 0.5 * (b.min_um + b.max_um)
            if b.category == "Pan":
                ax.text(xc, rect_y - 0.03, b.label, ha="center", va="top", fontsize=6.6, color="#333333", zorder=5)
            elif s_name == "Sentinel-2 MSI":
                if b.label in {"B1", "B4", "B5", "B7", "B8A", "B9", "B10", "B11", "B12"}:
                    ax.text(xc, rect_y + rect_h + 0.04, b.label, ha="center", va="bottom", fontsize=6.3, color="#222222", zorder=5)
                elif b.label in {"B2", "B3", "B6", "B8"}:
                    ax.text(xc, rect_y - 0.03, b.label, ha="center", va="top", fontsize=6.3, color="#222222", zorder=5)
            elif s_name == "OLI/TIRS (L8–L9)":
                if b.label in {"B2", "B4"}:
                    ax.text(xc, rect_y - 0.03, b.label, ha="center", va="top", fontsize=6.3, color="#222222", zorder=5)
                else:
                    ax.text(xc, rect_y + rect_h + 0.04, b.label, ha="center", va="bottom", fontsize=6.5, color="#222222", zorder=5)
            elif s_name == "LandIS (L10, May 2026)":
                if b.label in {"B1", "B3", "B9", "B11", "B13", "B15", "B17", "B18", "B20", "B22", "B24", "B25", "B26"}:
                    ax.text(xc, rect_y + rect_h + 0.04, b.label, ha="center", va="bottom", fontsize=6.2, color="#222222", zorder=5)
                elif b.label in {"B7", "B12", "B21", "B23"}:
                    ax.text(xc, rect_y - 0.03, b.label, ha="center", va="top", fontsize=6.2, color="#222222", zorder=5)
            else:
                ax.text(xc, rect_y + rect_h + 0.04, b.label, ha="center", va="bottom", fontsize=6.5, color="#222222", zorder=5)

    # Annotate key atmospheric features cleanly without crossing bars
    ax_vswir.annotate(r"$\mathrm{O_2}$ A", xy=(0.762, 1.32), xytext=(0.762, 0.22),
                      fontsize=7.0, color="#08519c", ha="center",
                      arrowprops=dict(arrowstyle="->", color="#08519c", lw=0.75))
    ax_vswir.annotate(r"$\mathrm{H_2O}$ ($0.82\,\mu$m)", xy=(0.820, 3.05), xytext=(0.985, 3.12),
                      fontsize=7.0, color="#08519c", ha="left", va="center",
                      arrowprops=dict(arrowstyle="->", color="#08519c", lw=0.75))
    ax_vswir.text(1.38, 0.14, r"$\mathrm{H_2O}$ cirrus" "\n" r"(1.38 $\mu$m)", ha="center", va="bottom", fontsize=7.0, color="#08519c")
    ax_vswir.text(1.88, 0.14, r"$\mathrm{H_2O/CO_2}$" "\n" r"(1.88 $\mu$m)", ha="center", va="bottom", fontsize=7.0, color="#08519c")
    ax_tir.text(9.60, 2.35, r"$\mathrm{O_3}$" "\n" r"(9.6 $\mu$m)", ha="center", va="center", fontsize=7.2, color="#08519c",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))

    # Axes styling
    ax_vswir.set_xlim(0.38, 2.42)
    ax_tir.set_xlim(7.80, 13.00)
    ax_vswir.set_ylim(0.0, 5.25)
    ax_vswir.set_yticks([row_y[s] for s in sensor_order])
    ax_vswir.set_yticklabels(sensor_order, fontsize=9.2, fontweight="bold")
    ax_vswir.set_xlabel(r"VSWIR Wavelength ($\mu$m)", fontsize=10)
    ax_tir.set_xlabel(r"Thermal Infrared Wavelength ($\mu$m)", fontsize=10)
    ax_vswir.set_title("A. Visible, Near-IR & Shortwave-IR Spectral Placement", fontsize=10.5, loc="left", fontweight="bold")
    ax_tir.set_title("B. Thermal IR Windows", fontsize=10.5, loc="left", fontweight="bold")
    ax_vswir.grid(axis="x", ls=":", alpha=0.45)
    ax_tir.grid(axis="x", ls=":", alpha=0.45)

    # Legend
    legend_handles = [
        mpatches.Patch(color=cat_colors["VSWIR"], label="VSWIR Surface Bands"),
        mpatches.Patch(color=cat_colors["RedEdge"], label="Vegetation Red Edge"),
        mpatches.Patch(color=cat_colors["Atmos"], label="Atmospheric / Cirrus / Violet"),
        mpatches.Patch(color=cat_colors["Pan"], alpha=0.55, label="Panchromatic"),
        mpatches.Patch(color=cat_colors["TIR"], label="Thermal Infrared (TIR)"),
        mpatches.Patch(color="#cfe8f7", label="Clear-Sky Transmittance (0–100% bg)"),
    ]
    fig.legend(
        handles=legend_handles, loc="upper center", bbox_to_anchor=(0.53, 0.995),
        ncol=3, fontsize=8.3, frameon=True, framealpha=0.95,
    )
    fig.suptitle(
        "Spectral Bandpass Evolution: Landsat MSS through LandIS (May 2026 Baseline) vs. Sentinel-2 MSI",
        fontsize=11.8, fontweight="bold", y=1.045,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    out_fig = root / "figures" / "fig10_spectral_bands_all_gens.png"
    generate_spectral_bands_figure(out_fig)

    lut = mss_decompression_lut()
    rad_b10 = dn_to_toa_radiance(25000, 3.3420e-4, 0.1)
    tb_b10 = toa_radiance_to_brightness_temp_k(
        rad_b10,
        THERMAL_CONSTANTS[("L8_TIRS", "B10")].k1_w_m2_sr_um,
        THERMAL_CONSTANTS[("L8_TIRS", "B10")].k2_k,
    )
    ts_test = single_channel_lst_invert(
        rad_b10, emissivity=0.97, tau_atm=0.86, l_up=1.05, l_down=1.65,
        k1=THERMAL_CONSTANTS[("L8_TIRS", "B10")].k1_w_m2_sr_um,
        k2=THERMAL_CONSTANTS[("L8_TIRS", "B10")].k2_k,
    )
    print(f"Saved {out_fig}")
    print(f"MSS LUT sample: DN=0->{lut[0]}, DN=22->{lut[22]}, DN=40->{lut[40]}, DN=63->{lut[63]}")
    print(f"L8 B10 sample: DN=25000 -> L={rad_b10:.3f} W/(m^2 sr um), Tb={tb_b10:.2f} K, Ts={ts_test:.2f} K")


if __name__ == "__main__":
    main()

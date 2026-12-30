#!/usr/bin/env python3
"""Chapter 1: Radiometric physics, atmospheric windows, and J2 sun-synchronous orbits.

Computes Planck blackbody curves, Wien displacement peaks, Stefan-Boltzmann
exitance integrals, Rayleigh wavelength scaling, J2 sun-synchronous orbital
inclinations, and Worldwide Reference System (WRS-1, WRS-2, WRS-3) repeating
ground-track parameters, and saves publication-quality 300 DPI figures to
``figures/fig01_blackbody_windows.png`` and ``figures/fig01_sso_inclination.png``.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.constants import c as C_LIGHT, h as H_PLANCK, k as K_BOLTZMANN, sigma as SIGMA_SB


# Fundamental astrodynamic constants (WGS 84 / EGM96)
MU_EARTH = 3.986004418e14        # m^3 s^-2, Earth gravitational parameter
R_EARTH_EQ = 6_378_137.0         # m, Earth equatorial radius
J2_EARTH = 1.08262668e-3         # dimensionless, zonal harmonic J2
TROPICAL_YEAR_DAYS = 365.2422    # days
SECONDS_PER_DAY = 86_400.0       # s
OMEGA_EARTH_SIDEREAL = 7.2921150e-5  # rad s^-1
OMEGA_EARTH_SOLAR = 2.0 * math.pi / SECONDS_PER_DAY  # rad s^-1 (360 deg / solar day)
SUN_SYNC_RATE_RAD_S = 2.0 * math.pi / (TROPICAL_YEAR_DAYS * SECONDS_PER_DAY)
SUN_SYNC_RATE_DEG_DAY = 360.0 / TROPICAL_YEAR_DAYS

# Solar geometry constants for TOA irradiance scaling
R_SUN_M = 6.957e8                # m, nominal solar photospheric radius
AU_M = 1.495978707e11            # m, astronomical unit
SOLAR_SOLID_ANGLE_FACTOR = (R_SUN_M / AU_M) ** 2
WIEN_B_UM_K = 2897.771955        # um * K, Wien displacement constant


@dataclass(frozen=True)
class WRSBaseline:
    """Nominal orbital and Worldwide Reference System baseline."""

    name: str
    missions: str
    altitude_km: float
    published_inc_deg: float
    n_orbits: int
    n_days: int
    ltdn_str: str
    swath_km: float

    @property
    def repeat_ratio(self) -> float:
        return self.n_orbits / self.n_days

    @property
    def semi_major_axis_m(self) -> float:
        return R_EARTH_EQ + self.altitude_km * 1_000.0

    @property
    def equatorial_track_spacing_km(self) -> float:
        return (2.0 * math.pi * (R_EARTH_EQ / 1_000.0)) / self.n_orbits

    @property
    def equatorial_sidelap_pct(self) -> float:
        spacing = self.equatorial_track_spacing_km
        return max(0.0, (self.swath_km - spacing) / self.swath_km * 100.0)


WRS_BASELINES: tuple[WRSBaseline, ...] = (
    WRSBaseline("WRS-1", "Landsats 1–3", 917.0, 99.1, 251, 18, "09:30 ± 15 min", 185.0),
    WRSBaseline("WRS-2", "Landsats 4–5, 7–9", 705.0, 98.2, 233, 16, "10:00–10:12", 185.0),
    WRSBaseline("WRS-3", "Landsat 10 (May 2026 baseline)", 653.0, 98.0, 265, 18, "10:10 ± 5 min", 164.0),
)


def planck_spectral_radiance_um(
    wavelength_um: np.ndarray | float,
    temperature_k: float,
) -> np.ndarray:
    """Compute Planck blackbody spectral radiance B_lambda(T) in W m^-2 sr^-1 um^-1."""
    lam_um = np.asarray(wavelength_um, dtype=np.float64)
    lam_m = lam_um * 1.0e-6
    c1 = 2.0 * H_PLANCK * (C_LIGHT ** 2)
    c2 = (H_PLANCK * C_LIGHT) / K_BOLTZMANN
    exponent = np.clip(c2 / (lam_m * temperature_k), 1e-12, 700.0)
    radiance_per_m = c1 / (lam_m ** 5 * np.expm1(exponent))
    return radiance_per_m * 1.0e-6


def wien_peak_um(temperature_k: float) -> float:
    """Return Wien's displacement peak wavelength in micrometers."""
    return WIEN_B_UM_K / temperature_k


def stefan_boltzmann_exitance(temperature_k: float) -> float:
    """Return total hemispherical blackbody radiant exitance sigma * T^4 in W m^-2."""
    return float(SIGMA_SB * (temperature_k ** 4))


def rayleigh_optical_depth_approx(wavelength_um: np.ndarray | float) -> np.ndarray:
    """Approximate sea-level Rayleigh optical depth tau_R(lambda) (Hansen & Travis scaling)."""
    lam = np.asarray(wavelength_um, dtype=np.float64)
    return 0.008569 * (lam ** -4) * (1.0 + 0.0113 * (lam ** -2) + 0.00013 * (lam ** -4))


def keplerian_mean_motion(altitude_km: float) -> float:
    """Return Keplerian mean motion n (rad s^-1) for a circular orbit at altitude_km."""
    a = R_EARTH_EQ + altitude_km * 1_000.0
    return math.sqrt(MU_EARTH / (a ** 3))


def sun_synchronous_inclination_deg(altitude_km: float, eccentricity: float = 0.0) -> float:
    """Solve for the J2 sun-synchronous inclination (degrees) at circular/elliptical orbit."""
    a = R_EARTH_EQ + altitude_km * 1_000.0
    p = a * (1.0 - eccentricity ** 2)
    n = math.sqrt(MU_EARTH / (a ** 3))
    cos_i = -SUN_SYNC_RATE_RAD_S / (1.5 * J2_EARTH * ((R_EARTH_EQ / p) ** 2) * n)
    if abs(cos_i) > 1.0:
        raise ValueError(f"No sun-synchronous solution at altitude {altitude_km} km (cos_i={cos_i:.4f})")
    return math.degrees(math.acos(cos_i))


def nodal_precession_deg_per_day(
    altitude_km: float,
    inclination_deg: float,
    eccentricity: float = 0.0,
) -> float:
    """Compute secular J2 nodal precession rate dOmega/dt in degrees per solar day."""
    a = R_EARTH_EQ + altitude_km * 1_000.0
    p = a * (1.0 - eccentricity ** 2)
    n = math.sqrt(MU_EARTH / (a ** 3))
    omega_dot_rad_s = -1.5 * J2_EARTH * ((R_EARTH_EQ / p) ** 2) * n * math.cos(math.radians(inclination_deg))
    return math.degrees(omega_dot_rad_s) * SECONDS_PER_DAY


def solve_repeating_altitude_km(n_orbits: int, n_days: int) -> float:
    """Compute circular Keplerian altitude (km) matching Q = n_orbits / n_days solar-day repeat."""
    q_target = n_orbits / n_days
    n_target = q_target * OMEGA_EARTH_SOLAR
    a = (MU_EARTH / (n_target ** 2)) ** (1.0 / 3.0)
    return (a - R_EARTH_EQ) / 1_000.0


def schematic_atmospheric_transmittance(wavelength_um: np.ndarray) -> np.ndarray:
    """Construct a pedagogical clear-sky atmospheric transmittance profile (0.3-15 um).

    Combines Rayleigh scattering extinction with Gaussian/Lorentzian-like absorption
    bands representing major O3, O2, H2O, and CO2 features for visualization.
    """
    tau_r = rayleigh_optical_depth_approx(np.clip(wavelength_um, 0.25, 15.0))
    trans_rayleigh = np.exp(-tau_r)

    # Major gaseous absorption bands: (center_um, width_um, peak_optical_depth)
    absorbers = [
        (0.27, 0.042, 18.0),   # O3 Hartley/Huggins UV cutoff
        (0.60, 0.045, 0.04),   # O3 Chappuis weak visible band
        (0.762, 0.008, 0.95),  # O2 A-band
        (0.94, 0.032, 0.65),   # H2O rho-sigma-tau band
        (1.13, 0.035, 1.05),   # H2O
        (1.38, 0.055, 6.50),   # H2O strong band (Landsat 8/9 Band 9 cirrus)
        (1.88, 0.060, 7.00),   # H2O / CO2 gap between SWIR-1 and SWIR-2
        (2.01, 0.025, 0.70),   # CO2 triplet
        (2.70, 0.140, 14.0),   # H2O & CO2 opaque band (leaves 2.11-2.29 um SWIR-2 open)
        (4.26, 0.180, 18.0),   # CO2 fundamental
        (6.25, 1.050, 16.0),   # H2O vibration-rotation band (5-8 um)
        (9.60, 0.220, 0.70),   # O3 infrared band inside TIR window
        (15.0, 1.050, 12.0),   # CO2 15 um cutoff
        (18.8, 1.600, 7.50),   # H2O far-IR rotational absorption
    ]
    tau_gas = np.zeros_like(wavelength_um, dtype=np.float64)
    for center, width, strength in absorbers:
        tau_gas += strength * np.exp(-0.5 * ((wavelength_um - center) / width) ** 2)

    # Weak water vapor continuum across 8-14 um TIR window
    tau_cont = 0.08 * np.exp(-0.5 * ((wavelength_um - 11.0) / 3.5) ** 2)
    return np.clip(trans_rayleigh * np.exp(-(tau_gas + tau_cont)), 0.0, 1.0)


def generate_blackbody_windows_figure(out_path: Path) -> None:
    """Generate figures/fig01_blackbody_windows.png at 300 DPI."""
    lam = np.geomspace(0.25, 25.0, 1600)
    # Top-of-atmosphere reflected solar spectral radiance (Lambertian rho=0.25, SZA=35 deg)
    b_sun = planck_spectral_radiance_um(lam, 5778.0)
    e_toa_sun = math.pi * b_sun * SOLAR_SOLID_ANGLE_FACTOR
    l_reflected = (0.25 * e_toa_sun * math.cos(math.radians(35.0))) / math.pi

    # Earth surface thermal emission (T=288 K, emissivity=0.96)
    l_earth_288 = 0.96 * planck_spectral_radiance_um(lam, 288.0)
    l_earth_255 = planck_spectral_radiance_um(lam, 255.0)

    # Normalized curves for top panel
    b_sun_norm = b_sun / np.max(b_sun)
    b_earth_norm = planck_spectral_radiance_um(lam, 288.0) / np.max(planck_spectral_radiance_um(lam, 288.0))

    trans = schematic_atmospheric_transmittance(lam)

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(10.5, 7.6), sharex=True, gridspec_kw={"height_ratios": [1.05, 1.0]}
    )

    # Panel A: Normalized Planck curves & physical TOA radiance crossover
    ax1.plot(lam, b_sun_norm, color="#d95f02", lw=2.2, label=r"Solar photosphere ($T = 5778\,\mathrm{K}$, peak $0.50\,\mu\mathrm{m}$)")
    ax1.plot(lam, b_earth_norm, color="#1b9e77", lw=2.2, label=r"Earth surface ($T = 288\,\mathrm{K}$, peak $10.06\,\mu\mathrm{m}$)")
    ax1.fill_between(lam, 0, b_sun_norm, color="#d95f02", alpha=0.10)
    ax1.fill_between(lam, 0, b_earth_norm, color="#1b9e77", alpha=0.10)

    # Secondary axis showing absolute TOA spectral radiance (reflected vs emitted)
    ax1_r = ax1.twinx()
    ax1_r.loglog(lam, np.maximum(l_reflected, 1e-4), color="#7570b3", ls="--", lw=1.4, label=r"Reflected solar ($\rho=0.25, \theta_s=35^\circ$)")
    ax1_r.loglog(lam, np.maximum(l_earth_288, 1e-4), color="#e7298a", ls=":", lw=1.6, label=r"Emitted Earth ($\varepsilon=0.96, 288\,\mathrm{K}$)")
    ax1_r.set_ylim(1e-2, 3e2)
    ax1_r.set_ylabel(r"TOA spectral radiance ($\mathrm{W\,m^{-2}\,sr^{-1}\,\mu m^{-1}}$)", fontsize=9.5, color="#333333")
    ax1_r.tick_params(axis="y", labelsize=8.5)

    mask_mid = (lam >= 2.0) & (lam <= 6.0)
    lam_mid = lam[mask_mid]
    cross_idx = int(np.argmin(np.abs(l_reflected[mask_mid] - l_earth_288[mask_mid])))
    lam_cross = float(lam_mid[cross_idx])
    l_cross = float(l_reflected[mask_mid][cross_idx])

    ax1.axvline(lam_cross, color="#444444", ls="-.", lw=1.0, alpha=0.85)
    ax1_r.scatter([lam_cross], [l_cross], color="#222222", s=28, zorder=6)
    ax1_r.annotate(
        f"Solar / thermal\ncrossover ({lam_cross:.2f} $\\mu$m)",
        xy=(lam_cross, l_cross),
        xytext=(1.70, 2.8),
        fontsize=8.5,
        color="#222222",
        arrowprops=dict(arrowstyle="->", color="#444444", lw=0.9),
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85),
    )
    ax1.set_ylim(0, 1.12)
    ax1.set_ylabel("Normalized Planck radiance", fontsize=10)
    ax1.set_title("A. Solar vs. Terrestrial Planck Emission and TOA Crossover", fontsize=11, loc="left", fontweight="bold")
    ax1.grid(True, which="both", ls=":", alpha=0.4)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1_r.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=8.0, frameon=True, framealpha=0.94)

    # Panel B: Clear-sky transmission windows and Landsat 8/9 OLI + TIRS bands
    ax2.plot(lam, trans * 100.0, color="#1f4e78", lw=1.8, label="Schematic clear-sky transmittance")
    ax2.fill_between(lam, 0, trans * 100.0, color="#9ecae1", alpha=0.45)

    # OLI & TIRS spectral bands (um)
    oli_tirs_bands = [
        ("B1", 0.435, 0.451, "#4a1486", 94.5),
        ("B2", 0.452, 0.512, "#2171b5", 86.0),
        ("B3", 0.533, 0.590, "#238b45", 94.5),
        ("B4", 0.636, 0.673, "#cb181d", 86.0),
        ("B5", 0.851, 0.879, "#a50f15", 94.5),
        ("B9", 1.363, 1.384, "#6a51a3", 94.5),
        ("B6", 1.566, 1.651, "#d94801", 94.5),
        ("B7", 2.107, 2.294, "#8c2d04", 94.5),
        ("B10", 10.60, 11.19, "#08519c", 94.5),
        ("B11", 11.50, 12.51, "#08306b", 86.0),
    ]
    for name, b_min, b_max, col, y_txt in oli_tirs_bands:
        ax2.axvspan(b_min, b_max, color=col, alpha=0.58, ymin=0.0, ymax=0.80)
        x_txt = math.sqrt(b_min * b_max)
        if name == "B1":
            x_txt = 0.418
        ax2.text(
            x_txt,
            y_txt,
            name,
            ha="center",
            va="bottom",
            fontsize=7.6,
            fontweight="bold",
            color=col,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.75),
        )

    # Annotate primary atmospheric absorbers with clean white backgrounds
    absorber_bbox = dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.88)
    ax2.text(0.298, 12, r"$\mathrm{O_3}$", fontsize=8.3, fontweight="bold", color="#333333", bbox=absorber_bbox)
    ax2.annotate(
        r"$\mathrm{O_2}$",
        xy=(0.762, 18),
        xytext=(0.762, 42),
        ha="center",
        fontsize=8.0,
        fontweight="bold",
        color="#333333",
        arrowprops=dict(arrowstyle="->", color="#555555", lw=0.7),
        bbox=absorber_bbox,
    )
    ax2.annotate(
        r"$\mathrm{H_2O}$",
        xy=(1.38, 6),
        xytext=(1.22, 26),
        ha="center",
        fontsize=7.8,
        fontweight="bold",
        color="#333333",
        arrowprops=dict(arrowstyle="->", color="#555555", lw=0.7),
        bbox=absorber_bbox,
    )
    ax2.annotate(
        r"$\mathrm{H_2O}$",
        xy=(1.89, 5),
        xytext=(1.89, 28),
        ha="center",
        fontsize=7.8,
        fontweight="bold",
        color="#333333",
        arrowprops=dict(arrowstyle="->", color="#555555", lw=0.7),
        bbox=absorber_bbox,
    )
    ax2.annotate(
        r"$\mathrm{H_2O+CO_2}$",
        xy=(2.70, 5),
        xytext=(2.85, 34),
        ha="center",
        fontsize=7.6,
        fontweight="bold",
        color="#333333",
        arrowprops=dict(arrowstyle="->", color="#555555", lw=0.7),
        bbox=absorber_bbox,
    )
    ax2.text(4.26, 12, r"$\mathrm{CO_2}$", ha="center", fontsize=8.3, fontweight="bold", color="#333333", bbox=absorber_bbox)
    ax2.text(6.25, 12, r"$\mathrm{H_2O}$", ha="center", fontsize=8.3, fontweight="bold", color="#333333", bbox=absorber_bbox)
    ax2.text(9.60, 18, r"$\mathrm{O_3}$", ha="center", fontsize=8.0, fontweight="bold", color="#333333", bbox=absorber_bbox)
    ax2.text(15.2, 12, r"$\mathrm{CO_2}$", ha="center", fontsize=8.3, fontweight="bold", color="#333333", bbox=absorber_bbox)

    ax2.set_xscale("log")
    ax2.set_xlim(0.28, 20.0)
    ax2.set_xticks([0.3, 0.4, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 10.0, 12.0, 15.0, 20.0])
    ax2.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax2.set_ylim(0, 108)
    ax2.set_xlabel(r"Wavelength $\lambda$ ($\mu\mathrm{m}$, logarithmic scale)", fontsize=10)
    ax2.set_ylabel("Clear-sky transmittance (%)", fontsize=10)
    ax2.set_title("B. Atmospheric Transmission Windows and Landsat 8/9 OLI & TIRS Spectral Bands", fontsize=11, loc="left", fontweight="bold")
    ax2.grid(True, which="both", ls=":", alpha=0.4)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def generate_sso_figure(out_path: Path) -> None:
    """Generate figures/fig01_sso_inclination.png at 300 DPI."""
    alt_grid = np.linspace(400.0, 1150.0, 300)
    inc_grid = np.array([sun_synchronous_inclination_deg(h) for h in alt_grid])
    period_grid = np.array([2.0 * math.pi / keplerian_mean_motion(h) / 60.0 for h in alt_grid])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.2))

    # Panel A: Sun-synchronous inclination vs. altitude
    ax1.plot(alt_grid, inc_grid, color="#08519c", lw=2.3, label=r"Exact $J_2$ SSO curve ($\dot{\Omega}=0.9856^\circ/\mathrm{d}$)")
    ax1_r = ax1.twinx()
    ax1_r.plot(alt_grid, period_grid, color="#636363", ls="--", lw=1.4, label="Keplerian period (min)")
    ax1_r.set_ylabel("Keplerian orbital period (min)", fontsize=9.5, color="#555555")

    colors = {"WRS-1": "#d95f02", "WRS-2": "#1b9e77", "WRS-3": "#7570b3"}
    offsets = {"WRS-1": (-140, 2), "WRS-2": (14, -22), "WRS-3": (-118, 18)}
    for b in WRS_BASELINES:
        inc_calc = sun_synchronous_inclination_deg(b.altitude_km)
        ax1.scatter([b.altitude_km], [inc_calc], color=colors[b.name], s=70, zorder=5, edgecolor="black", lw=0.8)
        dx, dy = offsets[b.name]
        ax1.annotate(
            f"{b.name}\n({b.altitude_km:.0f} km, {inc_calc:.2f}°)",
            xy=(b.altitude_km, inc_calc),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.3,
            fontweight="bold",
            color=colors[b.name],
            arrowprops=dict(arrowstyle="->", color=colors[b.name], lw=0.9),
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85),
        )

    ax1.set_xlabel("Mean orbital altitude $h$ (km)", fontsize=10)
    ax1.set_ylabel("Sun-synchronous inclination $i$ (deg)", fontsize=10, color="#08519c")
    ax1.set_title("A. Sun-Synchronous Inclination vs. Altitude", fontsize=11, loc="left", fontweight="bold")
    ax1.grid(True, ls=":", alpha=0.45)
    l1, lab1 = ax1.get_legend_handles_labels()
    l2, lab2 = ax1_r.get_legend_handles_labels()
    ax1.legend(l1 + l2, lab1 + lab2, loc="upper left", fontsize=8.0, frameon=True, framealpha=0.92)

    # Panel B: Repeating ground-track spacing vs. repeat ratio
    names = [b.name for b in WRS_BASELINES]
    x = np.arange(len(names))
    spacings = [b.equatorial_track_spacing_km for b in WRS_BASELINES]
    swaths = [b.swath_km for b in WRS_BASELINES]
    bar_colors = [colors[n] for n in names]

    width = 0.36
    ax2.bar(x - width / 2, spacings, width, color=bar_colors, alpha=0.85, edgecolor="black", lw=0.7, label="Equatorial track spacing (km)")
    ax2.bar(x + width / 2, swaths, width, color="#bdbdbd", alpha=0.85, edgecolor="black", lw=0.7, label="Imaging swath width (km)")

    for idx, b in enumerate(WRS_BASELINES):
        ax2.text(
            x[idx] - width / 2 - 0.04,
            spacings[idx] + 3.0,
            f"{spacings[idx]:.1f}\n({b.n_orbits}/{b.n_days} d)",
            ha="center",
            va="bottom",
            fontsize=7.3,
        )
        ax2.text(
            x[idx] + width / 2 + 0.04,
            swaths[idx] + 3.0,
            f"{swaths[idx]:.0f}\n({b.equatorial_sidelap_pct:.1f}% lap)",
            ha="center",
            va="bottom",
            fontsize=7.3,
        )

    ax2.set_xticks(x)
    ax2.set_xticklabels(
        [
            "WRS-1\nLandsats 1–3",
            "WRS-2\nLandsats 4–5, 7–9",
            "WRS-3\nLandsat 10\n(May 2026 baseline)",
        ],
        fontsize=8.6,
    )
    ax2.set_ylim(0, 250)
    ax2.set_ylabel("Equatorial distance (km)", fontsize=10)
    ax2.set_title("B. WRS Ground-Track Spacing vs. Swath Sidelap", fontsize=11, loc="left", fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8.5, frameon=True)
    ax2.grid(True, axis="y", ls=":", alpha=0.45)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def run_verification() -> dict[str, object]:
    """Verify Planck integrals, Wien peaks, J2 SSO inclinations, and WRS repeat ratios."""
    lam_dense = np.geomspace(0.02, 2000.0, 250_000)
    sb_results: dict[float, tuple[float, float, float]] = {}
    for temp in (5778.0, 288.0, 255.0):
        # Integral over all solid angles in hemisphere: pi * integral B_lambda dlambda
        numeric_m = float(np.trapezoid(math.pi * planck_spectral_radiance_um(lam_dense, temp), lam_dense))
        analytic_m = stefan_boltzmann_exitance(temp)
        rel_err = abs(numeric_m - analytic_m) / analytic_m
        sb_results[temp] = (wien_peak_um(temp), numeric_m, rel_err)

    toa_solar_irr = stefan_boltzmann_exitance(5778.0) * SOLAR_SOLID_ANGLE_FACTOR
    wrs_rows = []
    for b in WRS_BASELINES:
        inc = sun_synchronous_inclination_deg(b.altitude_km)
        period_min = 2.0 * math.pi / keplerian_mean_motion(b.altitude_km) / 60.0
        h_exact = solve_repeating_altitude_km(b.n_orbits, b.n_days)
        precession = nodal_precession_deg_per_day(b.altitude_km, inc)
        wrs_rows.append(
            {
                "name": b.name,
                "altitude_km": b.altitude_km,
                "inclination_deg": inc,
                "period_min": period_min,
                "repeat_ratio": b.repeat_ratio,
                "keplerian_repeat_alt_km": h_exact,
                "precession_deg_day": precession,
                "eq_spacing_km": b.equatorial_track_spacing_km,
                "eq_sidelap_pct": b.equatorial_sidelap_pct,
            }
        )
    return {
        "stefan_boltzmann": sb_results,
        "toa_solar_irradiance_w_m2": toa_solar_irr,
        "target_precession_deg_day": SUN_SYNC_RATE_DEG_DAY,
        "wrs": wrs_rows,
    }


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    fig_dir = repo_root / "figures"
    fig1 = fig_dir / "fig01_blackbody_windows.png"
    fig2 = fig_dir / "fig01_sso_inclination.png"

    generate_blackbody_windows_figure(fig1)
    generate_sso_figure(fig2)
    summary = run_verification()

    print(f"Target SSO precession rate: {summary['target_precession_deg_day']:.6f} deg/day")
    print(f"Stefan-Boltzmann TOA Solar Irradiance (5778 K): {summary['toa_solar_irradiance_w_m2']:.2f} W/m^2")
    for temp, (peak, m_num, rel_err) in summary["stefan_boltzmann"].items():
        print(f"  T={temp:6.1f} K: Wien peak={peak:6.3f} um, M={m_num:12.2f} W/m^2 (rel err={rel_err:.2e})")
    for row in summary["wrs"]:
        print(
            f"  {row['name']}: h={row['altitude_km']:5.1f} km -> i={row['inclination_deg']:.3f} deg, "
            f"T={row['period_min']:.2f} min, Q={row['repeat_ratio']:.4f} orb/d, "
            f"h_rep={row['keplerian_repeat_alt_km']:.2f} km, "
            f"dS_eq={row['eq_spacing_km']:.2f} km, sidelap={row['eq_sidelap_pct']:.2f}%"
        )
    print(f"Saved: {fig1}")
    print(f"Saved: {fig2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

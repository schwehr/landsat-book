#!/usr/bin/env python3
"""Chapter 7: Power, propulsion delta-v budgets, and fleet spacecraft evolution.

Models triple-junction GaAs solar array BOL-to-EOL degradation, 705 km orbit
eclipse duration and 125 Ah NiH2 battery Depth-of-Discharge (DoD) sizing, and
Tsiolkovsky rocket-equation delta-v budgets for ascent, station-keeping, and
end-of-life (EOL) disposal on Landsat 8 and Landsat 9.

Generates ``figures/fig07_spacecraft_evolution.png`` at 300 DPI comparing
verified fleet metrics from ERTS-1 (Landsat 1) through Landsat 9.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# Astrodynamic & physical constants
G0_M_S2 = 9.80665                 # m s^-2, standard gravity
MU_EARTH = 3.986004418e14         # m^3 s^-2, Earth gravitational parameter
R_EARTH_M = 6_378_137.0           # m, Earth equatorial radius (WGS 84)
TSI_W_M2 = 1_361.0                # W m^-2, total solar irradiance at 1 AU

# Landsat 8 / 9 nominal baseline constants (eoPortal; LSDS-1574; LSDS-2082)
L89_ALTITUDE_KM = 705.0
L89_BATTERY_AH = 125.0
L89_BUS_VOLTAGE_NOM = 28.0        # V nominal (unregulated 22-36 V bus)
L89_POWER_EOL_W = 4_300.0         # W at EOL
L8_LAUNCH_MASS_KG = 2_780.0       # kg (eoPortal total observatory mass)
L8_DRY_MASS_KG = 1_512.0          # kg (eoPortal dry spacecraft mass)
L8_HYDRAZINE_KG = 386.0           # kg (eoPortal / Mann et al. 2012 class)
L9_LAUNCH_MASS_KG = 2_710.0       # kg (NASA launch mass; 2,711 kg rounded)


@dataclass(frozen=True)
class LandsatMissionHardware:
    """Verified spacecraft bus metrics across Landsat generations (1972-2026)."""

    short_name: str
    launch_year: int
    bus_family: str
    launch_mass_kg: float
    power_w: float
    power_basis: str
    storage_gbit: float
    storage_label: str
    design_life_yr: float
    actual_life_yr: float
    ongoing: bool = False
    failed_launch: bool = False


# Snapshot date: 2026-12-30. Primary sources: NASA Science mission pages,
# USGS Fact Sheets, and ESA eoPortal mission dossiers.
FLEET_HARDWARE: tuple[LandsatMissionHardware, ...] = (
    LandsatMissionHardware(
        "L1\n(1972)", 1972, "Nimbus-4 mod.", 953.0, 550.0, "BOL",
        54.0, "2x WBVTR\n(54 Gbit)", 1.0, 5.46,
    ),
    LandsatMissionHardware(
        "L2\n(1975)", 1975, "Nimbus-4 mod.", 953.0, 550.0, "BOL",
        54.0, "2x WBVTR\n(54 Gbit)", 1.0, 8.51,
    ),
    LandsatMissionHardware(
        "L3\n(1978)", 1978, "Nimbus-4 mod.", 960.0, 550.0, "BOL",
        54.0, "2x WBVTR\n(54 Gbit)", 1.0, 5.51,
    ),
    LandsatMissionHardware(
        "L4\n(1982)", 1982, "MMS", 1941.0, 1430.0, "BOL",
        0.0, "No SSR\n(TDRSS)", 3.0, 18.91,
    ),
    LandsatMissionHardware(
        "L5\n(1984)", 1984, "MMS", 1938.0, 1430.0, "BOL",
        0.0, "No SSR\n(TDRSS)", 3.0, 29.26,
    ),
    LandsatMissionHardware(
        "L6\n(1993)", 1993, "TIROS-N/DMSP", 2750.0, 1430.0, "Design",
        0.0, "Tape (lost)", 5.0, 0.0, failed_launch=True,
    ),
    LandsatMissionHardware(
        "L7\n(1999)", 1999, "LMMS/TIROS-N", 2200.0, 2252.0, "BOL",
        378.0, "378 Gbit\nSSR", 5.0, 26.14,
    ),
    LandsatMissionHardware(
        "L8\n(2013)", 2013, "LEOStar-3\n(SA-200HP)", 2780.0, 4300.0, "EOL",
        3140.0, "3,140 Gbit\nSSR (EOL)", 5.0, 13.88, ongoing=True,
    ),
    LandsatMissionHardware(
        "L9\n(2021)", 2021, "LEOStar-3", 2710.0, 4300.0, "EOL",
        3140.0, "3,140 Gbit\nSSR", 5.0, 5.26, ongoing=True,
    ),
)


def solar_array_bol_power(
    eol_power_w: float,
    years: float,
    annual_degradation: float = 0.0075,
) -> float:
    """Compute required Beginning-of-Life (BOL) power from target EOL power."""
    if not 0.0 <= annual_degradation < 1.0:
        raise ValueError("annual_degradation must be in [0, 1)")
    return eol_power_w / ((1.0 - annual_degradation) ** years)


def solar_array_eol_power(
    bol_power_w: float,
    years: float,
    annual_degradation: float = 0.0075,
) -> float:
    """Compute End-of-Life (EOL) solar array power after radiation degradation."""
    if not 0.0 <= annual_degradation < 1.0:
        raise ValueError("annual_degradation must be in [0, 1)")
    return bol_power_w * ((1.0 - annual_degradation) ** years)


def required_solar_array_area_m2(
    bol_power_w: float,
    cell_efficiency: float = 0.285,
    packing_factor: float = 0.90,
    inherent_loss: float = 0.92,
    sun_incidence_deg: float = 23.5,
) -> float:
    """Estimate solar array geometric area (m^2) needed to deliver bol_power_w."""
    cos_theta = math.cos(math.radians(sun_incidence_deg))
    effective_flux = TSI_W_M2 * cell_efficiency * packing_factor * inherent_loss * cos_theta
    return bol_power_w / effective_flux


def orbital_period_s(altitude_km: float) -> float:
    """Circular Keplerian orbital period in seconds."""
    a = R_EARTH_M + altitude_km * 1_000.0
    return 2.0 * math.pi * math.sqrt((a ** 3) / MU_EARTH)


def max_eclipse_duration_s(altitude_km: float, beta_deg: float = 22.0) -> float:
    """Compute cylindrical-shadow eclipse duration (s) for circular orbit at beta angle."""
    a = R_EARTH_M + altitude_km * 1_000.0
    beta_rad = math.radians(abs(beta_deg))
    beta_crit = math.asin(R_EARTH_M / a)
    if beta_rad >= beta_crit:
        return 0.0
    cos_phi = math.sqrt(max(0.0, 1.0 - (R_EARTH_M / a) ** 2)) / math.cos(beta_rad)
    cos_phi = min(1.0, max(-1.0, cos_phi))
    eclipse_fraction = math.acos(cos_phi) / math.pi
    return eclipse_fraction * orbital_period_s(altitude_km)


def battery_dod_fraction(
    eclipse_load_w: float,
    eclipse_duration_s: float,
    capacity_ah: float = L89_BATTERY_AH,
    bus_voltage_v: float = L89_BUS_VOLTAGE_NOM,
    discharge_efficiency: float = 0.92,
) -> float:
    """Compute battery Depth-of-Discharge (DoD) fraction during orbital eclipse."""
    eclipse_energy_wh = eclipse_load_w * (eclipse_duration_s / 3_600.0)
    battery_energy_wh = capacity_ah * bus_voltage_v
    return eclipse_energy_wh / (discharge_efficiency * battery_energy_wh)


def tsiolkovsky_delta_v(
    initial_mass_kg: float,
    propellant_mass_kg: float,
    isp_s: float,
) -> float:
    """Compute total delta-v (m s^-1) from the Tsiolkovsky rocket equation."""
    if propellant_mass_kg <= 0.0 or propellant_mass_kg >= initial_mass_kg:
        raise ValueError("propellant_mass_kg must lie in (0, initial_mass_kg)")
    final_mass_kg = initial_mass_kg - propellant_mass_kg
    return isp_s * G0_M_S2 * math.log(initial_mass_kg / final_mass_kg)


def propellant_for_delta_v(
    initial_mass_kg: float,
    delta_v_m_s: float,
    isp_s: float,
) -> float:
    """Compute propellant mass (kg) consumed for a maneuver of delta_v_m_s."""
    mass_ratio = math.exp(-delta_v_m_s / (isp_s * G0_M_S2))
    return initial_mass_kg * (1.0 - mass_ratio)


def hohmann_transfer_delta_v(alt1_km: float, alt2_km: float) -> float:
    """Compute total two-burn Hohmann transfer delta-v (m s^-1) between circular orbits."""
    r1 = R_EARTH_M + alt1_km * 1_000.0
    r2 = R_EARTH_M + alt2_km * 1_000.0
    a_t = 0.5 * (r1 + r2)
    v1 = math.sqrt(MU_EARTH / r1)
    v2 = math.sqrt(MU_EARTH / r2)
    vt1 = math.sqrt(MU_EARTH * (2.0 / r1 - 1.0 / a_t))
    vt2 = math.sqrt(MU_EARTH * (2.0 / r2 - 1.0 / a_t))
    return abs(vt1 - v1) + abs(v2 - vt2)


def deorbit_perigee_lower_dv(alt_init_km: float, alt_perigee_km: float) -> float:
    """Compute single-burn apoapsis maneuver delta-v (m s^-1) to lower perigee."""
    r_a = R_EARTH_M + alt_init_km * 1_000.0
    r_p = R_EARTH_M + alt_perigee_km * 1_000.0
    a_t = 0.5 * (r_a + r_p)
    v_circ = math.sqrt(MU_EARTH / r_a)
    v_apo_transfer = math.sqrt(MU_EARTH * (2.0 / r_a - 1.0 / a_t))
    return abs(v_circ - v_apo_transfer)


def generate_evolution_figure(output_path: Path) -> None:
    """Generate 4-panel fleet hardware evolution figure at 300 DPI."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.0,
        "ytick.labelsize": 8.5,
        "figure.titlesize": 12.5,
        "figure.titleweight": "bold",
    })

    labels = [m.short_name for m in FLEET_HARDWARE]
    x = np.arange(len(FLEET_HARDWARE))

    # Color code by spacecraft generation
    gen_colors = [
        "#6C7A89", "#6C7A89", "#6C7A89",  # Gen 1: Nimbus (L1-L3)
        "#2E86AB", "#2E86AB",             # Gen 2: MMS (L4-L5)
        "#95A5A6",                        # L6 launch failure
        "#F18F01",                        # Gen 3: L7 (LMMS)
        "#1B998B", "#0B5563",             # Gen 4: LEOStar-3 (L8, L9)
    ]

    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.8), dpi=300)
    fig.suptitle(
        "Evolution of Landsat Spacecraft Bus Capabilities (ERTS-1 to Landsat 9, 1972–2026)",
        y=0.975,
    )

    # Panel A: Launch Mass (kg)
    ax = axes[0, 0]
    masses = [m.launch_mass_kg for m in FLEET_HARDWARE]
    bars = ax.bar(x, masses, color=gen_colors, edgecolor="#222222", linewidth=0.6)
    bars[5].set_hatch("//")
    for idx, val in enumerate(masses):
        suffix = "*" if FLEET_HARDWARE[idx].failed_launch else ""
        ax.text(idx, val + 55, f"{val:,.0f}{suffix}", ha="center", va="bottom", fontsize=7.5)
    ax.set_title("A. Total Observatory Launch Mass (kg)")
    ax.set_ylabel("Launch Mass (kg)")
    ax.set_ylim(0, 3_300)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel B: Solar Array Power (W)
    ax = axes[0, 1]
    powers = [m.power_w for m in FLEET_HARDWARE]
    bars = ax.bar(x, powers, color=gen_colors, edgecolor="#222222", linewidth=0.6)
    bars[5].set_hatch("//")
    for idx, (val, m) in enumerate(zip(powers, FLEET_HARDWARE)):
        ax.text(idx, val + 90, f"{val:,.0f}\n({m.power_basis})", ha="center", va="bottom", fontsize=7.0)
    ax.set_title("B. Solar Array Power Capacity (W)")
    ax.set_ylabel("Electrical Power (W)")
    ax.set_ylim(0, 5_150)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel C: Onboard Data Storage (Gbit)
    ax = axes[1, 0]
    storage = [m.storage_gbit for m in FLEET_HARDWARE]
    # Plot on log-like pseudo-scale or linear with clear break; linear shows the
    # dramatic 58x leap from L1-L3/L7 to L8/L9 clearly while labeling small bars.
    bars = ax.bar(x, storage, color=gen_colors, edgecolor="#222222", linewidth=0.6)
    bars[5].set_hatch("//")
    for idx, m in enumerate(FLEET_HARDWARE):
        y_pos = m.storage_gbit + 70
        ax.text(idx, y_pos, m.storage_label, ha="center", va="bottom", fontsize=6.6)
    ax.set_title("C. Onboard Science Data Storage (Gbit Equivalent)")
    ax.set_ylabel("Storage Capacity (Gbit)")
    ax.set_ylim(0, 3_750)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel D: Design Life vs. Actual / Active Operational Lifetime (years)
    ax = axes[1, 1]
    design_life = [m.design_life_yr for m in FLEET_HARDWARE]
    actual_life = [m.actual_life_yr for m in FLEET_HARDWARE]
    w = 0.38
    ax.bar(
        x - w / 2, design_life, width=w, color="#D5DBDB",
        edgecolor="#444444", linewidth=0.6, label="Design Life (yr)",
    )
    act_bars = ax.bar(
        x + w / 2, actual_life, width=w, color=gen_colors,
        edgecolor="#222222", linewidth=0.6, label="Actual / Active Life (Dec 2026)",
    )
    for idx, m in enumerate(FLEET_HARDWARE):
        if m.failed_launch:
            ax.text(idx + w / 2, 0.5, "Fail", ha="center", va="bottom", fontsize=7.5, color="#900C3F", fontweight="bold")
        else:
            tag = "+" if m.ongoing else ""
            ax.text(idx + w / 2, m.actual_life_yr + 0.5, f"{m.actual_life_yr:.1f}{tag}", ha="center", va="bottom", fontsize=7.2)
    ax.set_title("D. Design Life vs. Operational Lifetime (Years)")
    ax.set_ylabel("Lifetime (Years)")
    ax.set_ylim(0, 34)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend(loc="upper left", fontsize=8.0, frameon=True)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.text(
        0.5, 0.012,
        "*L6 failed to reach orbit (2,750 kg incl. Star 37XFP AKM; ~2,200 kg bus). Panel D shows launch-to-decommissioning life (L2 ops 7.1 yr; L7 sci. 25.1 yr; '+' active Dec 30, 2026). "
        "Sources: NASA NTRS, USGS Handbooks/Releases, eoPortal.",
        ha="center", fontsize=7.6, color="#333333",
    )

    plt.tight_layout(rect=[0.0, 0.03, 1.0, 0.95])
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def main() -> int:
    """Compute representative L8/L9 EPS and propulsion metrics and generate Figure 7.1."""
    bol_5yr = solar_array_bol_power(L89_POWER_EOL_W, years=5.0, annual_degradation=0.0075)
    bol_10yr = solar_array_bol_power(L89_POWER_EOL_W, years=10.0, annual_degradation=0.0075)
    area_5yr = required_solar_array_area_m2(bol_5yr)
    area_10yr = required_solar_array_area_m2(bol_10yr)

    t_orb_min = orbital_period_s(L89_ALTITUDE_KM) / 60.0
    t_ecl_beta22_min = max_eclipse_duration_s(L89_ALTITUDE_KM, beta_deg=22.0) / 60.0
    t_ecl_beta0_min = max_eclipse_duration_s(L89_ALTITUDE_KM, beta_deg=0.0) / 60.0
    dod_1500w = battery_dod_fraction(1_500.0, t_ecl_beta22_min * 60.0) * 100.0
    dod_1800w = battery_dod_fraction(1_800.0, t_ecl_beta22_min * 60.0) * 100.0

    dv_total_228 = tsiolkovsky_delta_v(L8_LAUNCH_MASS_KG, L8_HYDRAZINE_KG, isp_s=228.0)
    dv_ascent = hohmann_transfer_delta_v(680.0, L89_ALTITUDE_KM)
    dv_deorbit_450 = deorbit_perigee_lower_dv(L89_ALTITUDE_KM, 450.0)
    dv_deorbit_350 = deorbit_perigee_lower_dv(L89_ALTITUDE_KM, 350.0)
    prop_ascent = propellant_for_delta_v(L8_LAUNCH_MASS_KG, dv_ascent, isp_s=228.0)
    prop_deorbit_450 = propellant_for_delta_v(L8_LAUNCH_MASS_KG - 200.0, dv_deorbit_450, isp_s=215.0)

    print("=== Landsat 8 / 9 EPS Sizing Summary ===")
    print(f"Target EOL power: {L89_POWER_EOL_W:.0f} W")
    print(f"Required BOL power (0.75%/yr): {bol_5yr:.0f} W (5 yr) | {bol_10yr:.0f} W (10 yr)")
    print(f"Est. active GaAs array area:   {area_5yr:.2f} m^2 (5 yr) | {area_10yr:.2f} m^2 (10 yr)")
    print(f"705 km orbital period:         {t_orb_min:.2f} min")
    print(f"Eclipse duration (beta=22/0):  {t_ecl_beta22_min:.2f} min / {t_ecl_beta0_min:.2f} min")
    print(f"125 Ah @ 28 V NiH2 DoD:        {dod_1500w:.1f}% (1500 W) | {dod_1800w:.1f}% (1800 W)")
    print("\n=== Landsat 8 / 9 Propulsion Delta-v Summary ===")
    print(f"Tsiolkovsky total delta-v (386 kg, Isp=228 s, m0=2780 kg): {dv_total_228:.1f} m/s")
    print(f"680 -> 705 km Hohmann ascent:  {dv_ascent:.2f} m/s (~{prop_ascent:.1f} kg N2H4)")
    print(f"705 -> 450 km perigee lower:   {dv_deorbit_450:.2f} m/s (~{prop_deorbit_450:.1f} kg N2H4)")
    print(f"705 -> 350 km perigee lower:   {dv_deorbit_350:.2f} m/s")

    fig_path = Path(__file__).resolve().parent.parent / "figures" / "fig07_spacecraft_evolution.png"
    generate_evolution_figure(fig_path)
    print(f"\nGenerated figure: {fig_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Appendix A: Ground-station pass geometry, Doppler, link budget, and CCSDS framing.

Offline reproducible script (NumPy + Matplotlib only; no network or credentials
required) supporting Appendix A of *The Landsat Program: Politics, Engineering,
Data Systems, and Global Earth Observation*.

Implements:
1. Circular non-rotating spherical-Earth zenith pass geometry, slant range,
   elevation angle, and Doppler shift f_d(t) = -(v_r / c) * f_0 for a 705 km
   Landsat-class LEO orbit.
2. Dish-diameter sweep (1.2 m to 11.3 m) computing gain, G/T, achieved E_b/N_0,
   and link margin at 5 deg elevation for:
   - Landsat 8/9 X-band science downlink (8,200.5 MHz, 384 Mbit/s, 62 W TWTA)
   - Illustrative lower-rate EO X-band direct broadcast (8,160.0 MHz, 15 Mbit/s)
   - Illustrative S-band TT&C housekeeping downlink (2,287.5 MHz, 2 kbit/s)
3. Synthetic CCSDS 133.0-B-2 Space Packet Primary Header encoder/decoder and
   32-bit Attached Sync Marker (ASM = 0x1ACFFC1D) frame-sync finder with
   optional Hamming-distance error tolerance.
4. Generates figures/figA_link_budget_doppler.png at 300 DPI.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import struct

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Physical and orbital constants (matching Chapter 11)
C_LIGHT_M_S = 299_792_458.0
K_BOLTZMANN_J_K = 1.380649e-23
K_BOLTZMANN_DB = 10.0 * math.log10(K_BOLTZMANN_J_K)  # -228.599 dB(W/(Hz K))
MU_EARTH_KM3_S2 = 398_600.4418
R_EARTH_KM = 6_378.137
ALT_LANDSAT_KM = 705.0

# CCSDS 131.0-B-5 32-bit Attached Sync Marker (0x1ACFFC1D)
CCSDS_ASM_BYTES = b"\x1a\xcf\xfc\x1d"
CCSDS_ASM_INT = 0x1ACFFC1D


def db10(value: float | np.ndarray) -> float | np.ndarray:
    """Convert linear power ratio to decibels."""
    return 10.0 * np.log10(value)


def orbital_period_s(altitude_km: float = ALT_LANDSAT_KM) -> float:
    """Circular orbital period (seconds) around a spherical Earth."""
    r_km = R_EARTH_KM + altitude_km
    return 2.0 * math.pi * math.sqrt((r_km ** 3) / MU_EARTH_KM3_S2)


def pass_slant_range_km(elevation_deg: float | np.ndarray, altitude_km: float = ALT_LANDSAT_KM) -> float | np.ndarray:
    """Slant range rho (km) for a spherical Earth of radius R_EARTH_KM."""
    eps = np.deg2rad(elevation_deg)
    ratio = (R_EARTH_KM + altitude_km) / R_EARTH_KM
    return R_EARTH_KM * (np.sqrt(ratio ** 2 - np.cos(eps) ** 2) - np.sin(eps))


def pass_central_angle_rad(elevation_deg: float | np.ndarray, altitude_km: float = ALT_LANDSAT_KM) -> float | np.ndarray:
    """Earth-centered half-angle psi (radians) from sub-satellite point to station."""
    eps = np.deg2rad(elevation_deg)
    return np.arccos((R_EARTH_KM / (R_EARTH_KM + altitude_km)) * np.cos(eps)) - eps


def fspl_db(slant_range_m: float | np.ndarray, freq_hz: float) -> float | np.ndarray:
    """Free-space path loss in dB."""
    wavelength_m = C_LIGHT_M_S / freq_hz
    return 20.0 * np.log10(4.0 * math.pi * slant_range_m / wavelength_m)


def beamwidth_3db_deg(dish_diameter_m: float | np.ndarray, freq_hz: float) -> float | np.ndarray:
    """Approximate half-power (-3 dB) beamwidth in degrees: 70 * lambda / D."""
    wavelength_m = C_LIGHT_M_S / freq_hz
    return 70.0 * wavelength_m / dish_diameter_m


def dish_gain_dbi(
    dish_diameter_m: float | np.ndarray,
    freq_hz: float,
    aperture_eff: float = 0.60,
) -> float | np.ndarray:
    """Parabolic dish on-axis gain in dBi."""
    wavelength_m = C_LIGHT_M_S / freq_hz
    gain_lin = aperture_eff * (math.pi * dish_diameter_m / wavelength_m) ** 2
    return db10(gain_lin)


def g_over_t_db_k(
    dish_diameter_m: float | np.ndarray,
    freq_hz: float,
    t_sys_k: float,
    aperture_eff: float = 0.60,
) -> float | np.ndarray:
    """Ground-station figure of merit G/T in dB/K."""
    return dish_gain_dbi(dish_diameter_m, freq_hz, aperture_eff) - db10(t_sys_k)


def simulate_zenith_pass(
    freq_hz: float = 8_200.5e6,
    altitude_km: float = ALT_LANDSAT_KM,
    min_elev_deg: float = 5.0,
    n_points: int = 501,
) -> dict[str, np.ndarray]:
    """Compute circular zenith pass elevation, slant range, range rate, and Doppler shift."""
    r_s = R_EARTH_KM + altitude_km
    t_orb = orbital_period_s(altitude_km)
    omega = 2.0 * math.pi / t_orb  # rad/s
    psi_max = float(pass_central_angle_rad(min_elev_deg, altitude_km))
    t_half = psi_max / omega

    t_s = np.linspace(-t_half, t_half, n_points)
    psi = omega * t_s
    rho_km = np.sqrt(R_EARTH_KM ** 2 + r_s ** 2 - 2.0 * R_EARTH_KM * r_s * np.cos(psi))
    sin_eps = np.clip((r_s * np.cos(psi) - R_EARTH_KM) / rho_km, -1.0, 1.0)
    elev_deg = np.rad2deg(np.arcsin(sin_eps))

    # d(rho)/dt in km/s: negative on approach (t < 0), positive receding (t > 0)
    v_r_km_s = (R_EARTH_KM * r_s * np.sin(psi) * omega) / rho_km
    doppler_hz = -((v_r_km_s * 1_000.0) / C_LIGHT_M_S) * freq_hz

    return {
        "time_s": t_s,
        "time_min": t_s / 60.0,
        "elevation_deg": elev_deg,
        "slant_range_km": rho_km,
        "range_rate_km_s": v_r_km_s,
        "doppler_hz": doppler_hz,
        "doppler_khz": doppler_hz / 1_000.0,
        "doppler_rate_hz_s": np.gradient(doppler_hz, t_s),
    }


def compute_link_budget_sweep(
    dish_diameters_m: np.ndarray,
    *,
    freq_hz: float,
    eirp_dbw: float,
    bit_rate_bps: float,
    required_ebn0_db: float,
    t_sys_k: float,
    atm_pol_loss_db: float = 1.50,
    aperture_eff: float = 0.60,
    altitude_km: float = ALT_LANDSAT_KM,
    elev_deg: float = 5.0,
) -> dict[str, np.ndarray]:
    """Evaluate G/T, C/N0, achieved E_b/N_0, and margin vs. dish diameter."""
    rho_m = float(pass_slant_range_km(elev_deg, altitude_km)) * 1_000.0
    loss_fspl = float(fspl_db(rho_m, freq_hz))
    gt = g_over_t_db_k(dish_diameters_m, freq_hz, t_sys_k, aperture_eff)
    cn0 = eirp_dbw - loss_fspl - atm_pol_loss_db + gt - K_BOLTZMANN_DB
    ebn0 = cn0 - db10(bit_rate_bps)
    margin = ebn0 - required_ebn0_db
    return {
        "dish_m": dish_diameters_m,
        "gain_dbi": dish_gain_dbi(dish_diameters_m, freq_hz, aperture_eff),
        "g_over_t_db_k": gt,
        "beamwidth_deg": beamwidth_3db_deg(dish_diameters_m, freq_hz),
        "fspl_db": np.full_like(dish_diameters_m, loss_fspl, dtype=float),
        "cn0_db_hz": cn0,
        "ebn0_db": ebn0,
        "margin_db": margin,
    }


@dataclass(frozen=True)
class SpacePacketHeader:
    """CCSDS 133.0-B-2 Space Packet Primary Header (6 octets / 48 bits)."""

    version: int
    packet_type: int
    sec_hdr_flag: int
    apid: int
    seq_flags: int
    seq_count: int
    data_length_minus_1: int

    @property
    def data_field_bytes(self) -> int:
        return self.data_length_minus_1 + 1


def encode_space_packet_header(
    *,
    apid: int,
    seq_count: int,
    data_field_bytes: int,
    version: int = 0,
    packet_type: int = 0,
    sec_hdr_flag: int = 1,
    seq_flags: int = 0b11,
) -> bytes:
    """Encode a 6-byte CCSDS 133.0-B-2 Space Packet Primary Header (big-endian)."""
    if not (0 <= version <= 7):
        raise ValueError("version must fit in 3 bits (0..7)")
    if packet_type not in (0, 1):
        raise ValueError("packet_type must be 0 (TM) or 1 (TC)")
    if sec_hdr_flag not in (0, 1):
        raise ValueError("sec_hdr_flag must be 0 or 1")
    if not (0 <= apid <= 0x7FF):
        raise ValueError("apid must fit in 11 bits (0..2047)")
    if not (0 <= seq_flags <= 0b11):
        raise ValueError("seq_flags must fit in 2 bits (0..3)")
    if not (0 <= seq_count <= 0x3FFF):
        raise ValueError("seq_count must fit in 14 bits (0..16383)")
    if not (1 <= data_field_bytes <= 65536):
        raise ValueError("data_field_bytes must be in 1..65536")

    word0 = (version << 13) | (packet_type << 12) | (sec_hdr_flag << 11) | apid
    word1 = (seq_flags << 14) | seq_count
    word2 = data_field_bytes - 1
    return struct.pack(">HHH", word0, word1, word2)


def decode_space_packet_header(raw_bytes: bytes) -> SpacePacketHeader:
    """Decode the first 6 bytes of a CCSDS 133.0-B-2 Space Packet Primary Header."""
    if len(raw_bytes) < 6:
        raise ValueError("Need at least 6 bytes for CCSDS Primary Header")
    word0, word1, word2 = struct.unpack(">HHH", raw_bytes[:6])
    return SpacePacketHeader(
        version=(word0 >> 13) & 0x7,
        packet_type=(word0 >> 12) & 0x1,
        sec_hdr_flag=(word0 >> 11) & 0x1,
        apid=word0 & 0x7FF,
        seq_flags=(word1 >> 14) & 0x3,
        seq_count=word1 & 0x3FFF,
        data_length_minus_1=word2,
    )


def wrap_cadu_with_asm(frame_payload: bytes, asm: bytes = CCSDS_ASM_BYTES) -> bytes:
    """Prepend the 32-bit CCSDS Attached Sync Marker (0x1ACFFC1D) to a transfer frame."""
    return asm + frame_payload


def _hamming_distance_4bytes(a: bytes, b: bytes) -> int:
    """Count differing bits between two 4-byte sequences."""
    val_a = int.from_bytes(a, "big")
    val_b = int.from_bytes(b, "big")
    return (val_a ^ val_b).bit_count()


def find_asm_offsets(
    byte_stream: bytes,
    *,
    asm: bytes = CCSDS_ASM_BYTES,
    max_bit_errors: int = 0,
) -> list[int]:
    """Locate byte offsets of the 32-bit ASM allowing up to max_bit_errors flipped bits."""
    asm_len = len(asm)
    if asm_len != 4:
        raise ValueError("ASM length must be 4 bytes (32 bits)")
    if max_bit_errors < 0:
        raise ValueError("max_bit_errors must be non-negative")

    offsets: list[int] = []
    if max_bit_errors == 0:
        start = 0
        while True:
            idx = byte_stream.find(asm, start)
            if idx == -1:
                break
            offsets.append(idx)
            start = idx + 1
        return offsets

    limit = len(byte_stream) - asm_len + 1
    for idx in range(max(0, limit)):
        if _hamming_distance_4bytes(byte_stream[idx : idx + asm_len], asm) <= max_bit_errors:
            offsets.append(idx)
    return offsets


def make_figure(out_path: Path) -> None:
    """Generate two-panel Doppler/pass geometry and dish-size link margin figure."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.labelsize": 9.5,
            "legend.fontsize": 8.2,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
        }
    )

    pass_x = simulate_zenith_pass(freq_hz=8_200.5e6, min_elev_deg=5.0)
    pass_s = simulate_zenith_pass(freq_hz=2_287.5e6, min_elev_deg=5.0)

    dishes = np.linspace(1.2, 11.3, 250)
    l89_x = compute_link_budget_sweep(
        dishes,
        freq_hz=8_200.5e6,
        eirp_dbw=17.92 + 3.0 - 1.5,  # 62 W TWTA + 3 dBi ECA - 1.5 dB loss = 19.42 dBW
        bit_rate_bps=384.0e6,
        required_ebn0_db=6.0,  # ~4.0 dB LDPC(8160,7136) + 2.0 dB impl. loss
        t_sys_k=150.0,
        atm_pol_loss_db=1.50,
    )
    eo_db_x = compute_link_budget_sweep(
        dishes,
        freq_hz=8_160.0e6,
        eirp_dbw=12.0,  # illustrative lower-rate EO direct broadcast EIRP
        bit_rate_bps=15.0e6,
        required_ebn0_db=8.0,  # concat. Viterbi/RS + impl. loss (illustrative)
        t_sys_k=150.0,
        atm_pol_loss_db=1.50,
    )
    sband_ttc = compute_link_budget_sweep(
        dishes,
        freq_hz=2_287.5e6,
        eirp_dbw=5.0,  # illustrative S-band TT&C EIRP
        bit_rate_bps=2.0e3,
        required_ebn0_db=10.0,  # PM/BPSK + impl. loss (illustrative)
        t_sys_k=200.0,
        atm_pol_loss_db=1.00,
    )

    fig, (ax1, ax3) = plt.subplots(1, 2, figsize=(12.2, 5.0), dpi=300)
    fig.subplots_adjust(left=0.068, right=0.975, top=0.83, bottom=0.145, wspace=0.31)

    # Panel A: Doppler shift & elevation for 705 km circular zenith pass
    t_min = pass_x["time_min"]
    color_x = "#1b4f72"
    color_s = "#2e86c1"
    color_el = "#b9770e"

    l1, = ax1.plot(t_min, pass_x["doppler_khz"], color=color_x, lw=2.1,
                   label="X-band Doppler (8,200.5 MHz)")
    l2, = ax1.plot(t_min, pass_s["doppler_khz"], color=color_s, lw=1.8, ls="--",
                   label="S-band Doppler (2,287.5 MHz)")
    ax1.axhline(0.0, color="#7f8c8d", lw=0.8, ls=":")
    ax1.set_xlabel("Time from Closest Approach, TCA (min)")
    ax1.set_ylabel("Doppler Shift, $f_d$ (kHz)", color=color_x)
    ax1.tick_params(axis="y", labelcolor=color_x)
    ax1.set_xlim(-6.2, 6.2)
    ax1.set_ylim(-230, 235)
    ax1.grid(True, alpha=0.28, ls="--")

    ax2 = ax1.twinx()
    l3, = ax2.plot(t_min, pass_x["elevation_deg"], color=color_el, lw=1.8, ls="-.",
                   label="Elevation Angle (deg)")
    ax2.set_ylabel("Elevation Angle, $\\varepsilon$ (deg)", color=color_el)
    ax2.tick_params(axis="y", labelcolor=color_el)
    ax2.set_ylim(0, 102)

    ax1.annotate(
        f"AOS (5°)\n+{pass_x['doppler_khz'][0]:.0f} kHz",
        xy=(t_min[0], pass_x["doppler_khz"][0]),
        xytext=(t_min[0] + 0.35, 108),
        fontsize=7.7,
        color=color_x,
        arrowprops={"arrowstyle": "->", "color": color_x, "lw": 0.9},
        bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": "#d5dbdb", "alpha": 0.95},
    )
    ax1.annotate(
        f"LOS (5°)\n{pass_x['doppler_khz'][-1]:.0f} kHz",
        xy=(t_min[-1], pass_x["doppler_khz"][-1]),
        xytext=(3.25, -106),
        fontsize=7.7,
        color=color_x,
        arrowprops={"arrowstyle": "->", "color": color_x, "lw": 0.9},
        bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": "#d5dbdb", "alpha": 0.95},
    )
    ax1.legend([l1, l2, l3], [l1.get_label(), l2.get_label(), l3.get_label()],
               loc="upper right", frameon=True, facecolor="white", framealpha=0.94, fontsize=7.6)
    ax1.set_title("(a) Zenith Pass Doppler & Elevation (705 km Orbit)", pad=10, fontweight="bold")

    # Panel B: Dish diameter vs clear-sky E_b/N_0 link margin at 5 deg elevation
    ax3.plot(dishes, l89_x["margin_db"], color="#922b21", lw=2.2,
             label="L8/9 X-band (8,200.5 MHz, 384 Mbit/s)")
    ax3.plot(dishes, eo_db_x["margin_db"], color="#1e8449", lw=2.0, ls="--",
             label="EO Direct Broadcast (8,160 MHz, 15 Mbit/s)*")
    ax3.plot(dishes, sband_ttc["margin_db"], color="#2874a6", lw=1.8, ls="-.",
             label="S-band TT&C (2,287.5 MHz, 2 kbit/s)*")
    ax3.axhline(0.0, color="#2c3e50", lw=1.0, ls="-")
    ax3.axhspan(-10, 0, color="#f5b7b1", alpha=0.24, label="Link does not close (< 0 dB)")
    ax3.axhspan(0, 3, color="#fdebd0", alpha=0.35, label="Marginal (< 3 dB rain reserve)")

    # Reference dish markers
    for d_ref, lbl, y_pos, ha_mode, x_shift in [
        (2.4, "2.4 m\nDIY/Uni", 21.5, "right", -0.14),
        (3.0, "3.0 m\nCGMS", 21.5, "left", 0.14),
        (11.3, "11.3 m\nLGN", 28.5, "right", -0.16),
    ]:
        ax3.axvline(d_ref, color="#7f8c8d", lw=0.8, ls=":")
        ax3.text(d_ref + x_shift, y_pos, lbl, ha=ha_mode, va="top", fontsize=7.5, color="#424949",
                 bbox={"boxstyle": "round,pad=0.16", "fc": "white", "ec": "none", "alpha": 0.88})

    # Mark L8/9 at 11.3 m
    l89_113 = float(np.interp(11.3, dishes, l89_x["margin_db"]))
    ax3.scatter([11.3], [l89_113], color="#922b21", zorder=5, s=36)
    ax3.annotate(
        f"+{l89_113:.1f} dB",
        xy=(11.3, l89_113),
        xytext=(9.05, 6.2),
        fontsize=7.7,
        color="#922b21",
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": "#922b21", "lw": 0.9},
        bbox={"boxstyle": "round,pad=0.18", "fc": "white", "ec": "#e6b0aa", "alpha": 0.94},
    )

    # Mark EO DB at 2.4 m
    eo_24 = float(np.interp(2.4, dishes, eo_db_x["margin_db"]))
    ax3.scatter([2.4], [eo_24], color="#1e8449", zorder=5, s=34)
    ax3.annotate(
        f"+{eo_24:.1f} dB",
        xy=(2.4, eo_24),
        xytext=(3.55, 8.8),
        fontsize=7.6,
        color="#1e8449",
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": "#1e8449", "lw": 0.9},
        bbox={"boxstyle": "round,pad=0.18", "fc": "white", "ec": "#a9dfbf", "alpha": 0.94},
    )

    ax3.set_xlabel("Parabolic Dish Diameter, $D$ (m)")
    ax3.set_ylabel("Clear-Sky $E_b/N_0$ Link Margin (dB)")
    ax3.set_xlim(1.0, 11.7)
    ax3.set_ylim(-10, 49)
    ax3.grid(True, alpha=0.28, ls="--")
    ax3.legend(loc="lower right", bbox_to_anchor=(0.99, 0.01), frameon=True,
               facecolor="white", framealpha=0.95, fontsize=6.6, ncol=2, columnspacing=0.9, handlelength=1.8)
    ax3.set_title("(b) Link Margin vs. Dish Size ($\\varepsilon = 5^\\circ$, $\\eta = 0.60$)", pad=10, fontweight="bold")

    fig.suptitle(
        "Ground-Station Pass Dynamics and Dish-Size Link Margin Tradeoff (705 km LEO Reference)",
        fontsize=12.0,
        fontweight="bold",
        y=0.955,
    )
    fig.text(
        0.5,
        0.025,
        "*Illustrative pedagogical EIRP assumptions (EO DB: 12 dBW, T_sys = 150 K; S-band TT&C: 5 dBW, T_sys = 200 K). "
        "L8/9 matches Ch. 11 (19.42 dBW EIRP, T_sys = 150 K, 384 Mbit/s).",
        ha="center",
        fontsize=7.6,
        color="#566573",
    )

    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    fig_path = repo_root / "figures" / "figA_link_budget_doppler.png"
    make_figure(fig_path)

    p = simulate_zenith_pass(freq_hz=8_200.5e6, min_elev_deg=5.0)
    print(f"Orbital period (705 km): {orbital_period_s() / 60.0:.2f} min")
    print(f"Zenith pass duration (>=5 deg): {(p['time_min'][-1] - p['time_min'][0]):.2f} min")
    print(f"Max X-band Doppler (8,200.5 MHz): +/-{abs(p['doppler_khz'][0]):.2f} kHz")
    print(f"Peak X-band Doppler rate at TCA: {np.min(p['doppler_rate_hz_s']):.1f} Hz/s")

    for d_m in (1.2, 1.8, 2.4, 3.0, 5.0, 11.3):
        l89 = compute_link_budget_sweep(
            np.array([d_m]), freq_hz=8_200.5e6, eirp_dbw=19.42,
            bit_rate_bps=384.0e6, required_ebn0_db=6.0, t_sys_k=150.0,
        )
        eo = compute_link_budget_sweep(
            np.array([d_m]), freq_hz=8_160.0e6, eirp_dbw=12.0,
            bit_rate_bps=15.0e6, required_ebn0_db=8.0, t_sys_k=150.0,
        )
        sb = compute_link_budget_sweep(
            np.array([d_m]), freq_hz=2_287.5e6, eirp_dbw=5.0,
            bit_rate_bps=2.0e3, required_ebn0_db=10.0, t_sys_k=200.0,
            atm_pol_loss_db=1.0,
        )
        print(
            f"D={d_m:4.1f} m | G/T(X)={l89['g_over_t_db_k'][0]:5.2f} dB/K | "
            f"bw3dB={l89['beamwidth_deg'][0]:4.2f} deg | "
            f"L8/9 margin={l89['margin_db'][0]:+6.2f} dB | "
            f"EO-15M margin={eo['margin_db'][0]:+6.2f} dB | "
            f"S-TT&C margin={sb['margin_db'][0]:+6.2f} dB"
        )

    # Synthetic CCSDS 133.0-B-2 Space Packet + ASM round-trip demo
    hdr = encode_space_packet_header(apid=0x042, seq_count=1234, data_field_bytes=16, sec_hdr_flag=1)
    payload = b"\x01\x02\x03\x04" * 4
    cadu = wrap_cadu_with_asm(hdr + payload)
    stream = b"\x00\xff\xaa" + cadu
    offsets = find_asm_offsets(stream)
    decoded = decode_space_packet_header(stream[offsets[0] + 4 : offsets[0] + 10])
    print(f"CCSDS ASM found at byte offset {offsets}; decoded={decoded}")
    print(f"Saved figure to {fig_path}")


if __name__ == "__main__":
    main()

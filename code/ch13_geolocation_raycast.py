#!/usr/bin/env python3
"""Chapter 13: Precision geolocation ray casting, quaternions, and relief displacement.

Provides clean, offline-runnable, importable implementations of core Landsat
line-of-sight geometric modeling primitives:

1. Unit quaternion normalization, conjugation, Hamilton product, vector
   rotation (sandwich product), and spherical linear interpolation (SLERP).
2. Legendre polynomial spacecraft ephemeris interpolation on normalized time
   intervals ``[-1, 1]`` (matching USGS/IAS geometric model conventions).
3. Ray-ellipsoid intersection against the WGS-84 oblate ellipsoid and spherical/
   ellipsoidal terrain relief displacement ``Delta_r = h * tan(theta_view)``.
4. First-order velocity aberration, light-travel time, and atmospheric
   refraction displacement checks for nominal Landsat LEO geometry.

Running the script directly verifies key numerical values printed to stdout
and writes the 300 DPI publication figure
``figures/fig13_geolocation_relief_displacement.png``.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np


# WGS-84 defining constants (NGA.STND.0036_1.0.0_WGS84, 2014)
WGS84_A = 6_378_137.0                      # m, semi-major axis
WGS84_INV_F = 298.257223563                # reciprocal flattening
WGS84_F = 1.0 / WGS84_INV_F                # flattening
WGS84_B = WGS84_A * (1.0 - WGS84_F)        # m, semi-minor axis
WGS84_E2 = 2.0 * WGS84_F - WGS84_F ** 2    # first eccentricity squared

# Mean spherical Earth radius and physical constants
R_EARTH_MEAN = 6_371_000.0                 # m
C_LIGHT = 299_792_458.0                    # m s^-1, exact speed of light
OMEGA_EARTH = 7.2921150e-5                 # rad s^-1, Earth sidereal rotation rate
LANDSAT_ALTITUDE_M = 705_000.0             # m, nominal WRS-2 altitude
LANDSAT_SWATH_M = 185_000.0                # m, nominal cross-track swath
LANDSAT_GSD_M = 30.0                       # m, nominal multispectral GSD
MU_EARTH = 3.986004418e14                  # m^3 s^-2


# ---------------------------------------------------------------------------
# 1. Unit Quaternion Rotation & SLERP Interpolation
# ---------------------------------------------------------------------------

def quat_normalize(q: np.ndarray) -> np.ndarray:
    """Return a unit quaternion in scalar-first ``[w, x, y, z]`` convention."""
    arr = np.asarray(q, dtype=float)
    if arr.shape != (4,):
        raise ValueError(f"Expected shape (4,), got {arr.shape}")
    norm = float(np.linalg.norm(arr))
    if norm == 0.0:
        raise ValueError("Cannot normalize zero-length quaternion")
    return arr / norm


def quat_conjugate(q: np.ndarray) -> np.ndarray:
    """Return the quaternion conjugate ``q* = [w, -x, -y, -z]``."""
    arr = np.asarray(q, dtype=float)
    return np.array([arr[0], -arr[1], -arr[2], -arr[3]], dtype=float)


def quat_multiply(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    """Compute the Hamilton product ``q1 (x) q2`` in ``[w, x, y, z]`` order."""
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array(
        [
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        ],
        dtype=float,
    )


def quat_from_axis_angle(axis: np.ndarray, angle_rad: float) -> np.ndarray:
    """Construct a unit quaternion representing rotation by ``angle_rad`` about ``axis``."""
    u = np.asarray(axis, dtype=float)
    norm = float(np.linalg.norm(u))
    if norm == 0.0:
        raise ValueError("Rotation axis must be non-zero")
    u = u / norm
    half = 0.5 * angle_rad
    return np.array([math.cos(half), *(u * math.sin(half))], dtype=float)


def quat_rotate_vector(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Rotate 3-vector ``v`` using the unit quaternion sandwich product ``q (x) (0, v) (x) q*``."""
    qn = quat_normalize(q)
    vec = np.asarray(v, dtype=float)
    if vec.shape != (3,):
        raise ValueError(f"Expected 3-vector, got shape {vec.shape}")
    pure_v = np.array([0.0, vec[0], vec[1], vec[2]], dtype=float)
    rotated = quat_multiply(quat_multiply(qn, pure_v), quat_conjugate(qn))
    return rotated[1:]


def quat_slerp(q0: np.ndarray, q1: np.ndarray, u: float) -> np.ndarray:
    """Spherical linear interpolation (SLERP) between unit quaternions for ``u`` in ``[0, 1]``."""
    a = quat_normalize(q0)
    b = quat_normalize(q1)
    dot = float(np.dot(a, b))
    # Enforce shortest-arc interpolation on the double cover S^3
    if dot < 0.0:
        b = -b
        dot = -dot
    dot = min(1.0, max(-1.0, dot))
    if dot > 0.9995:
        return quat_normalize(a + u * (b - a))
    theta = math.acos(dot)
    sin_theta = math.sin(theta)
    w0 = math.sin((1.0 - u) * theta) / sin_theta
    w1 = math.sin(u * theta) / sin_theta
    return quat_normalize(w0 * a + w1 * b)


# ---------------------------------------------------------------------------
# 2. Legendre Polynomial Ephemeris Interpolation
# ---------------------------------------------------------------------------

def fit_legendre_ephemeris(
    times_s: np.ndarray,
    positions_m: np.ndarray,
    degree: int = 8,
) -> Tuple[np.ndarray, float, float]:
    """Fit 3D spacecraft ECEF/ECI positions with Legendre polynomials on ``[-1, 1]``.

    Returns ``(coeffs, t_min, t_max)`` where ``coeffs`` has shape ``(degree + 1, 3)``.
    """
    t = np.asarray(times_s, dtype=float)
    pos = np.asarray(positions_m, dtype=float)
    if t.ndim != 1 or pos.shape != (t.size, 3):
        raise ValueError("times_s must be 1D (N,) and positions_m must be (N, 3)")
    t_min, t_max = float(t.min()), float(t.max())
    if t_max <= t_min:
        raise ValueError("times_s must span a positive interval")
    tau = 2.0 * (t - t_min) / (t_max - t_min) - 1.0
    coeffs = np.column_stack(
        [np.polynomial.legendre.legfit(tau, pos[:, axis], deg=degree) for axis in range(3)]
    )
    return coeffs, t_min, t_max


def eval_legendre_ephemeris(
    t_query_s: np.ndarray | float,
    coeffs: np.ndarray,
    t_min: float,
    t_max: float,
) -> np.ndarray:
    """Evaluate fitted 3D Legendre ephemeris polynomials at ``t_query_s``."""
    tq = np.asarray(t_query_s, dtype=float)
    scalar = tq.ndim == 0
    tau = 2.0 * (tq - t_min) / (t_max - t_min) - 1.0
    vals = [np.polynomial.legendre.legval(tau, coeffs[:, axis]) for axis in range(3)]
    out = np.stack(vals, axis=-1)
    return out.reshape(3) if scalar else out


# ---------------------------------------------------------------------------
# 3. Ray-Ellipsoid Intersection (WGS-84) & Relief Displacement
# ---------------------------------------------------------------------------

def intersect_ray_wgs84(
    origin_ecef_m: np.ndarray,
    direction_ecef: np.ndarray,
    height_offset_m: float = 0.0,
) -> Tuple[np.ndarray, float]:
    """Intersect a line-of-sight ray with the WGS-84 ellipsoid (plus constant height).

    Solves ``(x^2 + y^2)/(a+h)^2 + z^2/(b+h)^2 = 1`` for the nearest positive
    slant range ``rho`` along ``p(rho) = origin + rho * u_hat``.
    """
    r0 = np.asarray(origin_ecef_m, dtype=float)
    d = np.asarray(direction_ecef, dtype=float)
    d_norm = float(np.linalg.norm(d))
    if d_norm == 0.0:
        raise ValueError("Ray direction must be non-zero")
    u = d / d_norm

    a = WGS84_A + height_offset_m
    b = WGS84_B + height_offset_m
    inv_a2 = 1.0 / (a * a)
    inv_b2 = 1.0 / (b * b)

    A = (u[0] ** 2 + u[1] ** 2) * inv_a2 + (u[2] ** 2) * inv_b2
    B = 2.0 * ((r0[0] * u[0] + r0[1] * u[1]) * inv_a2 + (r0[2] * u[2]) * inv_b2)
    C = (r0[0] ** 2 + r0[1] ** 2) * inv_a2 + (r0[2] ** 2) * inv_b2 - 1.0

    disc = B * B - 4.0 * A * C
    if disc < 0.0:
        raise ValueError("Line-of-sight ray does not intersect the WGS-84 ellipsoid")
    sqrt_disc = math.sqrt(disc)
    rho1 = (-B - sqrt_disc) / (2.0 * A)
    rho2 = (-B + sqrt_disc) / (2.0 * A)
    candidates = [rho for rho in (rho1, rho2) if rho > 0.0]
    if not candidates:
        raise ValueError("No forward intersection along positive ray direction")
    rho = min(candidates)
    return r0 + rho * u, rho


def ecef_to_geodetic_spherical_approx(xyz_m: np.ndarray) -> Tuple[float, float, float]:
    """Convert ECEF coordinates to geodetic (lat_deg, lon_deg, h_m) using Bowring iteration."""
    x, y, z = float(xyz_m[0]), float(xyz_m[1]), float(xyz_m[2])
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    e2 = WGS84_E2
    lat = math.atan2(z, p * (1.0 - e2))
    for _ in range(8):
        sin_lat = math.sin(lat)
        N = WGS84_A / math.sqrt(1.0 - e2 * sin_lat * sin_lat)
        h = p / math.cos(lat) - N if abs(math.cos(lat)) > 1e-12 else abs(z) - WGS84_B
        lat = math.atan2(z, p * (1.0 - e2 * N / (N + h)))
    sin_lat = math.sin(lat)
    N = WGS84_A / math.sqrt(1.0 - e2 * sin_lat * sin_lat)
    h = p / math.cos(lat) - N if abs(math.cos(lat)) > 1e-12 else abs(z) - WGS84_B
    return math.degrees(lat), math.degrees(lon), h


def view_zenith_from_cross_track(
    cross_track_m: np.ndarray | float,
    altitude_m: float = LANDSAT_ALTITUDE_M,
    earth_radius_m: float = R_EARTH_MEAN,
) -> Tuple[np.ndarray, np.ndarray]:
    """Return ``(theta_off_nadir_rad, theta_view_rad)`` accounting for Earth curvature.

    ``cross_track_m`` is the ground arc distance from nadir along a spherical Earth.
    """
    s = np.asarray(cross_track_m, dtype=float)
    psi = s / earth_radius_m  # geocentric half-angle
    r_sat = earth_radius_m + altitude_m
    num = earth_radius_m * np.sin(psi)
    den = r_sat - earth_radius_m * np.cos(psi)
    theta_off = np.arctan2(num, den)
    theta_view = theta_off + psi
    return theta_off, theta_view


def relief_displacement(
    elevation_m: np.ndarray | float,
    theta_view_rad: np.ndarray | float,
) -> np.ndarray:
    """Compute local-planar topographic relief displacement ``Delta_r = h * tan(theta_view)``."""
    return np.asarray(elevation_m, dtype=float) * np.tan(np.asarray(theta_view_rad, dtype=float))


def leo_geometric_perturbations(
    altitude_m: float = LANDSAT_ALTITUDE_M,
    theta_view_deg: float = 8.3,
) -> dict[str, float]:
    """Compute order-of-magnitude velocity aberration, light-travel, and refraction shifts."""
    v_orb = math.sqrt(MU_EARTH / (R_EARTH_MEAN + altitude_m))
    aberration_rad = v_orb / C_LIGHT
    aberration_ground_m = altitude_m * aberration_rad
    light_time_s = (altitude_m / math.cos(math.radians(theta_view_deg))) / C_LIGHT
    earth_rot_shift_eq_m = OMEGA_EARTH * WGS84_A * light_time_s
    # Order-of-magnitude tropospheric bending at sea level with exponential scale height ~8.5 km
    n0_minus_1 = 2.9e-4
    scale_height_m = 8_500.0
    refraction_angle_rad = n0_minus_1 * math.tan(math.radians(theta_view_deg))
    refraction_ground_m = scale_height_m * refraction_angle_rad
    return {
        "v_orb_m_s": v_orb,
        "aberration_rad": aberration_rad,
        "aberration_ground_m": aberration_ground_m,
        "light_time_ms": light_time_s * 1e3,
        "earth_rot_shift_eq_m": earth_rot_shift_eq_m,
        "refraction_angle_arcsec": math.degrees(refraction_angle_rad) * 3600.0,
        "refraction_ground_m": refraction_ground_m,
    }


# ---------------------------------------------------------------------------
# 4. Publication Figure Generation
# ---------------------------------------------------------------------------

def plot_relief_displacement_figure(output_path: Path) -> None:
    """Create a 3-panel 300 DPI figure illustrating ray casting and relief displacement."""
    fig = plt.figure(figsize=(14.6, 5.2), dpi=300)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.16, 1.04, 1.00], wspace=0.46)

    # Color palette (colorblind-safe)
    c_blue = "#1f5a96"
    c_red = "#c0392b"
    c_gold = "#d48806"
    c_teal = "#1b7f79"
    c_slate = "#3d4852"
    c_terrain = "#7a6855"

    # --- Panel A: Exaggerated Cross-Track Ray-Casting Geometry ---
    ax1 = fig.add_subplot(gs[0, 0])
    # Draw curved WGS-84 ellipsoid segment (visually exaggerated curvature)
    R_vis = 62.0
    ang = np.linspace(-0.40, 0.40, 300)
    ex = R_vis * np.sin(ang)
    ez = R_vis * np.cos(ang) - R_vis
    ax1.fill_between(ex, ez - 4.0, ez, color="#e8eff5", zorder=0)
    ax1.plot(ex, ez, color=c_blue, lw=2.0, label="WGS-84 Ellipsoid", zorder=2)

    # Geoid undulation hint (exaggerated dashed wave)
    geoid_z = ez + 0.55 * np.sin(ang * 10.5 + 0.4) + 0.15
    ax1.plot(ex, geoid_z, color=c_teal, lw=1.2, ls="--", label="Geoid (exaggerated)", zorder=2)

    # Mountain ridge at swath edge (x > 0)
    x_peak = 12.6
    z_ellip_peak = math.sqrt(R_vis ** 2 - x_peak ** 2) - R_vis
    h_vis = 5.4
    z_peak = z_ellip_peak + h_vis
    mtn_x = np.linspace(7.8, 18.2, 160)
    mtn_base = np.sqrt(R_vis ** 2 - mtn_x ** 2) - R_vis
    mtn_prof = h_vis * np.exp(-0.5 * ((mtn_x - x_peak) / 1.85) ** 2)
    ax1.fill_between(mtn_x, mtn_base, mtn_base + mtn_prof, color=c_terrain, alpha=0.35, zorder=1)
    ax1.plot(mtn_x, mtn_base + mtn_prof, color=c_terrain, lw=1.6, zorder=3)

    # Spacecraft position
    sat_x, sat_z = 0.0, 22.0
    ax1.scatter([sat_x], [sat_z], s=110, marker="s", color=c_slate, zorder=6, label="Spacecraft (705 km)")
    ax1.plot([sat_x - 2.6, sat_x + 2.6], [sat_z, sat_z], color=c_slate, lw=2.2, zorder=5)

    # Nadir vertical
    ax1.plot([0, 0], [0, sat_z], color=c_slate, lw=1.0, ls=":", zorder=2)

    # Ray from spacecraft through mountain peak down to ellipsoid (apparent position)
    t_hit = (z_ellip_peak - sat_z) / (z_peak - sat_z)
    # Solve exact intersection with visual circle R_vis
    dx_ray = x_peak - sat_x
    dz_ray = z_peak - sat_z
    cz = sat_z + R_vis
    A = dx_ray ** 2 + dz_ray ** 2
    B = 2.0 * (sat_x * dx_ray + cz * dz_ray)
    C = sat_x ** 2 + cz ** 2 - R_vis ** 2
    t_ellip = (-B - math.sqrt(B * B - 4.0 * A * C)) / (2.0 * A)
    x_app = sat_x + t_ellip * dx_ray
    z_app = sat_z + t_ellip * dz_ray

    ax1.plot([sat_x, x_peak], [sat_z, z_peak], color=c_red, lw=2.0, zorder=4, label="Sensor LOS ray")
    ax1.plot([x_peak, x_app], [z_peak, z_app], color=c_red, lw=1.6, ls="--", zorder=4)

    # True plumb line from peak to ellipsoid
    ax1.plot([x_peak, x_peak], [z_ellip_peak, z_peak], color=c_gold, lw=1.8, zorder=5)
    ax1.scatter([x_peak], [z_peak], s=40, color=c_red, zorder=6)
    ax1.scatter([x_peak], [z_ellip_peak], s=36, color=c_gold, zorder=6)
    ax1.scatter([x_app], [z_app], s=40, facecolors="white", edgecolors=c_red, lw=1.8, zorder=6)

    # Displacement bracket below ellipsoid
    y_brk = z_app - 1.7
    ax1.annotate(
        "",
        xy=(x_app, y_brk),
        xytext=(x_peak, y_brk),
        arrowprops=dict(arrowstyle="<->", color=c_red, lw=1.5),
    )
    ax1.text(0.5 * (x_peak + x_app), y_brk - 1.5, r"$\Delta r = h \tan\theta_{\mathrm{view}}$",
             ha="center", va="top", fontsize=9.2, color=c_red, fontweight="bold")

    # Angle arcs: theta_off at spacecraft, local normal + theta_view at ridge
    ang_ray = math.degrees(math.atan2(dx_ray, -dz_ray))
    arc_off = patches.Arc((sat_x, sat_z), 11.0, 11.0, angle=0, theta1=270, theta2=270 + ang_ray,
                          color=c_slate, lw=1.3)
    ax1.add_patch(arc_off)
    ax1.text(1.7, sat_z - 7.3, r"$\theta_{\mathrm{off}}$", fontsize=9.2, color=c_slate)

    # Local ellipsoidal normal upward from peak (dashed) for clean theta_view depiction
    n_ang = math.atan2(x_peak, R_vis)
    ax1.plot([x_peak, x_peak + 5.0 * math.sin(n_ang)],
             [z_peak, z_peak + 5.0 * math.cos(n_ang)],
             color=c_slate, lw=1.0, ls=":", zorder=3)
    # Ray extension upward slightly from peak
    ray_up_deg = math.degrees(math.atan2(sat_x - x_peak, sat_z - z_peak))
    normal_deg = math.degrees(n_ang)
    arc_view = patches.Arc((x_peak, z_peak), 7.6, 7.6, angle=0,
                           theta1=90 - normal_deg, theta2=90 - ray_up_deg,
                           color=c_red, lw=1.3)
    ax1.add_patch(arc_view)
    ax1.text(x_peak - 0.9, z_peak + 4.4, r"$\theta_{\mathrm{view}}$", fontsize=9.0, color=c_red,
             ha="center", va="bottom",
             bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))

    # Labels (cleanly separated with subtle halos where near curves)
    ax1.text(x_peak - 0.75, z_ellip_peak + 0.44 * h_vis, r"$h$", fontsize=9.8,
             color="#9c6500", fontweight="bold", ha="right", va="center",
             bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
    ax1.text(x_peak + 2.6, z_peak + 0.4, "True\nridge", fontsize=8.0, color=c_slate, ha="left",
             va="center")
    ax1.text(x_app + 0.65, z_app + 0.85, "Apparent\npixel", fontsize=8.0, color=c_red, ha="left",
             va="bottom")
    ax1.text(-1.1, 1.3, "Nadir", fontsize=8.0, color=c_slate, ha="right")

    # Swath indicator
    ax1.text(-12.5, -3.5, "185 km swath\n(not to scale)", fontsize=7.7, color=c_slate,
             ha="center", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#cccccc", alpha=0.9))

    ax1.set_xlim(-20.0, 22.5)
    ax1.set_ylim(-6.2, 26.2)
    ax1.set_aspect("equal")
    ax1.axis("off")
    ax1.set_title("A. Ray-Ellipsoid Casting & Relief Shift", fontsize=10.5, fontweight="bold", pad=8)
    ax1.legend(loc="upper left", fontsize=7.2, frameon=True, framealpha=0.92, edgecolor="#d0d7de")

    # --- Panel B: Relief Displacement Across the 185 km Swath ---
    ax2 = fig.add_subplot(gs[0, 1])
    x_km = np.linspace(0.0, 92.5, 250)
    theta_off_rad, theta_view_rad = view_zenith_from_cross_track(x_km * 1000.0)
    elevations_m = [500, 1000, 2000, 3000, 4000]
    colors_b = ["#4a90d9", "#1b7f79", "#d48806", "#c0392b", "#6c3483"]

    for h_m, col in zip(elevations_m, colors_b):
        dr_m = relief_displacement(h_m, theta_view_rad)
        ax2.plot(x_km, dr_m, color=col, lw=2.0, label=f"$h = {h_m:,}$ m")

    # Highlight 3,000 m swath-edge worked example
    dr_edge_3000 = float(relief_displacement(3000.0, theta_view_rad[-1]))
    ax2.scatter([92.5], [dr_edge_3000], s=48, color="#c0392b", zorder=6)
    ax2.annotate(
        f"{dr_edge_3000:.0f} m\n({dr_edge_3000 / LANDSAT_GSD_M:.1f} px)",
        xy=(92.5, dr_edge_3000),
        xytext=(58.0, 560.0),
        fontsize=8.2,
        fontweight="bold",
        color="#c0392b",
        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#c0392b", alpha=0.92, lw=0.7),
        arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.2),
    )

    ax2.axvline(92.5, color="#888888", ls=":", lw=1.1)
    ax2.text(90.2, 18.0, "Swath edge\n(92.5 km)", ha="right", va="bottom", fontsize=7.4, color="#444444",
             bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.88))
    ax2.set_xlabel("Cross-Track Distance from Nadir (km)", fontsize=9.2)
    ax2.set_ylabel("Relief Displacement $\\Delta r$ (m)", fontsize=9.2)
    ax2.set_title("B. Displacement vs. Off-Nadir Distance", fontsize=10.5, fontweight="bold", pad=8)
    ax2.set_xlim(0.0, 96.5)
    ax2.set_ylim(0.0, 640.0)
    ax2.grid(True, alpha=0.28, ls="--")
    ax2.legend(loc="upper left", fontsize=7.8, frameon=True, framealpha=0.92, edgecolor="#d0d7de")

    # Secondary y-axis in 30 m Landsat pixels
    ax2_px = ax2.twinx()
    ax2_px.set_ylim(0.0, 640.0 / LANDSAT_GSD_M)
    ax2_px.set_ylabel("Shift in 30 m Pixels", fontsize=8.8, color="#4a5568")
    ax2_px.tick_params(axis="y", colors="#4a5568", labelsize=8.2)

    # --- Panel C: Swath-Edge Displacement vs. Elevation & Accuracy Benchmarks ---
    ax3 = fig.add_subplot(gs[0, 2])
    h_vals = np.linspace(0.0, 5000.0, 250)
    _, tv_edge_arr = view_zenith_from_cross_track(np.array([92_500.0]))
    tv_edge = float(tv_edge_arr[0])
    dr_edge_curve = relief_displacement(h_vals, tv_edge)

    ax3.plot(h_vals / 1000.0, dr_edge_curve, color=c_red, lw=2.3,
             label=f"Edge ($\\theta_{{\\mathrm{{view}}}} = {math.degrees(tv_edge):.2f}^\\circ$)")
    ax3.fill_between(h_vals / 1000.0, 0.0, dr_edge_curve, color=c_red, alpha=0.10)

    # Reference benchmark lines
    ax3.axhline(30.0, color=c_teal, ls="--", lw=1.3, label="1 OLI pixel (30 m)")
    ax3.axhline(12.0, color=c_blue, ls="-.", lw=1.3, label="L1TP Tier 1 (12 m)")
    ax3.axhline(8.0, color="#6c3483", ls=":", lw=1.5, label="C2 Post-GRI (<8 m CE90)")

    # Mark 3,000 m point
    ax3.scatter([3.0], [dr_edge_3000], s=48, color=c_red, zorder=6)
    ax3.annotate(
        f"3 km ridge:\n{dr_edge_3000:.0f} m",
        xy=(3.0, dr_edge_3000),
        xytext=(0.7, dr_edge_3000 + 85.0),
        fontsize=8.1,
        fontweight="bold",
        color=c_red,
        arrowprops=dict(arrowstyle="->", color=c_red, lw=1.2),
    )

    ax3.set_xlabel("Terrain Elevation Above Ellipsoid, $h$ (km)", fontsize=9.2)
    ax3.set_ylabel("Swath-Edge Displacement $\\Delta r$ (m)", fontsize=9.2)
    ax3.set_title("C. Swath-Edge Relief vs. Accuracy", fontsize=10.5, fontweight="bold", pad=8)
    ax3.set_xlim(0.0, 5.1)
    ax3.set_ylim(0.0, 780.0)
    ax3.grid(True, alpha=0.28, ls="--")
    ax3.legend(loc="upper left", fontsize=7.5, frameon=True, framealpha=0.92, edgecolor="#d0d7de")

    fig.suptitle(
        "Landsat WGS-84 Line-of-Sight Ray Casting and Topographic Relief Displacement (H = 705 km, 185 km Swath)",
        fontsize=11.8,
        fontweight="bold",
        y=0.99,
    )
    fig.subplots_adjust(left=0.02, right=0.97, top=0.84, bottom=0.14)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=300, facecolor="white")
    plt.close(fig)


def main() -> None:
    """Run diagnostic verification checks and generate the Chapter 13 figure."""
    repo_root = Path(__file__).resolve().parent.parent
    fig_path = repo_root / "figures" / "fig13_geolocation_relief_displacement.png"
    plot_relief_displacement_figure(fig_path)

    # Worked swath-edge calculation
    t_off, t_view = view_zenith_from_cross_track(np.array([92_500.0]))
    dr_3000 = float(relief_displacement(3000.0, t_view[0]))
    print(f"Swath edge (92.5 km) off-nadir angle : {math.degrees(float(t_off[0])):.3f} deg")
    print(f"Swath edge (92.5 km) view zenith     : {math.degrees(float(t_view[0])):.3f} deg")
    print(f"Relief displacement (h = 3,000 m)    : {dr_3000:.2f} m ({dr_3000 / LANDSAT_GSD_M:.2f} px)")

    # Ellipsoidal ray-casting cross-check at equator
    sat_pos = np.array([WGS84_A + LANDSAT_ALTITUDE_M, 0.0, 0.0])
    ang = float(t_off[0])
    ray_dir = np.array([-math.cos(ang), math.sin(ang), 0.0])
    p_ground, rho_ground = intersect_ray_wgs84(sat_pos, ray_dir, height_offset_m=0.0)
    p_mtn, rho_mtn = intersect_ray_wgs84(sat_pos, ray_dir, height_offset_m=3000.0)
    lat_g, lon_g, h_g = ecef_to_geodetic_spherical_approx(p_ground)
    lat_m, lon_m, h_m = ecef_to_geodetic_spherical_approx(p_mtn)
    ellip_arc_shift = WGS84_A * math.radians(abs(lon_g - lon_m))
    print(f"WGS-84 ray hit (h=0 m)               : lat={lat_g:.4f}, lon={lon_g:.5f}, h={h_g:.2f} m, rho={rho_ground/1e3:.3f} km")
    print(f"WGS-84 ray hit (h=3000 m)            : lat={lat_m:.4f}, lon={lon_m:.5f}, h={h_m:.2f} m, rho={rho_mtn/1e3:.3f} km")
    print(f"WGS-84 arc-length relief shift       : {ellip_arc_shift:.2f} m ({ellip_arc_shift / LANDSAT_GSD_M:.2f} px)")

    # Perturbation budget
    pert = leo_geometric_perturbations()
    print(f"Velocity aberration (v/c)            : {pert['aberration_rad']:.3e} rad -> {pert['aberration_ground_m']:.2f} m")
    print(f"Light-travel time                    : {pert['light_time_ms']:.3f} ms -> {pert['earth_rot_shift_eq_m']:.2f} m (equator rotation)")
    print(f"Atmospheric refraction (edge)        : {pert['refraction_angle_arcsec']:.2f} arcsec -> ~{pert['refraction_ground_m']:.2f} m ground shift")
    print(f"Saved figure to                      : {fig_path}")


if __name__ == "__main__":
    main()

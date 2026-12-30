"""Chapter 15 reproducible algorithms: spectral indices, Tasseled Cap, and CCDC-style harmonic break detection.

All functions operate completely offline using NumPy and Matplotlib with zero
cloud credentials or live network access. Running this script directly prints
verification diagnostics and generates:
    figures/fig15_ccdc_change_detection.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt


# ---------------------------------------------------------------------------
# Tasseled Cap Transformation (TCT) coefficient tables
# ---------------------------------------------------------------------------

# Crist (1985), Remote Sensing of Environment 17(3):301-306.
# Applied to Landsat TM/ETM+ surface reflectance factors in band order:
#   [B1 (Blue), B2 (Green), B3 (Red), B4 (NIR), B5 (SWIR1), B7 (SWIR2)]
TCT_TM_CRIST1985: dict[str, np.ndarray] = {
    "brightness": np.array([0.2043, 0.4158, 0.5524, 0.5741, 0.3124, 0.2303], dtype=float),
    "greenness": np.array([-0.1603, -0.2819, -0.4934, 0.7940, -0.0002, -0.1446], dtype=float),
    "wetness": np.array([0.0315, 0.2021, 0.3102, 0.1594, -0.6806, -0.6109], dtype=float),
}

# Baig et al. (2014), Remote Sensing Letters 5(5):423-431.
# Applied to Landsat 8 OLI at-satellite (TOA) reflectance in band order:
#   [B2 (Blue), B3 (Green), B4 (Red), B5 (NIR), B6 (SWIR1), B7 (SWIR2)]
TCT_OLI_BAIG2014: dict[str, np.ndarray] = {
    "brightness": np.array([0.3029, 0.2786, 0.4733, 0.5599, 0.5080, 0.1872], dtype=float),
    "greenness": np.array([-0.2941, -0.2430, -0.5424, 0.7276, 0.0713, -0.1608], dtype=float),
    "wetness": np.array([0.1511, 0.1973, 0.3283, 0.3407, -0.7117, -0.4559], dtype=float),
}


# ---------------------------------------------------------------------------
# Vectorized Spectral Indices
# ---------------------------------------------------------------------------


def _normalized_difference(band_a: np.ndarray, band_b: np.ndarray) -> np.ndarray:
    """Compute (band_a - band_b) / (band_a + band_b) safely with NaN on zero denominator."""
    a = np.asarray(band_a, dtype=float)
    b = np.asarray(band_b, dtype=float)
    denom = a + b
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(np.abs(denom) > 1e-12, (a - b) / denom, np.nan)
    return out


def ndvi(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    """Normalized Difference Vegetation Index (Rouse et al., 1974)."""
    return _normalized_difference(nir, red)


def evi(
    nir: np.ndarray,
    red: np.ndarray,
    blue: np.ndarray,
    g_gain: float = 2.5,
    c1: float = 6.0,
    c2: float = 7.5,
    l_canopy: float = 1.0,
) -> np.ndarray:
    """Enhanced Vegetation Index (Huete et al., 2002)."""
    n = np.asarray(nir, dtype=float)
    r = np.asarray(red, dtype=float)
    b = np.asarray(blue, dtype=float)
    denom = n + c1 * r - c2 * b + l_canopy
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(np.abs(denom) > 1e-12, g_gain * (n - r) / denom, np.nan)
    return out


def savi(nir: np.ndarray, red: np.ndarray, l_soil: float = 0.5) -> np.ndarray:
    """Soil-Adjusted Vegetation Index (Huete, 1988)."""
    n = np.asarray(nir, dtype=float)
    r = np.asarray(red, dtype=float)
    denom = n + r + l_soil
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(np.abs(denom) > 1e-12, (1.0 + l_soil) * (n - r) / denom, np.nan)
    return out


def ndwi(green: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Open-water Normalized Difference Water Index (McFeeters, 1996)."""
    return _normalized_difference(green, nir)


def mndwi(green: np.ndarray, swir1: np.ndarray) -> np.ndarray:
    """Modified Normalized Difference Water Index (Xu, 2006)."""
    return _normalized_difference(green, swir1)


def nbr(nir: np.ndarray, swir2: np.ndarray) -> np.ndarray:
    """Normalized Burn Ratio (Key & Benson, 2006)."""
    return _normalized_difference(nir, swir2)


def ndsi(green: np.ndarray, swir1: np.ndarray) -> np.ndarray:
    """Normalized Difference Snow Index (Hall et al., 1995)."""
    return _normalized_difference(green, swir1)


# ---------------------------------------------------------------------------
# Tasseled Cap Transformations
# ---------------------------------------------------------------------------


def tasseled_cap_tm(bands_b1_to_b7: np.ndarray) -> dict[str, np.ndarray]:
    """Compute Crist (1985) reflectance-factor Tasseled Cap for Landsat TM/ETM+.

    Parameters
    ----------
    bands_b1_to_b7:
        Array with leading axis of length 6 ordered [B1, B2, B3, B4, B5, B7].
    """
    stack = np.asarray(bands_b1_to_b7, dtype=float)
    if stack.shape[0] != 6:
        raise ValueError(f"Expected 6 bands along axis 0, got shape {stack.shape}")
    return {
        name: np.tensordot(coeffs, stack, axes=([0], [0]))
        for name, coeffs in TCT_TM_CRIST1985.items()
    }


def tasseled_cap_oli(bands_b2_to_b7: np.ndarray) -> dict[str, np.ndarray]:
    """Compute Baig et al. (2014) TOA-reflectance Tasseled Cap for Landsat 8 OLI.

    Parameters
    ----------
    bands_b2_to_b7:
        Array with leading axis of length 6 ordered [B2, B3, B4, B5, B6, B7].
    """
    stack = np.asarray(bands_b2_to_b7, dtype=float)
    if stack.shape[0] != 6:
        raise ValueError(f"Expected 6 bands along axis 0, got shape {stack.shape}")
    return {
        name: np.tensordot(coeffs, stack, axes=([0], [0]))
        for name, coeffs in TCT_OLI_BAIG2014.items()
    }


# ---------------------------------------------------------------------------
# Simplified CCDC-Style Harmonic Regression & Change-Break Detector
# ---------------------------------------------------------------------------


def _harmonic_design_matrix(t_years: np.ndarray, n_harmonics: int = 2) -> np.ndarray:
    """Build OLS design matrix [1, t, cos(2pi*k*t), sin(2pi*k*t)...] for time in decimal years."""
    t = np.asarray(t_years, dtype=float)
    cols = [np.ones_like(t), t]
    omega = 2.0 * np.pi
    for k in range(1, n_harmonics + 1):
        cols.append(np.cos(k * omega * t))
        cols.append(np.sin(k * omega * t))
    return np.column_stack(cols)


def fit_harmonic_model(
    t_years: np.ndarray,
    values: np.ndarray,
    n_harmonics: int = 2,
) -> dict[str, np.ndarray | float | int]:
    """Fit a CCDC-style harmonic linear regression model via ordinary least squares.

    Model:
        y(t) = c0 + c1 * t + sum_{k=1..K} [a_k cos(2*pi*k*t) + b_k sin(2*pi*k*t)]
    """
    t = np.asarray(t_years, dtype=float)
    y = np.asarray(values, dtype=float)
    if t.shape != y.shape:
        raise ValueError(f"t_years shape {t.shape} must match values shape {y.shape}")
    if t.size < (2 + 2 * n_harmonics):
        raise ValueError("Not enough observations to fit requested harmonic order.")

    x_mat = _harmonic_design_matrix(t, n_harmonics=n_harmonics)
    coeffs, _, _, _ = np.linalg.lstsq(x_mat, y, rcond=None)
    y_hat = x_mat @ coeffs
    residuals = y - y_hat
    rmse = float(np.sqrt(np.mean(residuals**2)))
    return {
        "coeffs": coeffs,
        "y_hat": y_hat,
        "residuals": residuals,
        "rmse": rmse,
        "n_harmonics": n_harmonics,
    }


def predict_harmonic_model(
    t_years: np.ndarray,
    model: dict[str, np.ndarray | float | int],
) -> np.ndarray:
    """Evaluate a fitted harmonic model at arbitrary decimal-year timestamps."""
    x_mat = _harmonic_design_matrix(t_years, n_harmonics=int(model["n_harmonics"]))
    return x_mat @ np.asarray(model["coeffs"], dtype=float)


def detect_change_break(
    t_years: np.ndarray,
    values: np.ndarray,
    init_count: int = 36,
    n_harmonics: int = 2,
    threshold_sigma: float = 3.0,
    consecutive: int = 3,
    min_rmse: float = 0.02,
) -> dict[str, object]:
    """Detect a persistent disturbance break using sequential harmonic residuals.

    Follows the core logic of Zhu & Woodcock (2014): initialize a harmonic model
    on stable clear-sky observations, predict forward, and trigger a change break
    when `consecutive` sequential observations exceed `threshold_sigma * sigma`.
    """
    t = np.asarray(t_years, dtype=float)
    y = np.asarray(values, dtype=float)
    if t.size <= init_count + consecutive:
        raise ValueError("Time series too short for initialization and monitoring.")

    pre_model = fit_harmonic_model(t[:init_count], y[:init_count], n_harmonics=n_harmonics)
    sigma = max(float(pre_model["rmse"]), min_rmse)
    preds_all = predict_harmonic_model(t, pre_model)
    resid_all = y - preds_all

    break_idx: int | None = None
    streak = 0
    flag_indices: list[int] = []
    for idx in range(init_count, t.size):
        if abs(resid_all[idx]) > threshold_sigma * sigma:
            streak += 1
            flag_indices.append(idx)
            if streak >= consecutive:
                break_idx = idx - consecutive + 1
                break
        else:
            streak = 0
            flag_indices.clear()

    post_model = None
    if break_idx is not None and (t.size - break_idx) >= (2 + 2 * n_harmonics + 4):
        post_model = fit_harmonic_model(t[break_idx:], y[break_idx:], n_harmonics=n_harmonics)

    return {
        "break_index": break_idx,
        "break_year": float(t[break_idx]) if break_idx is not None else None,
        "sigma": sigma,
        "threshold": threshold_sigma * sigma,
        "pre_model": pre_model,
        "post_model": post_model,
        "predicted_pre": preds_all,
        "residuals_pre": resid_all,
        "flagged_indices": np.array(flag_indices, dtype=int),
    }


def make_synthetic_forest_ndvi(seed: int = 42) -> tuple[np.ndarray, np.ndarray, float]:
    """Generate a reproducible 10-year clear-sky Landsat-like NDVI trajectory with a wildfire/harvest break."""
    rng = np.random.default_rng(seed)
    # Irregular ~16-day clear-sky sampling (~15 clear scenes/year)
    t_regular = np.arange(2016.0, 2026.0, 16.0 / 365.25)
    keep = rng.random(t_regular.size) < 0.72
    t = t_regular[keep]
    true_break = 2021.55

    omega = 2.0 * np.pi
    ndvi_vals = np.empty_like(t)
    pre = t < true_break
    post = ~pre

    # Mature temperate deciduous forest: high mean NDVI, strong seasonal cycle
    ndvi_vals[pre] = (
        0.70
        + 0.14 * np.cos(omega * (t[pre] - 0.52))
        - 0.03 * np.sin(2.0 * omega * (t[pre] - 0.52))
    )
    # Disturbance drops canopy greenness sharply, followed by gradual shrub/sapling regrowth
    dt = t[post] - true_break
    ndvi_vals[post] = (
        0.27
        + 0.048 * dt
        + 0.08 * np.cos(omega * (t[post] - 0.52))
    )

    ndvi_vals += rng.normal(0.0, 0.024, size=t.size)
    ndvi_vals = np.clip(ndvi_vals, 0.05, 0.96)
    return t, ndvi_vals, true_break


def generate_ccdc_figure(output_path: Path) -> dict[str, object]:
    """Create a 300-DPI two-panel figure illustrating CCDC harmonic break detection."""
    t, ndvi_vals, true_break = make_synthetic_forest_ndvi(seed=42)
    result = detect_change_break(
        t,
        ndvi_vals,
        init_count=55,
        n_harmonics=2,
        threshold_sigma=3.0,
        consecutive=3,
    )
    break_year = float(result["break_year"])
    sigma = float(result["sigma"])
    thresh = float(result["threshold"])
    break_idx = int(result["break_index"])

    t_dense_pre = np.linspace(t[0], break_year, 400)
    t_dense_ext = np.linspace(break_year, t[-1], 300)
    y_dense_pre = predict_harmonic_model(t_dense_pre, result["pre_model"])
    y_dense_ext = predict_harmonic_model(t_dense_ext, result["pre_model"])
    y_dense_post = predict_harmonic_model(t_dense_ext, result["post_model"])

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    fig, (ax1, ax2) = plt.subplots(
        2,
        1,
        figsize=(10.2, 6.8),
        sharex=True,
        gridspec_kw={"height_ratios": [1.55, 1.0], "hspace": 0.28},
    )

    # Panel A: Observations and harmonic segments
    ax1.fill_between(
        t_dense_ext,
        y_dense_ext - thresh,
        y_dense_ext + thresh,
        color="#3B82F6",
        alpha=0.12,
        label=r"Pre-break $\pm 3\sigma$ envelope",
    )
    ax1.scatter(
        t[:break_idx],
        ndvi_vals[:break_idx],
        s=24,
        color="#1E3A8A",
        alpha=0.85,
        zorder=4,
        label="Clear-sky NDVI (pre-break)",
    )
    ax1.scatter(
        t[break_idx:],
        ndvi_vals[break_idx:],
        s=24,
        color="#B45309",
        alpha=0.85,
        zorder=4,
        label="Clear-sky NDVI (post-break)",
    )
    ax1.plot(t_dense_pre, y_dense_pre, color="#2563EB", lw=2.2, label="Segment 1 harmonic fit")
    ax1.plot(
        t_dense_ext,
        y_dense_ext,
        color="#2563EB",
        lw=1.4,
        ls="--",
        alpha=0.75,
        label="Segment 1 extrapolation",
    )
    ax1.plot(t_dense_ext, y_dense_post, color="#DC2626", lw=2.2, label="Segment 2 recovery fit")
    ax1.axvline(true_break, color="#374151", lw=1.2, ls=":", zorder=2)
    ax1.axvline(break_year, color="#DC2626", lw=1.5, ls="-.", zorder=3)

    ax1.annotate(
        f"Disturbance\n({true_break:.2f})",
        xy=(true_break, 0.87),
        xytext=(true_break - 1.15, 0.89),
        fontsize=8.8,
        color="#374151",
        ha="right",
        va="center",
        arrowprops={"arrowstyle": "->", "color": "#4B5563", "lw": 1.0},
    )
    ax1.annotate(
        f"Detected break\n({break_year:.2f})",
        xy=(break_year, 0.30),
        xytext=(break_year + 0.70, 0.14),
        fontsize=8.8,
        color="#991B1B",
        ha="left",
        va="center",
        arrowprops={"arrowstyle": "->", "color": "#DC2626", "lw": 1.1},
    )
    ax1.set_ylim(0.05, 1.02)
    ax1.set_ylabel("NDVI (unitless)")
    ax1.set_title("(A) Synthetic Landsat Forest NDVI Time Series and Harmonic Segments")
    ax1.grid(True, alpha=0.25, ls="--")
    ax1.legend(loc="lower left", ncol=2, fontsize=8.3, frameon=True, facecolor="white", framealpha=0.92)

    # Panel B: Residuals relative to Segment 1 model
    resid = np.asarray(result["residuals_pre"], dtype=float)
    ax2.axhspan(-thresh, thresh, color="#3B82F6", alpha=0.10, label=rf"Stability band ($\pm 3\sigma = \pm {thresh:.3f}$)")
    ax2.axhline(0.0, color="#2563EB", lw=1.1, ls="-")
    ax2.axhline(thresh, color="#DC2626", lw=1.0, ls="--")
    ax2.axhline(-thresh, color="#DC2626", lw=1.0, ls="--")

    ax2.vlines(t[:break_idx], 0.0, resid[:break_idx], color="#64748B", lw=0.9, alpha=0.65)
    ax2.vlines(t[break_idx:], 0.0, resid[break_idx:], color="#DC2626", lw=0.9, alpha=0.70)
    ax2.scatter(t[:break_idx], resid[:break_idx], s=18, color="#1E3A8A", zorder=4)
    ax2.scatter(t[break_idx:], resid[break_idx:], s=18, color="#DC2626", zorder=4)

    flag_idx = np.asarray(result["flagged_indices"], dtype=int)
    if flag_idx.size >= 3:
        ax2.scatter(
            t[flag_idx[:3]],
            resid[flag_idx[:3]],
            s=58,
            facecolors="none",
            edgecolors="#111827",
            linewidths=1.4,
            zorder=5,
            label="3 consecutive trigger obs.",
        )

    ax2.axvline(break_year, color="#DC2626", lw=1.5, ls="-.", zorder=3)
    ax2.set_ylabel("Residual (obs − pred)")
    ax2.set_xlabel("Observation Year (decimal)")
    ax2.set_title(rf"(B) Sequential Prediction Residuals vs. Segment 1 (RMSE $\sigma = {sigma:.3f}$)")
    ax2.set_ylim(-0.62, 0.22)
    ax2.grid(True, alpha=0.25, ls="--")
    ax2.legend(loc="lower left", fontsize=8.3, frameon=True, facecolor="white", framealpha=0.92)

    fig.suptitle(
        "CCDC-Style Harmonic Regression Change Detection (Offline Synthetic Demonstration)",
        fontsize=12.8,
        fontweight="bold",
        y=0.975,
    )
    fig.subplots_adjust(left=0.085, right=0.97, top=0.89, bottom=0.09)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    return result


def main() -> None:
    """Run offline self-check and generate Figure 15.1."""
    repo_root = Path(__file__).resolve().parent.parent
    fig_path = repo_root / "figures" / "fig15_ccdc_change_detection.png"

    # Quick sanity print of sample vegetated pixel spectra (OLI TOA-like)
    oli_veg = np.array([0.08, 0.07, 0.04, 0.42, 0.18, 0.08])  # B2..B7
    tct_vals = tasseled_cap_oli(oli_veg)
    print(f"Sample vegetation NDVI: {ndvi(oli_veg[3], oli_veg[2]):.4f}")
    print(f"Sample vegetation EVI:  {evi(oli_veg[3], oli_veg[2], oli_veg[0]):.4f}")
    print(f"Sample vegetation NBR:  {nbr(oli_veg[3], oli_veg[5]):.4f}")
    print(
        "Sample OLI TCT (B, G, W): "
        f"({tct_vals['brightness']:.4f}, {tct_vals['greenness']:.4f}, {tct_vals['wetness']:.4f})"
    )

    result = generate_ccdc_figure(fig_path)
    print(
        f"Detected change break at year {result['break_year']:.3f} "
        f"(sigma={result['sigma']:.4f}, threshold={result['threshold']:.4f})"
    )
    print(f"Saved figure to {fig_path}")


if __name__ == "__main__":
    main()

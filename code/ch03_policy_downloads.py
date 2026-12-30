#!/usr/bin/env python3
"""Generate Figure 3.1: Landsat Scene Pricing Eras, Verified Annual Distribution
Anchors, and Cumulative Free-Archive Download Milestones (1972-2023).

All plotted values are strictly anchored to published USGS and peer-reviewed
primary sources; no intermediate annual series are interpolated or fabricated.
Output: figures/fig03_scene_downloads_policy.png (300 DPI).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
import datetime as dt  # noqa: E402


@dataclass(frozen=True)
class PriceRegime:
    """Verified nominal USGS/NOAA/EOSAT scene price regime."""

    start_year: float
    end_year: float
    nominal_usd: float
    label: str
    source: str


@dataclass(frozen=True)
class AnnualAnchor:
    """Verified annual scene distribution anchor point from primary sources."""

    year: int
    scenes: int
    annotation: str
    source: str


@dataclass(frozen=True)
class CumulativeMilestone:
    """Verified cumulative free-download milestone date and count (USGS EROS)."""

    date: dt.date
    cumulative_scenes: int
    label: str
    source: str


def get_policy_price_eras() -> list[PriceRegime]:
    """Return verified nominal scene price eras across Landsat policy regimes."""
    return [
        PriceRegime(
            1972.5,
            1978.9,
            20.0,
            "1972-1978: $20 (MSS film/early product)",
            "USGS (2023)",
        ),
        PriceRegime(
            1979.0,
            1980.9,
            200.0,
            "1979-1980: $200 (MSS digital CCT)",
            "USGS (2018); CRS R46560",
        ),
        PriceRegime(
            1981.0,
            1982.9,
            650.0,
            "1981-1982: ~$650 (OMB 300% MSS price hike)",
            "USGS (2018); CRS R46560",
        ),
        PriceRegime(
            1983.0,
            1984.4,
            3300.0,
            "1983-1984: NOAA TM escalation toward $4,400",
            "Williamson (1997); CRS R46560",
        ),
        PriceRegime(
            1984.4,
            1985.7,
            4400.0,
            "1984-1985: up to $4,400 (NOAA TM ceiling)",
            "Williamson (1997); CRS R46560",
        ),
        PriceRegime(
            1985.75,
            1998.9,
            4000.0,
            "1985-1998: $3,300-$4,400 (EOSAT TM; $4,000 in 1995)",
            "USGS (2018, 2020); CRS R46560",
        ),
        PriceRegime(
            1999.0,
            2008.75,
            600.0,
            "1999-Sep 2008: $600 (USGS COFUR, ETM+)",
            "Wulder et al. (2012); USGS",
        ),
        PriceRegime(
            2008.75,
            2026.5,
            0.0,
            "Oct 2008-present: $0 (Free & Open Archive)",
            "Woodcock et al. (2008); USGS (2020)",
        ),
    ]


def get_verified_annual_anchors() -> list[AnnualAnchor]:
    """Return explicitly published annual distribution anchor points."""
    return [
        AnnualAnchor(
            year=1976,
            scenes=250_000,
            annotation="1976: ~250,000\n($20 MSS peak)",
            source="USGS (2023)",
        ),
        AnnualAnchor(
            year=2001,
            scenes=25_000,
            annotation="2001: ~25,000 total\n(19k ETM+; ~53 ETM+/day)",
            source="USGS (2018, 2020); Wulder et al. (2012)",
        ),
        AnnualAnchor(
            year=2008,
            scenes=86_000,
            annotation="FY 2008: >86,000\n(initial free rollout)",
            source="USGS (2023)",
        ),
        AnnualAnchor(
            year=2011,
            scenes=2_918_826,
            annotation="2011: 2.92M\n(EROS direct)",
            source="Straub et al. (2019), Table 4",
        ),
        AnnualAnchor(
            year=2017,
            scenes=18_112_632,
            annotation="2017: 18.11M\n(22.12M w/ cloud)",
            source="Straub et al. (2019), Table 4",
        ),
        AnnualAnchor(
            year=2023,
            scenes=65_650_000,
            annotation="2023: 65.65M\n(scene-equivs.)",
            source="Loomis et al. (2024)",
        ),
    ]


def get_verified_cumulative_milestones() -> list[CumulativeMilestone]:
    """Return explicitly dated USGS cumulative free-download milestones."""
    return [
        CumulativeMilestone(
            date=dt.date(2008, 10, 1),
            cumulative_scenes=0,
            label="Oct 1, 2008\nOpen archive launch (0)",
            source="USGS (2020)",
        ),
        CumulativeMilestone(
            date=dt.date(2009, 8, 1),
            cumulative_scenes=1_000_000,
            label="Aug 2009\n1M scenes",
            source="USGS (2020, 2023)",
        ),
        CumulativeMilestone(
            date=dt.date(2010, 8, 1),
            cumulative_scenes=3_000_000,
            label="Aug 2010\n3M scenes",
            source="USGS (2020)",
        ),
        CumulativeMilestone(
            date=dt.date(2011, 8, 1),
            cumulative_scenes=6_000_000,
            label="Aug 2011\n6M scenes",
            source="USGS (2020)",
        ),
        CumulativeMilestone(
            date=dt.date(2020, 3, 9),
            cumulative_scenes=100_000_000,
            label="Mar 9, 2020\n100M scenes\n(1 every 3.6 s)",
            source="USGS (2020)",
        ),
        CumulativeMilestone(
            date=dt.date(2023, 4, 21),
            cumulative_scenes=160_000_000,
            label="Apr 21, 2023\n>160M Level-1 scenes\n(cloud transition)",
            source="USGS (2023)",
        ),
    ]


def _fmt_millions(x: float, _pos: int) -> str:
    if x >= 1_000_000:
        val = x / 1_000_000.0
        return f"{val:.0f}M" if val >= 1 else f"{val:.1f}M"
    if x >= 1_000:
        return f"{x / 1_000:.0f}k"
    return f"{x:.0f}"


def generate_policy_figure(output_path: Path) -> Path:
    """Create the two-panel policy, pricing, and download milestones figure."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 11,
            "axes.labelsize": 9.5,
            "axes.spines.top": False,
        }
    )

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(10.5, 8.2), gridspec_kw={"height_ratios": [1.15, 1.0]}
    )
    fig.subplots_adjust(hspace=0.40, top=0.91, bottom=0.09, left=0.10, right=0.89)

    # --- Panel A: Nominal Scene Price Eras & Verified Annual Distribution Anchors ---
    eras = get_policy_price_eras()
    anchors = get_verified_annual_anchors()

    # Background policy shading
    ax1.axvspan(1972.0, 1984.54, color="#eef4f8", alpha=0.8, zorder=0)
    ax1.axvspan(1984.54, 1992.82, color="#fdecea", alpha=0.85, zorder=0)
    ax1.axvspan(1992.82, 2008.75, color="#fef7e6", alpha=0.8, zorder=0)
    ax1.axvspan(2008.75, 2026.5, color="#eaf7ee", alpha=0.8, zorder=0)

    # Step line for nominal scene price
    xs: list[float] = []
    ys: list[float] = []
    for era in eras:
        xs.extend([era.start_year, era.end_year])
        ys.extend([era.nominal_usd, era.nominal_usd])

    ax1.plot(
        xs,
        ys,
        color="#b22222",
        linewidth=2.4,
        label="Representative nominal scene price (USD)",
        zorder=3,
    )
    # Highlight EOSAT commercial uncertainty band ($3,300-$4,400)
    ax1.fill_between(
        [1985.75, 1998.9],
        [3300, 3300],
        [4400, 4400],
        color="#b22222",
        alpha=0.14,
        label="EOSAT TM price band (USD 3,300–4,400)",
        zorder=2,
    )

    ax1.set_xlim(1972, 2026.5)
    ax1.set_ylim(-400, 5600)
    ax1.set_ylabel("Nominal Scene Price (USD)", color="#8b1a1a", fontweight="bold")
    ax1.tick_params(axis="y", colors="#8b1a1a")
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}" if v >= 0 else ""))
    ax1.grid(axis="y", linestyle=":", alpha=0.4)

    # Policy milestone vertical lines on Panel A (staggered y heights & alignment to avoid overlap)
    policy_lines = [
        (1979.88, "PD-54\n(Nov 1979)", 5420, "right", -0.25),
        (1984.54, "P.L. 98-365\n(Jul 1984)", 5420, "left", 0.25),
        (1989.41, "Space Council\nrescue (1989)", 4920, "left", 0.25),
        (1992.82, "P.L. 102-555\n(Oct 1992)", 5420, "left", 0.25),
        (2005.98, "OSTP Free-Flyer\n(Dec 2005)", 5420, "right", -0.25),
        (2008.75, "Free & Open\n(Oct 2008)", 5420, "left", 0.25),
    ]
    for yr, lbl, y_pos, ha, dx in policy_lines:
        ax1.axvline(yr, color="#555555", linestyle="--", linewidth=0.9, alpha=0.75, zorder=1)
        ax1.text(
            yr + dx,
            y_pos,
            lbl,
            fontsize=7.1,
            color="#333333",
            va="top",
            ha=ha,
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.8),
        )

    # Right axis: Verified annual distribution anchor points (log scale, discrete markers)
    ax1_r = ax1.twinx()
    ax1_r.spines["top"].set_visible(False)
    anchor_years = [a.year for a in anchors]
    anchor_counts = [a.scenes for a in anchors]
    ax1_r.scatter(
        anchor_years,
        anchor_counts,
        s=68,
        color="#0b5394",
        edgecolor="white",
        linewidth=1.1,
        zorder=5,
        label="Verified annual distribution anchor",
    )
    ax1_r.set_yscale("log")
    ax1_r.set_ylim(5_000, 350_000_000)
    ax1_r.set_ylabel("Verified Annual Scenes Distributed (log scale)", color="#0b5394", fontweight="bold")
    ax1_r.tick_params(axis="y", colors="#0b5394")
    ax1_r.yaxis.set_major_formatter(FuncFormatter(_fmt_millions))

    # Label offsets for annual anchors so none overlap
    offsets = {
        1976: (0, -32),
        2001: (-5, -24),
        2008: (-44, 18),
        2011: (-8, -32),
        2017: (-42, -32),
        2023: (-6, -34),
    }
    for a in anchors:
        dx, dy = offsets[a.year]
        ax1_r.annotate(
            a.annotation,
            xy=(a.year, a.scenes),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7.3,
            color="#073763",
            fontweight="bold",
            ha="center",
            arrowprops=dict(arrowstyle="-", color="#0b5394", lw=0.8, alpha=0.7),
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#0b5394", lw=0.5, alpha=0.92),
            zorder=6,
        )

    ax1.set_title(
        "A. Landsat Scene Pricing Eras vs. Verified Annual Distribution Anchors (1972–2026)",
        fontweight="bold",
        loc="left",
        pad=8,
    )
    # Combined legend in Panel A
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(
        h1 + h2,
        l1 + l2,
        loc="upper left",
        bbox_to_anchor=(0.01, 0.77),
        fontsize=7.5,
        framealpha=0.93,
    )

    # --- Panel B: Cumulative Free Downloads Milestone Timeline (2008-2023) ---
    milestones = get_verified_cumulative_milestones()
    m_dates = [m.date for m in milestones]
    m_vals = [m.cumulative_scenes / 1_000_000.0 for m in milestones]

    ax2.plot(
        m_dates,
        m_vals,
        linestyle="--",
        color="#2e7d32",
        linewidth=1.5,
        alpha=0.7,
        zorder=2,
        label="Visual connector between discrete USGS milestone reports",
    )
    ax2.scatter(
        m_dates,
        m_vals,
        s=75,
        color="#1b5e20",
        edgecolor="white",
        linewidth=1.2,
        zorder=4,
        label="Verified USGS EROS cumulative download milestone",
    )

    # Highlight 2020 Collection 2 cloud transition in empty lower-right space
    ax2.axvline(dt.date(2020, 12, 1), color="#6a1b9a", linestyle=":", linewidth=1.3, zorder=1)
    ax2.text(
        dt.date(2021, 1, 15),
        34,
        "Collection 2\ncloud access\n(late 2020)",
        fontsize=7.5,
        color="#4a148c",
        ha="left",
        va="center",
        bbox=dict(boxstyle="round,pad=0.2", facecolor="#f3e5f5", edgecolor="#6a1b9a", lw=0.5),
    )

    # Non-crossing radial fan layout for all 6 milestones
    m_offsets = [
        (0, 108, "left"),     # Oct 2008 (0) - highest on left
        (28, 76, "left"),     # Aug 2009 (1M)
        (54, 48, "left"),     # Aug 2010 (3M)
        (80, 20, "left"),     # Aug 2011 (6M)
        (-16, 14, "right"),   # Mar 9, 2020 (100M)
        (-10, -34, "right"),  # Apr 21, 2023 (>160M)
    ]
    for m, (dx, dy, ha) in zip(milestones, m_offsets):
        ax2.annotate(
            m.label,
            xy=(m.date, m.cumulative_scenes / 1_000_000.0),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7.5,
            color="#1b5e20",
            fontweight="bold",
            ha=ha,
            arrowprops=dict(arrowstyle="-", color="#2e7d32", lw=0.8),
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#2e7d32", lw=0.5, alpha=0.94),
            zorder=5,
        )

    ax2.set_xlim(dt.date(2008, 1, 1), dt.date(2024, 9, 1))
    ax2.set_ylim(-12, 185)
    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_ylabel("Cumulative Free Scenes (Millions)", color="#1b5e20", fontweight="bold")
    ax2.set_xlabel("Calendar Year", fontweight="bold")
    ax2.grid(True, linestyle=":", alpha=0.45)
    ax2.set_title(
        "B. Verified Cumulative Free Landsat Downloads from USGS EROS (Oct 2008–Apr 2023)",
        fontweight="bold",
        loc="left",
        pad=8,
    )
    ax2.legend(loc="upper left", fontsize=7.8, framealpha=0.92)

    fig.suptitle(
        "Landsat Data Policy, Scene Pricing, and Open-Archive Adoption",
        fontsize=13,
        fontweight="bold",
        y=0.975,
    )
    fig.text(
        0.10,
        0.015,
        "Sources: USGS EROS (2018, 2020, 2023); Woodcock et al. (2008); Wulder et al. (2012); "
        "Straub et al. (2019); Loomis et al. (2024); CRS R46560.\n"
        "Note: Plotted points show only explicitly published anchor counts and dated milestones (no intermediate interpolation).",
        fontsize=7.3,
        color="#444444",
    )

    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    return output_path


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    out = repo_root / "figures" / "fig03_scene_downloads_policy.png"
    generated = generate_policy_figure(out)
    print(f"Generated {generated} ({generated.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

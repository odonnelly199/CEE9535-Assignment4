
"""
CEE 9535 Assignment 4

Comparison of Daymet V4 R1 and ECCC daily precipitation
at London International Airport.

Requested period: 1980-2002.
Analysis restricted to eligible common years.

Run offline using:
    python src/analysis.py

Statistical functions adapted from the instructor's
Assignment 4 starter repository.
"""

from pathlib import Path
import json
import hashlib

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from a4_compare import (
    bias_table,
    bootstrap_bias_by_year,
    gumbel_quantile,
    mann_kendall
)


# =============================================================================
# CONFIGURATION
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data" / "raw"
FIG = ROOT / "figures"
RES = ROOT / "results"

DAYMET_FILE = RAW / "daymet_43.033_-81.151_1980_2002.csv"
ECCC_FILE = RAW / "eccc_daily_6144475_1980_2002.csv"

START = "1980-01-01"
END = "2002-12-31"

COMPLETENESS_THRESHOLD = 0.90

SEED = 9535
N_BOOTSTRAP = 2000
RETURN_PERIOD = 10

OBS_COLOR = "steelblue"
GRID_COLOR = "darkorange"


# =============================================================================
# VERIFY RAW DATA CHECKSUMS
# =============================================================================

def verify_checksums():

    with open(RAW / "REQUESTS.jsonl", "r") as f:
        records = [json.loads(line) for line in f]

    for path in [DAYMET_FILE, ECCC_FILE]:

        matches = [
            r for r in records
            if r["file"] == path.name
        ]

        assert matches, f"No recorded checksum: {path.name}"

        expected = matches[-1]["sha256"]
        actual = hashlib.sha256(path.read_bytes()).hexdigest()

        assert actual == expected, (
            f"Checksum mismatch: {path.name}"
        )

        print(f"Checksum verified: {path.name}")


# =============================================================================
# READ AND PREPARE DAYMET
# =============================================================================

def prepare_daymet():

    with open(DAYMET_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    header_row = next(
        i for i, line in enumerate(lines)
        if line.startswith("year,")
    )

    daymet = pd.read_csv(
        DAYMET_FILE,
        skiprows=header_row
    )

    # Verify units and expected record count
    assert "prcp (mm/day)" in daymet.columns
    assert len(daymet) == 23 * 365

    # Daymet includes February 29 but omits
    # December 31 in leap years.
    daymet["date"] = (
        pd.to_datetime(daymet["year"].astype(str) + "-01-01")
        + pd.to_timedelta(daymet["yday"] - 1, unit="D")
    )

    daymet = daymet.rename(
        columns={"prcp (mm/day)": "daymet"}
    )

    daymet = daymet[["date", "daymet"]]

    daymet = daymet.sort_values("date").reset_index(drop=True)

    assert not daymet["date"].duplicated().any()
    assert np.isfinite(daymet["daymet"]).all()
    assert (daymet["daymet"] >= 0).all()

    return daymet


# =============================================================================
# READ AND PREPARE ECCC
# =============================================================================

def prepare_eccc():

    eccc = pd.read_csv(ECCC_FILE)

    assert len(eccc) == len(
        pd.date_range(START, END, freq="D")
    )

    eccc["date"] = pd.to_datetime(
        eccc["LOCAL_DATE"]
    ).dt.normalize()

    eccc = eccc.rename(columns={
        "TOTAL_PRECIPITATION": "observed",
        "TOTAL_PRECIPITATION_FLAG": "flag"
    })

    eccc["flag"] = (
        eccc["flag"]
        .fillna("")
        .str.strip()
        .str.upper()
    )

    # Trace precipitation represented as zero
    eccc.loc[
        eccc["flag"] == "T", "observed"
    ] = 0.0

    # Exclude missing and accumulated observations
    eccc.loc[
        eccc["flag"].isin(["M", "A"]),
        "observed"
    ] = np.nan

    # Exclude negative precipitation
    eccc.loc[
        eccc["observed"] < 0, "observed"
    ] = np.nan

    eccc = eccc[["date", "observed", "flag"]]

    eccc = eccc.sort_values("date").reset_index(drop=True)

    assert not eccc["date"].duplicated().any()

    return eccc


# =============================================================================
# ANNUAL COMPLETENESS AND DATE ALIGNMENT
# =============================================================================

def align_data(daymet, eccc):

    dates = pd.DataFrame({
        "date": pd.date_range(START, END, freq="D")
    })

    aligned = dates.merge(
        daymet,
        on="date",
        how="left",
        validate="one_to_one"
    )

    aligned = aligned.merge(
        eccc,
        on="date",
        how="left",
        validate="one_to_one"
    )

    aligned["year"] = aligned["date"].dt.year

    aligned["paired"] = (
        aligned["daymet"].notna()
        & aligned["observed"].notna()
    )

    completeness = aligned.groupby("year").agg(
        expected_days=("date", "size"),
        daymet_valid=("daymet", "count"),
        eccc_valid=("observed", "count"),
        paired_days=("paired", "sum")
    )

    for name, column in [
        ("daymet_fraction", "daymet_valid"),
        ("eccc_fraction", "eccc_valid"),
        ("paired_fraction", "paired_days")
    ]:

        completeness[name] = (
            completeness[column]
            / completeness["expected_days"]
        )

    completeness["eligible"] = (
        (completeness["daymet_fraction"]
         >= COMPLETENESS_THRESHOLD)
        & (completeness["eccc_fraction"]
           >= COMPLETENESS_THRESHOLD)
    )

    eligible = completeness.index[
        completeness["eligible"]
    ]

    paired = aligned.loc[
        aligned["year"].isin(eligible)
        & aligned["paired"],
        ["date", "year", "daymet", "observed"]
    ].copy()

    paired = paired.reset_index(drop=True)

    return paired, completeness


# =============================================================================
# DAILY PRECIPITATION FIGURE
# =============================================================================

def plot_daily(paired, daily_stats, period):

    fig, axes = plt.subplots(
        1, 2,
        figsize=(14, 5),
        gridspec_kw={"width_ratios": [1.8, 1]},
        constrained_layout=True
    )

    axes[0].plot(
        paired["date"],
        paired["observed"],
        color=OBS_COLOR,
        linewidth=0.6,
        alpha=0.8,
        label="ECCC"
    )

    axes[0].plot(
        paired["date"],
        paired["daymet"],
        color=GRID_COLOR,
        linewidth=0.6,
        alpha=0.8,
        label="Daymet"
    )

    axes[0].set_xlabel("Year")
    axes[0].set_ylabel("Daily precipitation (mm/day)")
    axes[0].set_title("(a) Daily precipitation time series")

    axes[0].xaxis.set_major_locator(
        mdates.YearLocator(5)
    )

    axes[0].xaxis.set_major_formatter(
        mdates.DateFormatter("%Y")
    )

    axes[0].set_ylim(bottom=0)
    axes[0].legend()
    axes[0].grid(alpha=0.2)

    axes[1].scatter(
        paired["observed"],
        paired["daymet"],
        s=10,
        alpha=0.25,
        color=OBS_COLOR,
        edgecolors="none"
    )

    upper = 1.05 * max(
        paired["observed"].max(),
        paired["daymet"].max()
    )

    axes[1].plot(
        [0, upper], [0, upper],
        color="black",
        linestyle="--",
        linewidth=1,
        label="1:1 line"
    )

    axes[1].set_xlim(0, upper)
    axes[1].set_ylim(0, upper)
    axes[1].set_aspect("equal")

    axes[1].set_xlabel("ECCC precipitation (mm/day)")
    axes[1].set_ylabel("Daymet precipitation (mm/day)")
    axes[1].set_title("(b) Daily precipitation comparison")

    axes[1].text(
        0.04, 0.96,
        f"n = {daily_stats['n']:,}\n"
        f"r = {daily_stats['pearson']:.3f}\n"
        f"RMSE = {daily_stats['rmse']:.2f} mm/day",
        transform=axes[1].transAxes,
        verticalalignment="top"
    )

    axes[1].legend(loc="lower right")
    axes[1].grid(alpha=0.2)

    fig.suptitle(
        "Daymet V4 R1 and ECCC - "
        f"London International Airport ({period})",
        fontsize=13
    )

    fig.savefig(FIG / "compare.png", dpi=300)
    plt.close(fig)


# =============================================================================
# ANNUAL EXTREMES FIGURE
# =============================================================================

def plot_extremes(annual, q10_obs, q10_grid, period):

    fig, axes = plt.subplots(
        1, 2,
        figsize=(13, 5),
        gridspec_kw={"width_ratios": [1.6, 1]},
        constrained_layout=True
    )

    axes[0].plot(
        annual.index,
        annual["observed"],
        marker="o",
        markersize=4,
        color=OBS_COLOR,
        label="ECCC"
    )

    axes[0].plot(
        annual.index,
        annual["daymet"],
        marker="s",
        markersize=4,
        color=GRID_COLOR,
        label="Daymet"
    )

    axes[0].set_xlabel("Year")
    axes[0].set_ylabel(
        "Annual maximum precipitation (mm/day)"
    )
    axes[0].set_title("(a) Annual maximum daily precipitation")
    axes[0].set_ylim(bottom=0)
    axes[0].legend()
    axes[0].grid(alpha=0.2)

    T = np.geomspace(1.1, RETURN_PERIOD, 100)

    return_obs = [
        gumbel_quantile(annual["observed"], t)
        for t in T
    ]

    return_grid = [
        gumbel_quantile(annual["daymet"], t)
        for t in T
    ]

    axes[1].plot(
        T, return_obs,
        color=OBS_COLOR,
        label="ECCC"
    )

    axes[1].plot(
        T, return_grid,
        color=GRID_COLOR,
        label="Daymet"
    )

    axes[1].scatter(
        RETURN_PERIOD, q10_obs,
        color=OBS_COLOR,
        zorder=5
    )

    axes[1].scatter(
        RETURN_PERIOD, q10_grid,
        color=GRID_COLOR,
        zorder=5
    )

    axes[1].set_xscale("log")
    axes[1].set_xticks([2, 5, 10])
    axes[1].set_xticklabels(["2", "5", "10"])

    axes[1].set_xlabel("Return period (years)")
    axes[1].set_ylabel("Return level (mm/day)")
    axes[1].set_title("(b) Gumbel return levels")
    axes[1].legend()
    axes[1].grid(alpha=0.2)

    fig.suptitle(
        "Daymet V4 R1 and ECCC precipitation extremes\n"
        f"London International Airport ({period})",
        fontsize=13
    )

    fig.savefig(FIG / "extremes.png", dpi=300)
    plt.close(fig)


# =============================================================================
# MAIN ANALYSIS
# =============================================================================

def main():

    FIG.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)

    # Verify inputs
    assert DAYMET_FILE.is_file()
    assert ECCC_FILE.is_file()

    verify_checksums()

    # Prepare and align datasets
    daymet = prepare_daymet()
    eccc = prepare_eccc()

    paired, completeness = align_data(daymet, eccc)

    # Minimum record length required by assignment
    n_years = paired["year"].nunique()

    assert n_years >= 5, "Fewer than five eligible years"

    # Additional requirement for frequency analysis
    assert n_years >= 20, "Insufficient years for Gumbel analysis"

    first_year = int(paired["year"].min())
    last_year = int(paired["year"].max())

    period = f"{first_year}-{last_year}"

    print("\nCommon period:", period)
    print("Eligible years:", n_years)
    print("Paired daily observations:", len(paired))

    # -------------------------------------------------------------------------
    # Daily comparison
    # -------------------------------------------------------------------------

    daily_stats = bias_table(
        obs=paired["observed"],
        grid=paired["daymet"]
    )

    bias, bias_lower, bias_upper = bootstrap_bias_by_year(
        paired,
        year_col="year",
        obs="observed",
        grid="daymet",
        B=N_BOOTSTRAP,
        level=0.95,
        seed=SEED
    )

    # -------------------------------------------------------------------------
    # Annual maxima
    # -------------------------------------------------------------------------

    annual = paired.groupby("year").agg(
        observed=("observed", "max"),
        daymet=("daymet", "max"),
        paired_days=("date", "size")
    )

    annual["difference"] = (
        annual["daymet"] - annual["observed"]
    )

    annual["percentage_difference"] = (
        100 * annual["difference"] / annual["observed"]
    )

    annual_stats = bias_table(
        obs=annual["observed"],
        grid=annual["daymet"]
    )

    # -------------------------------------------------------------------------
    # Frequency and trend analysis
    # -------------------------------------------------------------------------

    q10_obs = gumbel_quantile(
        annual["observed"], RETURN_PERIOD
    )

    q10_grid = gumbel_quantile(
        annual["daymet"], RETURN_PERIOD
    )

    # Starter Sen's slope uses consecutive time steps.
    # Confirm that these correspond to calendar years.
    assert np.all(np.diff(annual.index) == 1)

    mk_obs = mann_kendall(annual["observed"])
    mk_grid = mann_kendall(annual["daymet"])

    # -------------------------------------------------------------------------
    # Comparison results table
    # -------------------------------------------------------------------------

    results = {
        "first_year": first_year,
        "last_year": last_year,
        "eligible_years": n_years,
        "paired_days": len(paired),

        "daily_mean_eccc_mm_day": daily_stats["mean_obs"],
        "daily_mean_daymet_mm_day": daily_stats["mean_grid"],
        "daily_bias_mm_day": bias,
        "daily_bias_ci_lower_mm_day": bias_lower,
        "daily_bias_ci_upper_mm_day": bias_upper,
        "daily_ratio": daily_stats["ratio"],
        "daily_bias_pct": 100 * (daily_stats["ratio"] - 1),
        "daily_pearson": daily_stats["pearson"],
        "daily_rmse_mm_day": daily_stats["rmse"],

        "annual_max_mean_eccc_mm_day": annual_stats["mean_obs"],
        "annual_max_mean_daymet_mm_day": annual_stats["mean_grid"],
        "annual_max_sd_eccc_mm_day": annual["observed"].std(),
        "annual_max_sd_daymet_mm_day": annual["daymet"].std(),
        "annual_max_largest_eccc_mm_day": annual["observed"].max(),
        "annual_max_largest_daymet_mm_day": annual["daymet"].max(),
        "annual_max_bias_mm_day": annual_stats["bias"],
        "annual_max_bias_pct": 100 * (annual_stats["ratio"] - 1),
        "annual_max_pearson": annual_stats["pearson"],
        "annual_max_rmse_mm_day": annual_stats["rmse"],

        "gumbel10_eccc_mm_day": q10_obs,
        "gumbel10_daymet_mm_day": q10_grid,
        "gumbel10_bias_pct": 100 * (q10_grid / q10_obs - 1),

        "sen_slope_eccc": mk_obs["sen_slope"],
        "sen_slope_daymet": mk_grid["sen_slope"],
        "mk_S_eccc": mk_obs["S"],
        "mk_S_daymet": mk_grid["S"],
        "mk_Z_eccc": mk_obs["Z"],
        "mk_Z_daymet": mk_grid["Z"],
        "mk_p_eccc": mk_obs["p"],
        "mk_p_daymet": mk_grid["p"]
    }

    table = pd.DataFrame.from_dict(
        results,
        orient="index",
        columns=["value"]
    )

    table.index.name = "statistic"

    # -------------------------------------------------------------------------
    # Save results
    # -------------------------------------------------------------------------

    table.to_csv(
        RES / "compare_table.csv",
        float_format="%.8f"
    )

    completeness.to_csv(
        RES / "annual_completeness.csv"
    )

    annual.to_csv(
        RES / "annual_maxima.csv",
        float_format="%.8f"
    )

    paired.to_csv(
        RES / "paired_daily.csv",
        index=False
    )

    # -------------------------------------------------------------------------
    # Generate figures
    # -------------------------------------------------------------------------

    plot_daily(paired, daily_stats, period)
    plot_extremes(annual, q10_obs, q10_grid, period)

    # -------------------------------------------------------------------------
    # Automated reproducibility checks
    # -------------------------------------------------------------------------

    # Check 1: sufficient input records
    assert len(paired) > 0
    assert n_years >= 5

    # Check 2: expected outputs exist and are not empty
    expected_outputs = [
        FIG / "compare.png",
        FIG / "extremes.png",
        RES / "compare_table.csv",
        RES / "annual_completeness.csv",
        RES / "annual_maxima.csv",
        RES / "paired_daily.csv"
    ]

    for path in expected_outputs:
        assert path.is_file(), f"Output missing: {path}"
        assert path.stat().st_size > 0

    # Check 3: comparison statistics are finite
    assert np.isfinite(table.to_numpy(dtype=float)).all()

    # Check 4: plausible ratio of precipitation means
    assert 0.5 < daily_stats["ratio"] < 1.5

    # Check 5: paired dates are unique and precipitation
    # values are non-negative
    assert not paired["date"].duplicated().any()
    assert (paired[["observed", "daymet"]] >= 0).all().all()

    # Check 6: paired counts agree with completeness table
    assert len(paired) == completeness.loc[
        completeness["eligible"], "paired_days"
    ].sum()

    print("\nComparison results:")
    print(table.round(4).to_string())

    print("\nAll automated checks passed.")
    print("Figures saved to:", FIG)
    print("Results saved to:", RES)


if __name__ == "__main__":
    main()

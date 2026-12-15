"""Reproduce article exhibits from the frozen panels and matched, archived predictions."""

from pathlib import Path

import numpy as np
import pandas as pd

from src.vnresearch.figures import BLUE, GOLD, TEAL, plt, save

TABLES = Path("report/tables")
FIGURES = Path("report/figures")
AUDIT = Path("docs/audit")
BASE = Path("outputs/replay-full")

# Name, global score, augmented score. Only the final two rows change the state inputs.
GROUPS = [
    ("Price", "price", "price_soft"),
    ("Price + liquidity", "liquid", "liquid_soft"),
    ("Price + liquidity + risk", "risk", "risk_soft"),
    ("All stock inputs", "global", "soft"),
    ("Domestic", "raw", "raw_soft"),
    ("Domestic + external", "external", "external_soft"),
    ("Domestic + flow", "flow", "flow_soft"),
    ("Domestic + both", "joint", "joint_soft"),
    ("All / original GMM", "all_global", "all_soft"),
    ("All / expanded GMM", "all_global", "all_gmm3"),
    ("All / expanded HMM", "all_global", "all_hmm3"),
]


def contrasts():
    scores = pd.read_csv(AUDIT / "final/MODEL_FEATURE_USAGE_MATRIX.csv").set_index("experiment_id")
    paths = pd.read_csv(AUDIT / "final/PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv").set_index("id")
    pairs = pd.read_csv(AUDIT / "EXTENDED_CONTRASTS.csv").set_index(["model", "comparator"])
    primary = (
        pd.read_csv(TABLES / "paired.csv")
        .query("block in [3,63]")
        .set_index(["left", "right", "metric"])
    )
    rows = []
    for name, a, b in GROUPS:
        row = {"inputs": name, "global": a, "conditioned": b}
        for metric in ["ic", "sharpe"]:
            for prefix, key in [("base_", a), ("plus_", b)]:
                row[prefix + metric] = (
                    scores.at[key, "ic"] if metric == "ic" else paths.at[key + "-20", "sharpe"]
                )
            for stat in ["delta", "low", "high"]:
                row[stat + "_" + metric] = (
                    pairs.at[(b, a), stat + "_" + metric]
                    if (b, a) in pairs.index
                    else primary.at[(b, a, metric), stat]
                )
            np.testing.assert_allclose(
                row["plus_" + metric] - row["base_" + metric],
                row["delta_" + metric],
                atol=1e-10,
                rtol=0,
            )
        rows.append(row)
    return pd.DataFrame(rows)


def plot_contrasts():
    df = contrasts()
    df.to_csv(TABLES / "feature_sets.csv", index=False)
    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(7.4, 4.0), layout="constrained")
    for ax, col, title in zip(axes, ["ic", "sharpe"], ["(a) Mean rank IC", "(b) Net Sharpe ratio"]):
        ax.axvline(0, color="#687e91", lw=0.9, ls="--")
        ax.axhspan(2.5, 3.5, color="#edf3f7", zorder=-1)
        ax.axhline(7.5, color="#aab6bc", lw=0.9)
        ax.grid(axis="y", visible=False)
        for i, row in df.iterrows():
            d = row["delta_" + col]
            ax.errorbar(
                d,
                i,
                xerr=[[d - row["low_" + col]], [row["high_" + col] - d]],
                fmt="s" if i >= 9 else "o",
                ms=4,
                capsize=2,
                color=GOLD if i == 3 else BLUE,
                lw=1.25,
            )
        ax.set_yticks(range(len(df)), df.inputs, fontsize=9)
        ax.set_title(title, fontsize=10)
        ax.set_ylim(len(df) - 0.5, -0.5)
        ax.locator_params(axis="x", nbins=5)
    save(fig, FIGURES / "feature_sets")


def descriptive():
    m = pd.read_parquet("data/processed/market_features.parquet").set_index("date")
    f = pd.read_parquet(BASE / "features.parquet")
    counts = f.groupby("date").size().reindex(m.index, fill_value=0)
    np.testing.assert_array_equal(counts, m.n)
    annual = counts.groupby(counts.index.year).agg(["size", "sum", "min", "median", "max"])
    annual.to_csv(TABLES / "annual_coverage.csv", index_label="year")
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(7.35, 4.2), layout="constrained")
    a.bar(annual.index, annual["sum"] / 1000, color=BLUE, width=0.65)
    a.set(ylim=(0, 8.7), xticks=annual.index, xticklabels=annual.index % 100)
    a.set_xlabel("Year (20xx)")
    b.plot(counts, color=TEAL, lw=1)
    b.set(ylim=(-1, 32), yticks=[0, 10, 20, 30])
    c.hist(100 * m.market_ret.dropna(), bins=np.arange(-7, 5.5, 0.25), color=BLUE)
    c.set(xlabel="Daily return (%)", ylabel="Sessions")
    z = 100 * m[["mvol20", "dispersion"]].resample("MS").mean()
    d.plot(z.index, z.mvol20, label="Volatility", color=BLUE)
    d.plot(z.index, z.dispersion, label="Dispersion", color=GOLD, ls="--")
    d.set_ylim(0, 4.2)
    d.legend(ncol=2, fontsize=8, loc="upper right", columnspacing=0.8, handlelength=1.4)
    for ax in [b, d]:
        dates = pd.date_range("2018-01-01", "2024-01-01", freq="2YS")
        ax.set_xticks(dates, dates.year)
    for ax, title in zip(
        [a, b, c, d],
        [
            "(a) Eligible stock-days (thousands)",
            "(b) Eligible stocks per session",
            "(c) VN-Index returns",
            "(d) Monthly means of daily risk (%)",
        ],
    ):
        ax.set_title(title, fontsize=9.5)
        ax.tick_params(labelsize=8.5)
    save(fig, FIGURES / "sample")

    x = f[["r20", "vol20", "amihud", "beta", "rsi", "dd60"]].corr()
    x.to_csv(TABLES / "feature_correlations.csv")
    coverage = pd.read_csv(AUDIT / "final/coverage.csv").query(
        "sample=='monthly' and panel=='expanded'"
    )
    observed = coverage.pivot(index="ticker", columns="year", values="present")
    check = pd.read_parquet("outputs/field-expanded/design.parquet").query(
        "monthly and date.dt.year>=2021"
    )
    actual = (
        check.groupby(["ticker", check.date.dt.year]).pooled_log_assets.count().unstack(fill_value=0)
    )
    actual.columns = actual.columns.astype("int64")
    pd.testing.assert_frame_equal(
        actual.loc[actual.sum(axis=1) > 0], observed, check_names=False, check_dtype=False
    )
    assert check.pooled_log_assets.notna().equals(check.pooled_leverage.notna())
    assert len(check) == 1431 and observed.to_numpy().sum() == 112
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.3, 2.95), layout="constrained")
    for ax in (a, b):
        ax.grid(False)
        ax.tick_params(length=0, labelsize=8.5)
    labels = ["Return", "Vol.", "Illiq.", "Beta", "RSI", "DD"]
    a.imshow(x, cmap="RdBu", vmin=-1, vmax=1)
    a.set_xticks(range(6), labels)
    a.set_yticks(range(6), labels)
    for i, j in np.ndindex(x.shape):
        val = x.iloc[i, j]
        a.text(
            j,
            i,
            f"{val:.2f}".replace("-0.", "−.").replace("0.", "."),
            ha="center",
            va="center",
            fontsize=8.5,
            color="white" if abs(val) > 0.57 else BLUE,
        )
    a.set_title("(a) Stock feature correlations", fontsize=9.5)
    b.imshow(observed, cmap="GnBu", vmin=0, vmax=12)
    b.set_yticks(range(4), observed.index)
    b.set_xticks(range(4), observed.columns)
    for i, j in np.ndindex(observed.shape):
        val = observed.iloc[i, j]
        b.text(j, i, str(val), ha="center", va="center", color="white" if val >= 9 else BLUE)
    b.set_title("(b) Scores with balances", fontsize=9.5)
    save(fig, FIGURES / "coverage")


if __name__ == "__main__":
    descriptive()
    plot_contrasts()

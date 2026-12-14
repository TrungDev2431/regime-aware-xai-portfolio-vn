"""Publication figures. Use the same named tables throughout the manuscript and slides."""

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE = "#29486A"
TEAL = "#007D77"
GOLD = "#CC711D"
RED = "#BB4352"
GREY = "#778899"
COLORS = [BLUE, TEAL, GOLD, GREY, RED]
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#CDD5DD",
        "axes.labelcolor": BLUE,
        "axes.titlecolor": BLUE,
        "text.color": "#173049",
        "axes.prop_cycle": matplotlib.cycler(color=COLORS),
        "legend.frameon": False,
        "axes.grid": True,
        "grid.alpha": 0.19,
        "axes.axisbelow": True,
        "lines.linewidth": 1.4,
        "pdf.fonttype": 42,
    }
)


def save(fig, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    for ext in (".pdf", ".png"):
        fig.savefig(
            path.with_suffix(ext), dpi=320, facecolor="white", bbox_inches="tight", pad_inches=0.12
        )
    plt.close(fig)


def canvas(n=2, vertical=False):
    fig, axes = plt.subplots(
        n if vertical else 1, 1 if vertical else n, figsize=(10, 4.3), layout="constrained"
    )
    return fig, axes


def heat(ax, x, title, cmap="GnBu", decimals=2):
    ax.grid(False)
    ax.imshow(x, aspect="auto", cmap=cmap)
    ax.set_xticks(range(x.shape[1]), x.columns)
    ax.set_yticks(range(len(x)), x.index)
    ax.set_title(title)
    low = np.nanmin(x.values)
    cut = low + 0.63 * (np.nanmax(x.values) - low)
    for (i, j), val in np.ndenumerate(x.values):
        ax.text(
            j,
            i,
            f"{val:.{decimals}f}",
            ha="center",
            va="center",
            fontsize=9,
            color="white" if val > cut else BLUE,
        )


def eda(path, m, f):
    m = m.set_index("date")
    fig, ax = plt.subplots(2, 2, figsize=(10, 5.7), layout="constrained")
    for a, col, k, title in zip(
        ax.flat,
        ["vnindex", "mvol20", "drawdown", "market_value"],
        [1, 100, 100, 1e-12],
        [
            "VNINDEX  /  points",
            "20-session daily volatility  /  %",
            "Drawdown from peak  /  %",
            "Matched turnover  /  trillion VND",
        ],
    ):
        a.plot(m.index, m[col] * k, lw=0.95)
        a.set_title(title)
    save(fig, path / "market")
    fig, (a, b) = canvas()
    missing = f.groupby(f.date.dt.year)[["r120", "high_gap", "atr", "beta", "rsi"]].apply(
        lambda g: g.isna().mean() * 100
    )
    heat(a, missing, "Missing predictors by year  /  %", decimals=1)
    cols = ["fx_change", "on_change", "sp_change", "ratio", "flow_z"]
    heat(
        b,
        m.groupby(m.index.year)[cols]
        .apply(lambda g: g.isna().mean() * 100)
        .rename(
            columns=dict(
                fx_change="FX", on_change="Rate", sp_change="US", ratio="Flow", flow_z="Flow z"
            )
        ),
        "Missing external series  /  %",
        decimals=1,
    )
    save(fig, path / "missing")
    fig, ax = plt.subplots(2, 2, figsize=(10, 5.6), layout="constrained")
    a, b, c, d = ax.flat
    a.plot(m.index, m.n, color=TEAL)
    a.set_title("Eligible names per session")
    a.set_ylim(0, 32)
    b.hist(f.ret.dropna() * 100, bins=70, color=BLUE)
    b.set_title("Stock returns  /  %")
    b.set_ylabel("Observations")
    cols = ["r20", "beta", "amihud", "dd60", "rsi"]
    c.boxplot([f[k].dropna() for k in cols], tick_labels=cols, showfliers=False)
    c.set_title("Daily standardized predictors")
    heat(d, f[cols].corr().round(2), "Pooled correlation")
    save(fig, path / "coverage")


def publication(out, folder, tables):
    """Figures shared by the article and the slides. All units are display-only."""
    from matplotlib.dates import DateFormatter, YearLocator
    from .comparison import NAMES

    def panel():
        fig, axes = plt.subplots(2, 1, sharex=True, figsize=(7.1, 3.45), layout="constrained")
        axes[1].xaxis.set_major_locator(YearLocator())
        axes[1].xaxis.set_major_formatter(DateFormatter("%Y"))
        for ax in axes:
            ax.margins(x=0)
        return fig, axes

    states = pd.read_parquet(out / "regimes.parquet").query("family == 'gmm3'").set_index("date")
    fig, (a, b) = panel()
    a.plot(states.index, 100 * states.trend, lw=1.1)
    a.axhline(0, lw=0.65, color=GREY)
    a.set_ylabel("20-day return (%)")
    b.stackplot(
        states.index,
        states.p0,
        states.p1,
        states.p2,
        colors=[GOLD, "#bccbd6", BLUE],
        labels=["Low", "Middle", "High"],
    )
    b.set(ylim=(0, 1), ylabel="Probability")
    a.legend(*b.get_legend_handles_labels(), ncol=3, loc="lower right", fontsize=9)
    save(fig, folder / "states")

    pairs = pd.read_csv(tables / "paired.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.4), layout="constrained", sharey=True)
    for ax, block, title in zip(axes, [3, 63], ["(a) Mean rank IC", "(b) Net Sharpe ratio"]):
        p = pairs[pairs.block.eq(block)].iloc[::-1]
        ax.axvline(0, color=GREY, lw=0.9, ls="--")
        for i, r in enumerate(p.itertuples()):
            ax.errorbar(
                r.delta,
                i,
                xerr=[[r.delta - r.low], [r.high - r.delta]],
                fmt="o",
                ms=5,
                capsize=3,
                color=GOLD if r.left == "soft" and r.right == "global" else BLUE,
            )
        ax.set_yticks(range(len(p)), [f"{NAMES[a]} − {NAMES[b]}" for a, b in zip(p.left, p.right)])
        ax.set_title(title, fontsize=10)
        ax.set_ylim(-0.55, len(p) - 0.45)
    save(fig, folder / "intervals")

    paths = pd.read_parquet(out / "portfolio_returns.parquet").query("bps == 20").set_index("date")
    costs = pd.read_csv(tables / "performance.csv")
    fig, (a, b) = panel()
    cost_fig, c = plt.subplots(figsize=(6.8, 2.45), layout="constrained")
    for name, color, style in [("global", GREY, "--"), ("soft", BLUE, "-"), ("momentum", GOLD, "-.")]:
        v = paths[paths.strategy.eq(name)]
        z = costs[costs.strategy.eq(name)].sort_values("bps")
        a.plot(v.index, v.nav, label=NAMES[name], color=color, ls=style, lw=1.2)
        b.plot(v.index, 100 * v.drawdown, color=color, ls=style, lw=1.2)
        c.plot(z.bps, z.sharpe, label=NAMES[name], color=color, ls=style, marker="o", ms=4)
    a.set_ylabel("Wealth (initial 1)")
    b.set_ylabel("Drawdown (%)")
    a.legend(ncol=3, fontsize=9, loc="lower center", bbox_to_anchor=(0.5, 1))
    c.set(xlabel="Cost per purchase or sale (basis points)", ylabel="Net Sharpe ratio", xticks=z.bps)
    c.legend(ncol=3, fontsize=9, loc="lower left")
    c.set_ylim(0, 0.95)
    save(fig, folder / "wealth")
    save(cost_fig, folder / "costs")

    x = pd.read_csv(tables / "attribution_state.csv").query("model == 'soft'")
    names = {
        "amihud": "Illiquidity",
        "dd60": "60-day drawdown",
        "idio": "Residual risk",
        "corr": "Correlation",
        "gmm3_p0": "Low-state probability",
        "beta": "Beta",
    }
    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(7.1, 2.6), layout="constrained")
    for ax, col, title in zip(axes, ["abs", "centered"], ["(a) Original", "(b) Within date"]):
        for k, (label, color, marker) in enumerate(
            zip(["Low", "Middle", "High"], [GOLD, TEAL, BLUE], ["o", "^", "s"])
        ):
            vals = x[x.state.eq(k)].set_index("feature").loc[list(names), col]
            ax.scatter(
                vals * 100,
                np.arange(len(names)) + (k - 1) * 0.19,
                label=label,
                color=color,
                marker=marker,
                s=21,
            )
        ax.set_yticks(range(len(names)), names.values())
        ax.set_title(title, fontsize=10)
        ax.set_xlim(left=0)
        ax.set_xlabel("Mean magnitude (pp)")
    axes[0].legend(loc="lower right", fontsize=8)
    save(fig, folder / "shap")

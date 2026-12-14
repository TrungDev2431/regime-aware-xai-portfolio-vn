"""Publication figures. Use the same named tables throughout the manuscript and slides."""

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from .comparison import NAMES

BLUE = "#29486A"
TEAL = "#007D77"
GOLD = "#CC711D"
RED = "#BB4352"
GREY = "#778899"
COLORS = [BLUE, TEAL, GOLD, GREY, RED]
STATE = [RED, "#969CA8", TEAL]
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


def chart(ax, x, title, legend=True):
    for col in x:
        ax.plot(x.index, x[col], label=col)
    ax.set_title(title)
    if legend:
        ax.legend(ncols=min(len(x.columns), 4), fontsize=9)
    ax.xaxis.set_major_locator(MaxNLocator(6)) if x.index.dtype.kind in "fi" else None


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


def draw(out, path, t):
    def read(n):
        return pd.read_csv(t / (n + ".csv"))

    def pq(n):
        return pd.read_parquet(out / (n + ".parquet"))

    m = pd.read_parquet("data/processed/market_features.parquet")
    f = pq("features")
    eda(path, m, f)
    z = pq("regimes").query('family=="gmm3"').merge(m[["date", "vnindex"]], on="date", validate="1:1")
    fig, (a, b) = canvas(vertical=True)
    for j, label in enumerate(["Low", "Middle", "High"]):
        g = z[z.state.eq(j)]
        a.scatter(g.date, g.vnindex, s=6, color=STATE[j], label=label)
    a.set_title("VNINDEX by GMM trend state  /  points")
    a.legend(ncols=3, loc="upper left")
    b.stackplot(z.date, *[z["p" + str(j)] for j in range(3)], colors=STATE)
    b.set_title("GMM probabilities")
    b.set_ylim(0, 1)
    save(fig, path / "states")
    fig, (a, b) = canvas()
    tr = read("transitions").query('family=="gmm3"')[["0.0", "1.0", "2.0"]].copy()
    tr.columns = tr.index = ["Low", "Middle", "High"]
    heat(a, tr, "Daily transition probability")
    state = z.groupby("state")[["positive", "corr20"]].mean()
    state.index = tr.index
    state.columns = ["Positive fraction", "Correlation"]
    state.plot.bar(ax=b, rot=0, color=COLORS[:2])
    b.set_title("Breadth and co-movement")
    save(fig, path / "transitions")
    state_stats = read("states").set_index("state")
    fig, axes = canvas()
    for ax, column, title in zip(
        axes,
        ["daily", "vol"],
        ["Mean VNINDEX daily return  /  %", "Mean trailing 20-day daily volatility  /  %"],
    ):
        bars = ax.bar(
            [tr.index[int(i)] for i in state_stats.index],
            state_stats[column] * 100,
            color=[STATE[int(i)] for i in state_stats.index],
            width=0.6,
        )
        ax.set_title(title)
        ax.margins(y=0.15)
        ax.axhline(0, color=BLUE, lw=0.8)
        ax.bar_label(bars, fmt="%.3f", padding=4)
    save(fig, path / "state_returns")
    names = [v for v in ["global", "soft", "momentum"] if v in read("predictive").model.values]
    ic = read("monthly_ic").set_index("date")
    ic.index = pd.to_datetime(ic.index)
    fig, (a, b) = canvas(vertical=True)
    chart(a, ic[names].rename(columns=NAMES), "Monthly cross-sectional Rank IC")
    b.bar(ic.index, ic.delta, width=22, color=np.where(ic.delta > 0, TEAL, RED))
    b.axhline(0, color=BLUE, lw=0.6)
    b.set_title("Paired difference  /  M2 minus M0")
    save(fig, path / "ic")
    fig, (a, b) = canvas()
    scores = read("comparison")
    i = np.arange(len(scores))
    a.errorbar(
        scores.ic,
        i,
        xerr=[scores.ic - scores.low, scores.high - scores.ic],
        fmt="o",
        color=TEAL,
        capsize=4,
    )
    a.axvline(0, ls="--", color=GREY)
    a.set_yticks(i, scores.model)
    a.set_title("Rank IC with 95% block intervals")
    b.barh(scores.model, scores.precision5 * 100, color=BLUE)
    b.set_title("Top-five precision  /  %")
    save(fig, path / "ranking")
    imp = read("attribution_all").query('model=="soft"').nlargest(8, "abs")
    fig, (a, b) = canvas()
    imp.set_index("feature")[["abs", "centered"]].rename(
        columns={"abs": "Absolute", "centered": "Within date"}
    ).mul(100).iloc[::-1].plot.barh(ax=a, color=COLORS[:2])
    a.set_title("M2 mean |SHAP|  /  percentage points")
    a.set_ylabel("")
    q = (
        read("attribution_state")
        .query('model=="soft"')
        .pivot(index="feature", columns="state", values="centered")
        .loc[imp.feature]
        * 100
    )
    q.columns = ["Low", "Middle", "High"]
    heat(b, q, "Within-date importance by state")
    save(fig, path / "shap")
    fig, (a, b) = canvas()
    local = read("local").query('model=="soft"').sort_values("date")
    g = local[local.date.eq(local.date.min())].nlargest(8, "abs").iloc[::-1]
    a.barh(g.feature, g.shap * 100, color=np.where(g.shap > 0, TEAL, RED))
    a.set_title(f"{g.ticker.iloc[0]}  /  {g.date.iloc[0]}")
    a.set_xlabel("Contribution to score  /  percentage points")
    stability = (
        read("importance_year")
        .query('model=="soft"')
        .pivot(index="feature", columns="year", values="psi")
        .dropna()
    )
    heat(b, stability.loc[stability.max(axis=1).nlargest(7).index], "Distribution drift  /  PSI")
    save(fig, path / "drift")
    daily = pq("portfolio_returns")
    d = daily[daily.bps.eq(20) & daily.strategy.isin(names + ["universe"])]

    def lines(ax, col, title, mult=1):
        q = d.pivot(index="date", columns="strategy", values=col)[names + ["universe"]].rename(
            columns=NAMES
        )
        chart(ax, q * mult, title)

    fig, (a, b) = canvas(vertical=True)
    lines(a, "nav", "Net NAV  /  initial capital = 1")
    lines(b, "drawdown", "Drawdown  /  %", 100)
    save(fig, path / "nav")
    fig, (a, b) = canvas(vertical=True)
    lines(a, "rolling_sharpe", "Trailing 63-session Sharpe")
    q = (
        d.pivot(index="date", columns="strategy", values="turnover")[names]
        .resample("ME")
        .sum()
        .rename(columns=NAMES)
    )
    chart(b, q, "Monthly traded notional  /  pre-trade NAV")
    save(fig, path / "turnover")
    fig, (a, b) = canvas()
    ann = read("calendar_returns").set_index("year")[names].rename(columns=NAMES)
    (ann * 100).plot.bar(ax=a, rot=0, color=COLORS[: len(names)])
    a.set_xlabel("")
    a.set_title("Net calendar returns  /  %")
    costs = (
        read("performance")
        .pivot(index="bps", columns="strategy", values="cagr")[names]
        .rename(columns=NAMES)
    )
    chart(b, costs * 100, "Annualized growth  /  %")
    b.set_xlabel("Cost per traded notional  /  bp")
    save(fig, path / "cost")
    fig, (a, b) = canvas()
    per = read("performance").query("bps==20").set_index("strategy").sharpe
    suffixes = [
        "",
        "_10",
        "_20pct",
        "_weekly",
        "_inverse",
        "_minvar",
        "_exposure",
        "_rolling",
        "_h5",
        "_depth2",
        "_depth4",
        "_seed7",
    ]
    variants = [s for s in suffixes if "soft" + s in per]
    y = np.arange(len(variants))
    for name in ("global", "soft"):
        a.scatter([per[name + s] for s in variants], y, label=NAMES[name], s=38)
    a.set_yticks(y, [s.lstrip("_") or "Primary" for s in variants])
    a.invert_yaxis()
    a.legend(loc="lower right")
    a.set_title("Net Sharpe by design")
    keys = [
        k
        for k in [
            "price",
            "liquid",
            "risk",
            "global",
            "hard",
            "soft",
            "separate",
            "kmeans3",
            "hmm3",
            "gmm2",
            "gmm4",
            "flow",
            "external",
        ]
        if k in per
    ]
    scores = read("predictive").set_index("model").ic.loc[keys]
    b.barh(keys, scores, color=TEAL)
    b.set_title("Ablations  /  mean Rank IC")
    save(fig, path / "robustness")
    fig, (a, b) = canvas()
    g = daily[daily.strategy.isin(["soft", "global"]) & daily.bps.isin([0, 20])]
    gross = g.pivot(index="date", columns=["strategy", "bps"], values="nav")
    gross.columns = [f"{NAMES[n]} {k} bp" for n, k in gross.columns]
    chart(a, gross, "Gross and net NAV")
    h = pq("holdings").query('strategy=="soft" and bps==20')
    sectors = h.pivot_table(
        index="date", columns="sector", values="weight", aggfunc="sum", fill_value=0
    )
    top = sectors.mean().nlargest(4).index
    sectors = sectors[top].assign(Other=sectors.drop(columns=top).sum(axis=1))
    b.stackplot(sectors.index, *sectors.T.values, labels=sectors.columns, colors=COLORS)
    b.set_title("M2 sector weights  /  static mapping")
    b.set_ylim(0, 1)
    b.legend(fontsize=8, ncols=2, loc="upper center", bbox_to_anchor=(0.5, -0.09))
    save(fig, path / "exposure")

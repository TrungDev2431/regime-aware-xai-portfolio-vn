"""Read-only local research viewer."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="VN30 research", layout="wide")
st.title("VN30  /  Historical research")
st.caption(
    "2018–2024 • End-of-day data • Simulated portfolios • No live signals or investment recommendations"
)
pages = [
    "Regime Monitor",
    "Stock Ranking",
    "Explainability",
    "Portfolio",
    "Diagnostics",
    "Extended comparisons",
]
page = st.sidebar.radio("Analysis", pages)
if page == "Extended comparisons":
    st.header(page)
    st.caption("Fixed audited runs • 2021–2024 • Top five at 20 bp for paired comparisons")
    root = Path("docs/audit/scope")
    publication = Path("report/publication.json")
    if not publication.exists():
        st.warning("Missing comparison publication. See the README.")
        st.stop()
    hashes = json.loads(publication.read_text())["files"]

    def audited(name):
        path = root / (name + ".csv")
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != hashes.get(
            str(path)
        ):
            st.warning("Missing or changed comparison table. Verify and regenerate the publication.")
            st.stop()
        return pd.read_csv(path)

    st.warning(
        "Accounting delays are assumptions. Revisions may bias every lag. HMM likelihood fell slightly in the 2019 baseline and 2023 expanded fits."
    )
    contrast = audited("contrasts")
    label = st.selectbox("Comparison", ["Regime inputs", "Accounting delay", "HMM initialization"])
    lag = contrast.model.str.startswith("lag")
    alt = contrast.model.str.startswith("alt")
    selected = contrast[
        {"Regime inputs": ~(lag | alt), "Accounting delay": lag, "HMM initialization": alt}[label]
    ]
    st.caption(
        "Changes equal model minus reference. Intervals are paired 95% block estimates without multiple-testing correction. Omit23 excludes 2023 without refitting."
    )
    st.dataframe(selected, hide_index=True)
    if label == "Accounting delay":
        st.dataframe(audited("coverage"), hide_index=True)
    if label == "HMM initialization":
        st.dataframe(audited("hmm"), hide_index=True)
    with st.expander("Annual attribution and state occupancy"):
        st.caption(
            "Centered contributions remove each date’s cross-sectional mean. Occupancy counts sessions by most probable state."
        )
        st.dataframe(audited("tree_diagnostics"), hide_index=True)
        st.dataframe(audited("overlap"), hide_index=True)
        st.dataframe(audited("stability"), hide_index=True)
    with st.expander("Market and accounting delay experiments"):
        st.dataframe(audited("MODEL_FEATURE_USAGE_MATRIX"), hide_index=True)
        st.dataframe(audited("PORTFOLIO_EXPERIMENT_USAGE_MATRIX"), hide_index=True)
    st.stop()

source = st.sidebar.selectbox("Experiment", ["replay-full", "final-core", "clean-smoke"])
out = Path("outputs") / source


def unavailable(msg):
    st.warning(msg)
    st.stop()


if not (out / "run.json").exists():
    unavailable("Missing run. See the README to generate this experiment.")
run = json.loads((out / "run.json").read_text())
if not run["status"].startswith("PASS") or not (out / "verification.json").exists():
    unavailable("This experiment has no completed verification.")
if hashlib.sha256(Path("qc/DATA_v1.0.json").read_bytes()).hexdigest() != run["manifest"]:
    unavailable("Dataset manifest has changed.")
st.sidebar.caption(
    f"{run['version']} • {run['status']}  \nCorporate-action proxies and partial index weights."
)
st.header(page)
st.caption("M0 = global · M1 = raw · M2 = soft · M3 = raw_soft. State numbers follow training trend. External and flow scores are exploratory.")
if source == "clean-smoke":
    st.warning("Short diagnostic run. Use replay-full for manuscript comparisons.")


def load(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("stale")
    return pd.read_csv(path) if path.suffix == ".csv" else pd.read_parquet(path)


def table(name):
    path = out / name
    if not path.exists() or str(path) not in run["artifacts"]:
        unavailable(f"{name} is unavailable for this run.")
    try:
        return load(path, run["artifacts"][str(path)])
    except ValueError:
        unavailable("Artifact changed since verification. Regenerate results.")


def choose(name, values, default=None):
    options = sorted(set(values))
    if not options:
        unavailable("No observations match the filters.")
    return st.selectbox(
        name, options, index=options.index(default) if default in options else len(options) - 1
    )


def dates(x):
    years = sorted(x.date.dt.year.unique().tolist())
    yy = st.multiselect("Years", years, default=years)
    if not yy:
        unavailable("Select a year to view observations.")
    return x[x.date.dt.year.isin(yy)]


def regime_filter(x):
    k = st.selectbox("GMM state", ["All", 0, 1, 2])
    return x if k == "All" else x[x.state.eq(k)]


if page == pages[0]:
    t = table("regimes.parquet")
    family = choose("Regime fit", t.family, "gmm3")
    z = dates(t[t.family.eq(family)]).set_index("date")
    st.caption(
        "State numbers increase with the training-period trend. K-means shows hard assignments."
    )
    st.area_chart(z[["p" + str(i) for i in range(int(family[-1]))]])
    st.line_chart(z[["trend", "mvol20"]])
    st.dataframe(
        z.groupby("state")[["market_ret", "mvol20", "positive", "corr20", "dispersion"]].mean()
    )
elif page == pages[1]:
    p = table("predictions.parquet")
    model = choose("Score", p.model, "soft")
    a = regime_filter(p[p.model.eq(model)])
    if st.checkbox("Month ends only", True):
        a = a[a.monthly]
    day = choose("Signal date", a.date.dt.strftime("%Y-%m-%d"))
    st.caption(
        "Signals assume availability at 17:00 Vietnam time. Entry uses the next close. Blank outcomes are censored. Vendor revisions and external release times remain uncertain."
    )
    st.dataframe(
        a[a.date.eq(day)].sort_values("rank")[
            ["rank", "ticker", "sector", "score", "state", "execution_date", "target_return"]
        ],
        hide_index=True,
    )
elif page == pages[2]:
    s = table("shap.parquet")
    model = choose("Model", s.model, "soft")
    a = regime_filter(s[s.model.eq(model)])
    if a.empty:
        unavailable("No explanations in this state.")
    day = choose("Month end", a.date.dt.strftime("%Y-%m-%d"))
    local = a[a.date.eq(day)]
    stock = choose("Stock", local.ticker)
    left, right = st.columns(2)
    left.subheader("Mean absolute contribution")
    left.bar_chart(a.groupby("feature")["abs"].mean().nlargest(10))
    right.subheader("Selected stock")
    right.bar_chart(local[local.ticker.eq(stock)].nlargest(10, "abs").set_index("feature").shap)
    st.caption("TreeSHAP uses return units. Large common effects can move all forecasts together.")
elif page == pages[3]:
    d = table("portfolio_returns.parquet")
    name = choose("Portfolio", d.strategy, "soft")
    z = d[d.strategy.eq(name)]
    bps = choose("Cost per traded notional (bp)", z.bps, 20)
    z = dates(z[z.bps.eq(bps)])
    st.caption(
        "NAV and drawdown retain the full run's starting value and peaks across filtered years."
    )
    st.line_chart(z.set_index("date").nav)
    st.area_chart(z.set_index("date").drawdown)
    if name not in ("vnindex", "vn30"):
        day = choose("Holding date", z.date.dt.strftime("%Y-%m-%d"))
        h = table("holdings.parquet")
        st.dataframe(
            h[h.strategy.eq(name) & h.bps.eq(bps) & h.date.eq(day)][
                ["ticker", "sector", "weight", "tradable"]
            ],
            hide_index=True,
        )
else:
    ic = table("ic.csv")
    model = choose("Diagnostics for", ic.model, "soft")
    z = regime_filter(ic[ic.model.eq(model)])
    st.caption("Monthly rank IC by signal date. State summary and daily turnover below cover all states.")
    st.line_chart(z.set_index("date").ic)
    st.dataframe(table("ic_state.csv").query("model == @model"), hide_index=True)
    d = table("portfolio_returns.parquet")
    st.bar_chart(d[d.strategy.eq(model) & d.bps.eq(20)].set_index("date").turnover)
    drift = table("importance_year.csv")
    st.caption("Feature drift and TreeSHAP are available for global and soft only.")
    st.dataframe(drift[drift.model.eq(model)].sort_values(["year", "rank"]), hide_index=True)
    st.json(json.loads((out / "verification.json").read_text()))

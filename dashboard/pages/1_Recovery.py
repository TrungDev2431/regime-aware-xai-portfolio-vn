"""Audited recovery edition, independent of private fit directories."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Evidence recovery", layout="wide")
st.title("Available equities and disclosure evidence")
root = Path("docs/audit/recovered")
manifest = Path("report/publication.json")
if not manifest.exists():
    st.warning("Missing recovery publication. See README.")
    st.stop()
hashes = json.loads(manifest.read_text())["files"]


def table(path):
    path = Path(path)
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != hashes.get(str(path)):
        st.error("Publication check failed for " + str(path))
        st.stop()
    return pd.read_csv(path)


st.caption("Exploratory • 2021–2024 tests • historical simulations • no live recommendations")
page = st.radio(
    "Evidence",
    ["Universe", "Disclosure dates", "Model comparisons", "External inputs"],
    horizontal=True,
)
if page == "Universe":
    st.write(
        "The 49 Alpha names all appear in the historical roster union. The daily screen relaxes dated membership. Selection bias remains."
    )
    d = table("qc/available_daily.csv")
    d.date = pd.to_datetime(d.date)
    st.line_chart(
        d.set_index("date").rename(
            columns={"eligible": "Eligible", "outside": "Eligible outside dated roster"}
        )
    )
    costs = table(root / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv")
    fee = st.selectbox("Trading cost in basis points", [20, 0, 5, 10, 30, 50])
    st.dataframe(
        costs[costs.bps.eq(fee) & costs.id.str.startswith(("available/", "liquid20/"))][
            ["id", "sharpe", "cagr", "drawdown", "annual_turnover"]
        ],
        hide_index=True,
    )
elif page == "Disclosure dates":
    st.write(
        "The initial pair used FPT posting dates and conservative HPG dates. The expanded test adds REE and PNJ. KDC has no eligible test rows. Four valuation snapshots cannot support a daily series."
    )
    d = table("qc/final_period_status.csv")
    t = st.selectbox(
        "Issuer", sorted(d.ticker.unique()), index=sorted(d.ticker.unique()).index("FPT")
    )
    st.dataframe(d[d.ticker == t], hide_index=True)
    st.caption("Attribution below covers the initial pair only.")
    z = table("qc/recovered_shap.csv")
    st.caption(
        "Annual TreeSHAP magnitude by inferred state. Present counts include only observed inputs."
    )
    st.dataframe(z[z.model.str.startswith(("strict", "bydate"))], hide_index=True)
elif page == "Model comparisons":
    st.write(
        "The two-constant control isolates changes in the number of predictors under random column sampling. Intervals use paired blocks and fixed predictions."
    )
    st.caption("For the four-issuer negative controls, open Feature audit.")
    st.subheader("Initial disclosure experiments")
    st.dataframe(table(root / "paired.csv"), hide_index=True)
    st.dataframe(table(root / "MODEL_FEATURE_USAGE_MATRIX.csv"), hide_index=True)
else:
    st.write(
        "All 16 files arrived. Three regional index histories enter the exploratory comparison, nine reproduce existing inputs and four processed panels are excluded. Financial coverage is unchanged."
    )
    st.dataframe(table("data_audit/new_data_inventory.csv"), hide_index=True)
    st.dataframe(table("results/data_comparison/coverage_summary.csv"), hide_index=True)
    st.dataframe(table("results/v12/paired.csv"), hide_index=True)
    st.caption("Earlier reconstruction record, before delivery")
    st.dataframe(table("qc/macro_recovery.csv"), hide_index=True)

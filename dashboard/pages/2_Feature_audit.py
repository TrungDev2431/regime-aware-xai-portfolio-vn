"""Published aggregate diagnostics only. No restricted inputs required."""

from pathlib import Path
import json
import hashlib

import pandas as pd
import streamlit as st

root = Path(__file__).resolve().parents[2]
doc = root / "docs/audit/final"

st.set_page_config(page_title="Feature audit", layout="wide")
st.title("Did the model use financial information?")
st.write(
    "Exploratory historical VN30 tests, 2021–2024. Each comparison holds the sample, seed and portfolio rules fixed."
)
panel = st.radio(
    "Issuer panel", ["Four issuers, including conservative dates", "FPT only"], horizontal=True
)
tag = "original" if panel == "FPT only" else "expanded"
family = st.radio("XGBoost model", ["Regime-aware", "Global"], horizontal=True)
model = "soft" if family == "Regime-aware" else "global"


hashes = json.loads((root / "report/publication.json").read_text())["files"]


def audited(path):
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != hashes.get(
        path.relative_to(root).as_posix()
    ):
        st.error("Missing or changed audit data. Check publication hashes.")
        st.stop()
    return pd.read_csv(path)


def table(name):
    return audited(doc / f"{tag}_{name}.csv").query("family==@model").drop(columns="family")


control = table("controls").set_index("control")
usage = table("usage")
f1 = usage.query("control=='F1'")
a, b, c = st.columns(3)
a.metric("F1 financial splits", int(f1.splits.sum()))
b.metric(
    "Scores changed vs constants",
    f"{control.loc['F2', 'changed_scores']:,} / {int(control.loc['F2', 'scores']):,}",
)
c.metric("Positions replaced vs flags", f"{control.loc['F4', 'replaced_positions']} / 235")
st.caption(
    "F0 excludes balances. F1 uses observed values. F2 uses constants. F3 permutes available pairs. F4 uses missing flags. F5 matches F0 to F1 and coincides with F0."
)
st.dataframe(control)
st.subheader("F1 minus control, paired 95% intervals")
st.dataframe(table("effects").set_index("control"))
st.write(
    "The FPT-only regime model never splits on either field. In the four-issuer test, Sharpe remains close to the flags-only result. The paired interval permits both gains and losses. It cannot establish equivalence or a reliable investment advantage."
)
with st.expander("Inspect splits, gain and mean absolute SHAP"):
    st.dataframe(usage, hide_index=True)
    st.dataframe(audited(doc / "coverage.csv").query("panel==@tag"), hide_index=True)
st.caption("For issuer dates, valuation limits and retrospective roster selection, open Recovery.")

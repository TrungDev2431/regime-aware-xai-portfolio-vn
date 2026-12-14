"""Independent backward quarterly audit of the legacy vendor series, separate from PIT features."""

import pandas as pd
import numpy as np

from scripts.disclosures import Q


def audit(d):
    x = d.copy()
    x["period"] = pd.PeriodIndex(x.fiscal_period, freq="Q")
    x = x.set_index(["ticker", "period"]).sort_index()
    assert x.index.is_unique

    def prior(field, k):
        key = pd.MultiIndex.from_arrays(
            [x.index.get_level_values(0), x.index.get_level_values(1) - k]
        )
        return pd.Series(x[field].reindex(key).values, index=x.index)

    q = x.cfo - prior("cfo", 1)
    x["quarterly_flow"] = q.where(x.index.get_level_values(1).quarter != 1, x.cfo)
    out = pd.DataFrame(index=x.index)
    for a, b in [
        ("quarterly_flow", "cfo_q"),
        ("quarterly_flow", "cfo_ttm"),
        ("net_income", "net_income_ttm"),
        ("net_revenue", "net_revenue_ttm"),
    ]:
        estimate = x[a] if b == "cfo_q" else sum(prior(a, k) for k in range(4))
        out[b] = np.select(
            [
                x[b].isna() & estimate.isna(),
                x[b].isna(),
                estimate.isna(),
                np.isclose(x[b], estimate, atol=0.01, rtol=1e-10),
            ],
            ["both missing", "legacy missing", "incomplete inputs", "match"],
            "different",
        )
    return out


if __name__ == "__main__":
    result = audit(pd.read_parquet(Q))
    result.to_csv("qc/trailing_audit.csv")
    print(result.apply(lambda s: s.value_counts()))

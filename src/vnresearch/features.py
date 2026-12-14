import numpy as np
import pandas as pd
from .audit import KEY, require

PRICE = ["r1", "r5", "r20", "r60", "r120", "high_gap", "skip20"]
RISK = ["vol5", "vol20", "vol60", "down", "atr", "range", "beta", "corr", "dd20", "dd60", "idio"]
LIQ = ["volume20", "value20", "vz", "amihud"]
TECH = ["rsi", "macd", "boll", "ma20", "ma60"]
STOCK = PRICE + LIQ + RISK + TECH
STATE = [
    "market_ret",
    "trend",
    "mvol20",
    "mvol60",
    "drawdown",
    "positive",
    "above50",
    "corr20",
    "dispersion",
    "volume_z",
]
EXT = ["fx_change", "fx_vol", "on_change", "on_vol", "sp_change", "dxy_change"]


def stock_features(x):
    def wide(c):
        return x.pivot(index="date", columns="ticker", values=c)

    c = wide("adj_close")
    r = wide("ret")
    v = wide("volume")
    value = wide("trading_value").replace(0, np.nan)
    high, low = wide("adj_high"), wide("adj_low")
    m = x.drop_duplicates("date").set_index("date").market_ret.sort_index()
    f = {f"r{n}": c.pct_change(n, fill_method=None) for n in [1, 5, 20, 60, 120]}
    f.update({f"vol{n}": r.rolling(n).std() for n in [5, 20, 60]})
    f["skip20"] = c.shift(20) / c.shift(120) - 1
    f["high_gap"] = c / c.rolling(252).max() - 1
    f["down"] = r.clip(upper=0).pow(2).rolling(20).mean() ** 0.5
    f["range"] = (high - low) / c
    f["atr"] = (np.maximum(high, c.shift()) - np.minimum(low, c.shift())).rolling(14).mean() / c
    f["beta"] = r.rolling(60).cov(m).div(m.rolling(60).var(), axis=0)
    f["corr"] = r.rolling(60).corr(m)
    f["idio"] = f["vol60"] * np.sqrt((1 - f["corr"] ** 2).clip(lower=0))
    for n in (20, 60):
        a = np.lib.stride_tricks.sliding_window_view(c.values, n, axis=0)
        f["dd" + str(n)] = pd.DataFrame(
            (a / np.maximum.accumulate(a, axis=2) - 1).min(axis=2),
            index=c.index[n - 1 :],
            columns=c.columns,
        ).reindex(c.index)
    f["volume20"] = v.rolling(20).mean()
    f["value20"] = value.rolling(20).mean()
    f["vz"] = (v - f["volume20"]) / v.rolling(20).std()
    f["amihud"] = (r.abs() / value * 1e9).rolling(20).mean()
    f["rsi"] = 100 * c.diff().clip(lower=0).rolling(14).sum() / c.diff().abs().rolling(14).sum()
    f["macd"] = (c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()) / c
    f["boll"] = (c - c.rolling(20).mean()) / (2 * c.rolling(20).std())
    for n in [20, 60]:
        f["ma" + str(n)] = c / c.rolling(n).mean() - 1
    a = x.loc[x.eligible, KEY + ["sector", "ret"]].merge(
        pd.DataFrame({k: v.stack(future_stack=True) for k, v in f.items()}).reset_index(),
        on=KEY,
        validate="1:1",
    )
    a = a.replace([np.inf, -np.inf], np.nan)
    by = a.groupby(["date", "sector"])
    a["sector_momentum"] = by.r20.transform("mean")
    a["sector_volatility"] = by.vol20.transform("mean")
    a["relative"] = a.r20 - a.sector_momentum
    a["strength"] = by.r20.rank(pct=True)
    a["momentum"] = a.r60
    return a


def normalize(a):
    df = a[STOCK]
    by = df.groupby(a.date)
    z = df.clip(
        by.quantile(0.01).reindex(a.date).set_axis(df.index),
        by.quantile(0.99).reindex(a.date).set_axis(df.index),
    )
    g = z.groupby(a.date)
    z = (z - g.transform("mean")) / g.transform("std").replace(0, np.nan)
    z = z.where(by.transform("count") >= 5)
    return a.drop(columns=STOCK).join(z).join(by.rank(pct=True).add_prefix("rank_"))


def targets(x, h):
    g = x.groupby("ticker")
    entry = g.adj_close.shift(-1)
    end = g.adj_close.shift(-1 - h)
    a = x[KEY].copy()
    a["signal_date"] = x.date
    a["feature_available_at"] = (x.date + pd.Timedelta(hours=17)).dt.tz_localize("Asia/Ho_Chi_Minh")
    a["execution_date"] = a["label_start_date"] = g.date.shift(-1)
    a["label_end_date"] = g.date.shift(-1 - h)
    a["target_return"] = (end / entry - 1).where(
        g.tradable.shift(-1).eq(True) & g.tradable.shift(-1 - h).eq(True)
    )
    a = a[x.eligible].copy()
    r = a.groupby("date").target_return
    a["target_rank"] = r.rank(pct=True)
    a["target_class"] = (
        (r.rank(ascending=False) <= np.ceil(0.3 * r.transform("count")))
        .astype(float)
        .where(a.target_return.notna())
    )
    a["horizon"] = h
    return a


def split(a, start, rolling=False):
    end = pd.Timestamp(start)
    train = a.date.lt(end) & a.label_end_date.lt(end) & a.target_return.notna()
    if rolling:
        train &= a.date.ge(end - pd.DateOffset(years=2))
    require(not (a.loc[train, "label_end_date"] >= end).any(), "overlap")
    return train

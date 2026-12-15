"""Available Alpha universe, fixed historical market controls, no membership gate."""

from src.vnresearch.utilization import BASE, P, STOCK as STOCK, PRICE, LIQ, RISK
from src.vnresearch import data, models, features, portfolio, evaluation, verify
from src.vnresearch.audit import ALPHA, TRUNG, PROC, KEY, sha, dump
from pathlib import Path
from decimal import Decimal
import pandas as pd
import numpy as np
import json, shutil

QC = Path("qc")
OUT = Path("outputs/available-v2")


def extreme_returns(close, previous):
    """Compare adjacent adjusted marks in decimal units, including the exact 10% boundary."""
    valid = close.notna() & previous.gt(0)
    result = pd.Series(False, index=close.index)
    current = close[valid].astype(str).map(Decimal)
    prior = previous[valid].astype(str).map(Decimal)
    result.loc[valid] = (current - prior).abs() * 10 > prior
    return result


def inventory():
    x = pd.read_parquet(PROC / "stock_daily_core_clean.parquet")
    calendar = x.date.unique()
    rows = []
    obs = []
    for root in [ALPHA, TRUNG / "quant_research_data"]:
        for f in sorted(root.glob("01_stock*/*.parquet")):
            a = pd.read_parquet(f)
            t = f.stem.upper()
            assert t in set(x.ticker) and t.isalnum()
            z = a[["datetime", "close", "volume"]].rename(
                columns={"datetime": "date", "close": "alpha_close", "volume": "alpha_volume"}
            )
            z["ticker"] = t
            z.date = z.date.astype("datetime64[ns]")
            valid = (
                (z.alpha_close > 0)
                & (z.alpha_volume >= 0)
                & z.date.isin(calendar)
                & ~z.duplicated(KEY, keep=False)
            )
            bad = (a.high < a[["open", "low", "close"]].max(axis=1)) | (
                a.low > a[["open", "close"]].min(axis=1)
            )
            adj = "orig" not in f.parent.name
            if root == ALPHA and not adj:
                obs.append(z[valid])
            rows.append(
                dict(
                    ticker=t,
                    path=str(f),
                    sha256=sha(f),
                    adjusted_subset=adj,
                    rows=len(z),
                    start=z.date.min(),
                    end=z.date.max(),
                    duplicate_dates=z.date.duplicated().sum(),
                    invalid=len(z) - valid.sum(),
                    bad_range=bad.sum(),
                    missing_sessions=len(set(calendar) - set(z.date)),
                    instrument="equity",
                    venue="VN30 roster union, historical trading venue unverified",
                    sector=x[x.ticker == t].sector.iloc[0],
                )
            )
    inv = pd.DataFrame(rows)
    inv["duplicate_content"] = inv.sha256.duplicated()
    inv.to_csv(QC / "alpha_inventory.csv", index=False)
    a = pd.concat(obs)
    x = (
        x[x.ticker.isin(a.ticker)]
        .merge(a, on=KEY, how="left", validate="1:1")
        .sort_values(KEY)
        .reset_index(drop=True)
    )
    x["alpha_return"] = x.groupby("ticker").alpha_close.pct_change(fill_method=None)
    x["raw_return"] = x.groupby("ticker").close.pct_change(fill_method=None)
    x["extreme"] = extreme_returns(x.adj_close, x.groupby("ticker").adj_close.shift())
    x["basis_event"] = x.daily_factor.sub(1).abs().gt(0.005)
    x["divergence"] = (x.alpha_return - x.ret).abs().gt(0.05)
    x["action_status"] = np.select(
        [x.correction.ne(1), x.extreme, x.basis_event, x.divergence],
        [
            "MWG event correction",
            "unresolved adjusted jump",
            "vendor factor proxy",
            "Alpha disagreement, separate marks",
        ],
        "no large flag",
    )
    events = x[x.basis_event | x.extreme | x.divergence | x.raw_return.abs().gt(0.1)]
    events[KEY + ["basis_event", "extreme", "divergence", "action_status"]].to_csv(
        QC / "available_event_flags.csv", index=False
    )
    events.to_parquet(OUT / "actions.parquet", index=False)
    x["action_reliable"] = (
        x.adj_close.gt(0)
        & x.factor.gt(0)
        & x.ret.notna()
        & ~x.groupby("ticker").extreme.transform(
            lambda s: s.rolling(252, min_periods=1).max().astype(bool)
        )
    )
    x = x.merge(
        pd.read_parquet(PROC / "market_features.parquet")[["date", "market_ret"]],
        on="date",
        validate="m:1",
    )
    return x


def eligibility(x, floor):
    z = x.copy()
    z["tradable"] = z.tradable & z.alpha_volume.gt(0)
    return (
        data.dynamic(z, floor)
        & z.groupby("ticker").tradable.transform(lambda s: s.rolling(60).sum().eq(60))
        & ~z.invalid_range
    )


def execute(out, x, a, specs):
    cfg = json.loads((BASE / "run.json").read_text())["config"]
    a.to_parquet(out / "design.parquet", index=False)
    labels = {h: features.targets(x, h) for h in (5, 20)}
    for h, v in labels.items():
        v.to_parquet(out / f"targets{h}.parquet", index=False)
    shutil.copyfile(BASE / "regimes.parquet", out / "regimes.parquet")
    p = models.train(a, labels, cfg, out, specs)
    evaluation.evaluate(p, out, cfg)
    evaluation.explain(a, p, labels[20], cfg, out)
    portfolio.portfolios(p, x, pd.read_parquet(PROC / "market_features.parquet"), cfg, out)
    print(verify.verify(out))
    dump(
        out / "manifest.json",
        dict(parent=data.check_gate(), specs=specs, artifacts=data.digest_map(out.glob("*.*"))),
    )
    return p


def run():
    data.check_gate()
    OUT.mkdir()
    x = inventory()
    m = pd.read_parquet(PROC / "market_features.parquet")
    states = pd.read_parquet(BASE / "regimes.parquet")
    for floor, out in [(5e9, OUT), (20e9, OUT / "stress")]:
        out.mkdir(exist_ok=True)
        x["eligible"] = eligibility(x, floor)
        x.to_parquet(out / "panel.parquet", index=False)
        a = models.assemble(features.normalize(features.stock_features(x)), m, states)
        names = "global soft momentum raw raw_soft price liquid risk".split()
        specs = {n: models.variants({"full": True})[n] for n in names}
        if out == OUT:
            specs.update(
                price_soft=PRICE + P, liquid_soft=PRICE + LIQ + P, risk_soft=PRICE + LIQ + RISK + P
            )
        else:
            specs = {k: specs[k] for k in ["global", "soft", "momentum"]}
        execute(out, x, a, specs)


if __name__ == "__main__":
    run()

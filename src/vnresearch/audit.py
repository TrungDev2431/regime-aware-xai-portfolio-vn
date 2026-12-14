"""Audit source files independently of historical contributor reports."""

from pathlib import Path
import json, hashlib
import pandas as pd
import numpy as np

ALPHA = Path("quant_research_data")
SNAP = Path("data/snapshots")
TRUNG = SNAP / "Trung/data"
SUP = Path("data/raw_external/cafef")
PROC = Path("data/processed")
QC = Path("qc")
KEY = ["date", "ticker"]


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, default=str, sort_keys=True) + "\n")


def alpha(name):
    return pd.read_parquet(ALPHA / (name + ".parquet")).rename(columns={"datetime": "date"})


def files():
    return sorted(
        p
        for root in (SNAP, ALPHA, SUP)
        for p in root.rglob("*")
        if p.suffix in {".csv", ".parquet", ".json"} and not p.name.startswith("package")
    )


def read(p):
    if p.suffix == ".parquet":
        x = pd.read_parquet(p)
        return x.reset_index() if isinstance(x.index, pd.DatetimeIndex) else x
    if p.suffix == ".csv":
        return pd.read_csv(p)
    j = json.loads(p.read_text(encoding="utf-8-sig"))
    if "payload" in j:
        return pd.DataFrame(j["payload"]["Data"])
    return pd.DataFrame(j) if isinstance(j, list) else pd.DataFrame([j])


def inventory():
    pins = json.loads(Path("config/sources.json").read_text())
    rows = []
    for p in files():
        x = read(p)
        path = str(p)
        branch = (
            p.parts[2] if SNAP in p.parents else ("workspace" if ALPHA in p.parents else "CafeF web")
        )
        t = next((c for c in ["ticker", "stock", "Symbol"] if c in x), None)
        dt = next(
            (
                c
                for c in ["date", "datetime", "Ngay", "period_end", "available_date", "ex_date"]
                if c in x
            ),
            None,
        )
        date = (
            pd.to_datetime(x[dt], errors="coerce", dayfirst=dt == "Ngay")
            if dt
            else pd.Series(dtype="datetime64[ns]")
        )
        key = [
            c for c in (dt, t, "code" if "code" in x else None, "time" if "time" in x else None) if c
        ]
        if "Chi_tieu" in x:
            key = ["Chi_tieu"]
        ndup = int(x.duplicated(key).sum()) if key else None
        isprice = "cafef_prices/" in path or p.name.startswith("PriceHistory")
        isstock = "01_stock_" in path
        isfund = branch == "Trung" and not isprice and "quant_research_data" not in path
        status = (
            "BLOCKED"
            if isfund
            else "REQUIRES_REPAIR"
            if ndup or "weight_vn30" in path or p.stem == "vnindex"
            else "VERIFIED_WITH_LIMITATIONS"
        )
        source = (
            "Alpha"
            if "quant_research_data" in path
            else "CafeF"
            if isprice or SUP in p.parents
            else branch
        )
        rows.append(
            dict(
                path=path,
                source=source,
                branch=branch,
                commit=pins.get(branch),
                sha256=sha(p),
                rows=len(x),
                tickers=x[t].nunique() if t else 1 if isstock or "Quarterly" in path else None,
                start=date.min(),
                end=date.max(),
                unparsed=date.isna().sum(),
                candidate_key="+".join(key) or "unknown",
                duplicates=ndup,
                schema=json.dumps({str(k): str(v) for k, v in x.dtypes.items()}, ensure_ascii=False),
                missing=int(x.isna().sum().sum()),
                nulls=json.dumps(
                    {str(k): int(v) for k, v in x.isna().sum().items() if v}, ensure_ascii=False
                ),
                units="raw thousand VND or index points"
                if p.name.startswith("PriceHistory")
                else "VND; shares; billion VND"
                if isprice
                else "shares and VND"
                if p.name.startswith("GDKhoi")
                else "Alpha vendor scale"
                if isstock
                else "field dependent / unverified",
                adjustment="raw and vendor adjusted"
                if isprice
                else "empirical"
                if "01_stock_vn30/" in path
                else "unknown vendor basis"
                if isstock
                else "n/a",
                availability="session close assumed" if isprice or isstock else "unverified",
                limitation_use="quarantine inherited derived data or regulatory lag"
                if isfund
                else "prices subject to reconciliation"
                if isprice
                else "evidence only"
                if branch in pins or isstock
                else "see data dictionary and gate",
                status=status,
            )
        )
    inv = pd.DataFrame(rows)
    inv.to_csv(QC / "dataset_inventory.csv", index=False)
    inv[["path", "rows", "tickers", "start", "end", "missing", "duplicates", "status"]].to_csv(
        QC / "data_coverage.csv", index=False
    )
    inv[inv.path.str.contains("03_index_global|04_commodity|05_macro")].to_csv(
        QC / "macro_external_qc.csv", index=False
    )
    return inv


def bad_ohlc(x):
    return (
        (x[["open", "close"]].max(axis=1) > x.high)
        | (x[["open", "close"]].min(axis=1) < x.low)
        | (x[["open", "high", "low", "close"]] <= 0).any(axis=1)
    )


def audit_alpha(cal):
    events = alpha("_transition_events")
    fixes = pd.read_csv(ALPHA / "_transition_fixes.csv", parse_dates=["date"])
    events = events.merge(fixes, on=KEY, how="outer", validate="1:1", indicator=True)
    audit = []
    for p in sorted((ALPHA / "01_stock_vn30_orig_unadjusted").glob("*.parquet")):
        t = p.stem
        x = pd.read_parquet(p).set_index("datetime").sort_index()
        require(x.index.is_unique and t.isalnum() and len(t) == 3, t)
        f = fixes[fixes.ticker == t].set_index("date").factor
        m = f.reindex(x.index, fill_value=1.0).shift(-1, fill_value=1.0)[::-1].cumprod()[::-1]
        adj = ALPHA / "01_stock_vn30" / p.name
        y = pd.read_parquet(adj).set_index("datetime") if adj.exists() else x
        require(
            x.index.difference(y.index).equals(f.index.sort_values()) and y.index.is_unique,
            t + " drops",
        )
        for col in ["open", "high", "low", "close"]:
            require(
                np.allclose((x[col] * m).loc[y.index], y[col], rtol=0.00005 * len(f) / 0.5 + 1e-10),
                t + " adjusted " + col,
            )
        require(
            np.allclose((x.volume / m).loc[y.index], y.volume, rtol=0.00005 * len(f) / 0.5 + 1e-10),
            t + " volume",
        )
        sessions = cal[(cal >= x.index.min()) & (cal <= x.index.max())]
        audit.append(
            dict(
                ticker=t.upper(),
                rows=len(x),
                available_start=x.index.min(),
                available_end=x.index.max(),
                missing_days=len(sessions.difference(x.index)),
                missing_pct=1 - len(sessions.intersection(x.index)) / len(sessions),
                off_calendar=len(x.index.difference(cal)),
                zero_volume=(x.volume == 0).sum(),
                zero_value=(x.value == 0).sum(),
                negative=((x.volume < 0) | (x.value < 0)).sum(),
                min_price=x.low.min(),
                max_price=x.high.max(),
                invalid=bad_ohlc(x).sum(),
                extreme=x.close.pct_change(fill_method=None).abs().gt(0.1).sum(),
                adjusted_rows=len(y),
                price_status="empirical_adjusted" if adj.exists() else "vendor basis unknown",
                source=str(p),
            )
        )
        mask = events.ticker.eq(t)
        events.loc[mask, "first_bar"] = events.loc[mask, "date"].eq(x.index.min())
    a = pd.DataFrame(audit)
    a.to_csv(QC / "alpha_market_inventory.csv", index=False)
    a.to_parquet(PROC / "stock_master_alpha.parquet", index=False)
    require(
        (events.factor.notna() | events.first_bar.eq(True)).all()
        and not events._merge.eq("right_only").any(),
        "unexplained adjustment",
    )
    events.ticker = events.ticker.str.upper()
    return events.rename(columns={"factor": "empirical_factor"})


def accounting():
    x = pd.read_parquet(TRUNG / "processed/fundamental_pit.parquet")
    x["balance_error"] = (
        (x.total_assets - x.total_liabilities - x.total_equity) / x.total_assets.replace(0, np.nan)
    ).abs()
    x["late_or_invalid"] = x.available_date.le(x.period_end)
    x["duplicate"] = x.duplicated(["ticker", "period_end"], keep=False)
    x["fiscal_mismatch"] = x.period_end.dt.to_period("Q").astype(str).ne(x.fiscal_period)
    x["bad_identity"] = x.balance_error.gt(0.001)
    x["cash_residual"] = x.cfo + x.cfi + x.cff - x.net_cash_flow
    v = pd.read_parquet(TRUNG / "processed/valuation_pit.parquet")
    out = x.groupby(["statement_type", "date_source"]).agg(
        rows=("ticker", "size"),
        tickers=("ticker", "nunique"),
        duplicate=("duplicate", "sum"),
        mismatch=("fiscal_mismatch", "sum"),
        invalid_dates=("late_or_invalid", "sum"),
        identities=("balance_error", "count"),
        bad=("bad_identity", "sum"),
        median_abs_cash_residual=(
            "cash_residual",
            lambda s: s.abs().median() if s.notna().any() else np.nan,
        ),
        shares=("shares_outstanding", "count"),
    )
    out.to_csv(QC / "fundamental_qc.csv")
    return dict(
        fiscal_rows=len(x),
        date_source=x.date_source.value_counts().to_dict(),
        valuation_rows=len(v),
        cap_disagreements=int(
            ((v.close_unadjusted * v.shares_outstanding - v.market_cap).abs() > 1).sum()
        ),
        valuation_early=int(v.available_date.gt(v.date).sum()),
    )

"""Point-in-time VN30 research data, with separate execution and return bases."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from .audit import (
    KEY,
    ALPHA,
    SUP,
    TRUNG,
    PROC,
    QC,
    alpha,
    read,
    require,
    bad_ohlc,
    sha,
    dump,
    files,
    audit_alpha,
    accounting,
    inventory,
)

PANEL = Path("data/research/research_panel_core.parquet")
GATE = QC / "FINAL_QC_REPORT.json"
MANIFEST = QC / "DATA_v1.0.json"
OHLC = ["open", "high", "low", "close"]


def save(x, name):
    key = KEY if "ticker" in x else ["date"]
    require(not x.duplicated(key).any() and not x[key].isna().any().any(), name)
    x.to_parquet(PROC / (name + ".parquet"), index=False)


def asof(left, right, release, by=None, days=7):
    """Date-only observations first enter on a strictly later session."""
    require(not right.duplicated(([by] if by else []) + [release]).any(), "ambiguous releases")
    return pd.merge_asof(
        left.sort_values("date"),
        right.sort_values(release),
        left_on="date",
        right_on=release,
        by=by,
        allow_exact_matches=False,
        tolerance=pd.Timedelta(days=days),
    )


def membership(cal, rosters):
    require(
        rosters.effective_from.is_unique and rosters.effective_from.is_monotonic_increasing,
        "intervals",
    )
    names = rosters.tickers.str.split()
    require(names.map(lambda a: len(a) == len(set(a)) == 30).all(), "roster")
    grid = pd.MultiIndex.from_product([cal, sorted(set(names.explode()))], names=KEY).to_frame(
        index=False
    )
    current = pd.merge_asof(
        grid, rosters[["effective_from", "tickers"]], left_on="date", right_on="effective_from"
    )
    require(current.tickers.notna().all(), "uncovered session")
    current["index_member"] = [t in a.split() for t, a in zip(current.ticker, current.tickers)]
    return current.drop(columns="tickers")


def public(feed):
    paths = sorted(SUP.glob(feed + "_*.json"))
    if not paths:
        return pd.DataFrame()
    x = pd.concat(map(read, paths), ignore_index=True).rename(columns={"Symbol": "ticker"})
    x["date"] = pd.to_datetime(x.Ngay, format="%d/%m/%Y")
    x = x[x.date.dt.year.between(2018, 2024)]
    cols = ["GiaDongCua", "GiaDieuChinh"] if feed == "PriceHistory" else ["GtMua", "GtBan"]
    require(not x.groupby(KEY)[cols].nunique().gt(1).any().any(), "conflicting supplement")
    if feed == "PriceHistory":
        conflict = x.groupby(KEY).KhoiLuongKhopLenh.transform("nunique").gt(1)
        x.loc[conflict, ["KhoiLuongKhopLenh", "GiaTriKhopLenh"]] = np.nan
    return x.drop_duplicates(KEY).sort_values(KEY)


def quotes(grid, q):
    raw = pd.concat(
        [pd.read_parquet(p) for p in sorted((TRUNG / "raw/cafef_prices").glob("*.parquet"))],
        ignore_index=True,
    )
    raw = raw.rename(columns={**{c + "_unadjusted": c for c in OHLC}, "close_adjusted": "vendor_adj"})
    raw.date = raw.date.astype("datetime64[ns]")
    raw["source"] = "Trung/CafeF"
    new = q.rename(
        columns=dict(
            GiaDongCua="close",
            GiaDieuChinh="vendor_adj",
            GiaMoCua="open",
            GiaCaoNhat="high",
            GiaThapNhat="low",
            KhoiLuongKhopLenh="volume",
            GiaTriKhopLenh="value",
        )
    ).copy()
    new[OHLC + ["vendor_adj"]] *= 1000
    new["source"] = "CafeF supplement"
    new = new[new.ticker.isin(grid.ticker)]
    both = raw.merge(new, on=KEY, validate="1:1")
    require(
        np.allclose(both.close_x, both.close_y) and np.allclose(both.vendor_adj_x, both.vendor_adj_y),
        "supplement mismatch",
    )
    x = pd.concat([raw, new[raw.columns]], ignore_index=True).drop_duplicates(KEY)
    x = grid.merge(x, on=KEY, how="left", validate="1:1")
    x["trading_value"] = x.pop("value") * 1e9
    x["invalid_range"] = bad_ohlc(x)
    x.loc[x.invalid_range, ["open", "high", "low"]] = np.nan
    x["tradable"] = x.volume.gt(0) & x.close.gt(0) & x.trading_value.gt(0)
    x["listing_status"] = np.where(x.tradable, "observed trading", "unknown")
    # Vendor omits both components of the 30 August ex-date.
    ex = x.ticker.eq("MWG") & x.date.eq("2021-08-30")
    prev = x.groupby("ticker").close.shift()
    require(
        ex.sum() == 1 and prev[ex].iloc[0] == 164500 and x.close[ex].iloc[0] == 110600,
        "review MWG basis",
    )
    x["correction"] = 1.0
    x.loc[ex, "correction"] = 1.5 * prev[ex] / (prev[ex] - 500)
    x["adj_close"] = x.vendor_adj * x.groupby("ticker").correction.cumprod()
    x["factor"] = x.adj_close / x.close
    for c in OHLC:
        x["adj_" + c] = x[c] * x.factor
    x["price_status"] = "vendor_adjusted_proxy"
    x["ret"] = x.groupby("ticker").adj_close.pct_change(fill_method=None)
    x["daily_factor"] = x.groupby("ticker").factor.shift() / x.factor
    x["extreme"] = x.ret.abs().gt(0.10)
    x["eligible"] = (
        x.index_member
        & x.tradable
        & x.groupby("ticker").tradable.transform(lambda s: s.rolling(60).sum().eq(60))
        & ~x.groupby("ticker").extreme.transform(
            lambda s: s.rolling(252, min_periods=1).max().astype(bool)
        )
    )
    sec = alpha("06_universe/sector_mapping")
    sec.ticker = sec.ticker.str.upper()
    x = x.merge(sec, on="ticker", how="left", validate="m:1")
    x["sector"] = x.sector.fillna("Unclassified")
    weights = alpha("06_universe/weight_vn30").rename(columns={"stock": "ticker"})
    x = x.merge(weights[KEY + ["weight_percent"]], on=KEY, how="left", validate="1:1")
    x["weight"] = x.pop("weight_percent") / 100
    require(
        x.weight.count() == len(weights) and x.loc[x.weight.notna(), "index_member"].all(),
        "membership contradiction",
    )
    return x


def dynamic(x, min_value):
    # Candidate filter only. Source representativeness still needs a separate gate.
    r = x.groupby("ticker")
    history = r.cumcount().ge(251)
    coverage = r.tradable.transform(lambda s: s.rolling(252).mean())
    liquid = r.trading_value.transform(lambda s: s.rolling(20).median())
    return (
        history
        & coverage.ge(0.95)
        & liquid.ge(min_value)
        & x.tradable
        & x.action_reliable
        & ~x.extreme
    )


def aggregates(x):
    def wide(col):
        return x.pivot(index="date", columns="ticker", values=col)

    e = wide("eligible")
    close = wide("adj_close")
    r = wide("ret").where(e)
    up = r.gt(0).sum(axis=1)
    b = pd.DataFrame(
        dict(
            advances=up, declines=r.lt(0).sum(axis=1), positive=up / r.count(axis=1), n=e.sum(axis=1)
        )
    )
    b["ad_ratio"] = up / b.declines.replace(0, np.nan)
    for n in [20, 50, 200]:
        ma = close.rolling(n).mean()
        b[f"above{n}"] = close.gt(ma).where(e & ma.notna()).mean(axis=1)
    c = pd.DataFrame(
        dict(
            mean_ret=r.mean(axis=1),
            median_ret=r.median(axis=1),
            dispersion=r.std(axis=1),
            skew=r.skew(axis=1),
            liquidity=wide("trading_value").where(e).median(axis=1),
        )
    )
    corr = []
    for i in range(len(r)):
        block = r.iloc[max(0, i - 19) : i + 1].corr(min_periods=20).values
        vals = block[np.triu_indices_from(block, k=1)]
        corr.append(np.nanmean(vals) if np.isfinite(vals).any() else np.nan)
    c["corr20"] = corr
    save(b.reset_index(), "market_breadth")
    save(c.reset_index(), "cross_sectional")
    return b.join(c).reset_index()


def external(cal):
    out = pd.DataFrame({"date": cal})
    for name, path, col in [
        ("fx", "05_macro/fx_usdvnd", "rate"),
        ("on", "05_macro/rate_lsqd", "rate"),
        ("sp", "03_index_global/sp500", "close"),
        ("dxy", "03_index_global/dxy", "close"),
        ("dji", "03_index_global/dji", "close"),
    ]:
        raw = alpha(path)[["date", col]].sort_values("date")
        raw = raw[raw.date.dt.dayofweek < 5].rename(columns={"date": name + "_obs", col: name})
        raw[name + "_obs"] = raw[name + "_obs"].astype("datetime64[ns]")
        out = asof(out, raw, name + "_obs")
        out[name + "_change"] = (
            out[name].diff() if name == "on" else out[name].pct_change(fill_method=None)
        )
        out[name + "_vol"] = out[name + "_change"].rolling(20).std()
    save(out, "external_market_features")
    save(out[["date", "on_obs", "on", "on_change", "on_vol"]], "rates")
    return out


def market(cal, x, q):
    m = aggregates(x)
    vn30 = q[q.ticker.eq("VN30INDEX")].set_index("date").reindex(m.date).GiaDieuChinh
    print("VN30 gaps", vn30[vn30.isna()].index[:10])
    m["vn30"] = vn30.combine_first(cal).values
    index = alpha("02_index_vn/vnindex").set_index("date").reindex(m.date)
    idx = q[q.ticker.eq("VNINDEX")].set_index("date").reindex(m.date)
    active = index.volume.gt(0) & idx.GiaDongCua.notna()
    delta = (index.close - idx.GiaDongCua).abs()
    print("index pairs", active.sum(), delta[active].describe().to_dict())
    require(
        active.sum() > 1500 and delta[active].median() / idx.GiaDongCua.median() < 0.003,
        "index scale",
    )
    idx.loc["2024-05-17", "GiaDongCua"] = 1273.11  # FHSC daily bulletin
    idx.loc["2024-05-17", "GiaTriKhopLenh"] = 23074.0
    m["vnindex"] = idx.GiaDongCua.combine_first(index.close.where(index.volume.gt(0))).values
    m["market_volume"] = idx.KhoiLuongKhopLenh.combine_first(
        index.volume.where(index.volume.gt(0))
    ).values
    m["market_value"] = idx.GiaTriKhopLenh.values * 1e9
    m["market_ret"] = m.vnindex.pct_change(fill_method=None)
    m["trend"] = m.vnindex.pct_change(20, fill_method=None)
    m["drawdown"] = m.vnindex / m.vnindex.cummax() - 1
    for n in (20, 60):
        m[f"mvol{n}"] = m.market_ret.rolling(n).std()
    v = m.market_volume.rolling(20)
    m["volume_z"] = (m.market_volume - v.mean()) / v.std()
    m = m.merge(external(m.date), on="date", validate="1:1")
    flow = public("GDKhoiNgoai")
    if not flow.empty:
        f = flow[flow.ticker.eq("VNINDEX") & flow.date.isin(m.date)].copy()
        f["net_value"] = f.GtMua - f.GtBan
        f["net_volume"] = f.KLMua - f.KLBan
        f["ratio"] = f.net_value / f.date.map((idx.GiaTriKhopLenh + idx.GtThoaThuan) * 1e9).replace(
            0, np.nan
        )
        print(
            "flow audit",
            len(f),
            f.ratio.describe().to_dict(),
            (f.net_value - f.GTDGRong).abs().max(),
            (f.net_volume - f.KLGDRong).abs().max(),
        )
        f.loc[f.ratio.abs() > 1, "ratio"] = np.nan
        if (
            len(f) > 0.5 * len(m)
            and (f[["GtMua", "GtBan", "KLMua", "KLBan"]] >= 0).all().all()
            and np.allclose(f.net_value, f.GTDGRong, atol=1)
            and np.allclose(f.net_volume, f.KLGDRong)
        ):
            f = f.set_index("date").reindex(m.date).reset_index()
            f["flow_z"] = (f.ratio - f.ratio.rolling(20).mean()) / f.ratio.rolling(20).std()
            f["ticker"] = "VNINDEX"
            save(f, "foreign_flow")
            m = asof(
                m,
                f[["date", "flow_z", "ratio"]].rename(columns={"date": "flow_obs"}),
                "flow_obs",
                days=5,
            )
    return m


def reconcile(events, x):
    e = events.merge(
        x[KEY + ["daily_factor", "ret", "source"]].rename(columns={"ret": "proxy_return"}),
        on=KEY,
        how="left",
        validate="1:1",
    )
    e["event_type"] = np.where(
        e.first_bar.eq(True), "first observation", "Alpha transition, cause unidentified"
    )
    e["official_factor"] = np.nan
    e["final_factor"] = e.daily_factor
    e["status"] = np.where(e.daily_factor.notna(), "empirical_fallback", "unresolved")
    e["confidence"] = "vendor proxy only"
    e.to_csv(QC / "transition_reconciliation.csv", index=False)
    x.loc[
        (x.daily_factor - 1).abs().gt(0.005) | x.extreme,
        KEY + ["daily_factor", "correction", "ret", "index_member"],
    ].to_csv(QC / "factor_changes.csv", index=False)


def build():
    PROC.mkdir(exist_ok=True, parents=True)
    PANEL.parent.mkdir(exist_ok=True, parents=True)
    idx = alpha("02_index_vn/vn30").set_index("date").close.sort_index()
    idx.index = idx.index.astype("datetime64[ns]")
    require(idx.index.is_unique and idx.gt(0).all(), "VN30")
    grid = membership(idx.index, pd.read_csv("config/membership.csv", parse_dates=["effective_from"]))
    q = public("PriceHistory")
    x = quotes(grid, q)
    reconcile(audit_alpha(idx.index), x)
    u = x[
        KEY + ["index_member", "eligible", "effective_from", "weight", "tradable", "listing_status"]
    ]
    save(u, "universe_vn30_daily")
    save(x, "stock_daily_core_clean")
    m = market(idx, x, q)
    save(m, "market_features")
    x.merge(m, on="date", how="left", validate="m:1").to_parquet(PANEL, index=False)
    issues = x.loc[
        x.invalid_range | x.extreme | (~x.tradable & x.index_member),
        KEY + ["invalid_range", "extreme", "tradable", "index_member"],
    ]
    issues.to_csv(QC / "DATA_ISSUES.csv", index=False)
    print(
        "Missing members",
        x.loc[x.index_member & ~x.tradable, KEY].head(30),
        "extreme members",
        x[x.extreme & x.index_member][KEY + ["ret"]],
    )
    print(m.isna().sum().to_dict(), x.eligible.sum())


def code_inputs():
    return [
        Path("config/membership.csv"),
        Path("config/sources.json"),
        Path(__file__),
        Path(__file__).with_name("audit.py"),
        Path("scripts/supplement.py"),
        Path("scripts/snapshot.py"),
    ]


def digest_map(paths):
    return {str(p.resolve().relative_to(Path.cwd())): sha(p) for p in paths}


def freeze():
    dump(GATE, {"core": "BLOCKED", "reason": "incomplete or failed checks"})
    inv = inventory()
    before = digest_map(files())
    build()
    x = pd.read_parquet(PANEL)
    m = pd.read_parquet(PROC / "market_features.parquet")
    raw = inv[inv.path.str.startswith("quant_research_data/")]
    duplicate = inv[inv.path.str.startswith(str(TRUNG / "quant_research_data/"))]
    dates = x.groupby("date")
    member = x[x.index_member]
    checks = dict(
        raw_unchanged=before == digest_map(files()),
        shared_snapshot=set(duplicate.sha256) <= set(raw.sha256),
        unique=not x.duplicated(KEY).any() and len(x) == len(m) * x.ticker.nunique(),
        membership=dates.index_member.sum().eq(30).all()
        and (~x.eligible | x.index_member & x.tradable).all(),
        active_coverage=member.tradable.mean() > 0.99 and dates.eligible.sum().iloc[60:].min() >= 20,
        finite_prices=x.loc[x.eligible, ["close", "adj_close", "factor", "volume", "trading_value"]]
        .gt(0)
        .all()
        .all(),
        ranges=not bad_ohlc(x.dropna(subset=OHLC)).any()
        and not bad_ohlc(x[["adj_" + c for c in OHLC]].dropna().set_axis(OHLC, axis=1)).any(),
        returns=member.ret.abs().max() < 0.10 and x.loc[x.eligible, "ret"].notna().all(),
        benchmarks=m[["vnindex", "vn30"]].gt(0).all().all()
        and m[["vnindex", "vn30"]].pct_change(fill_method=None).abs().max().max() < 0.12,
        lags=all((m[c].isna() | (m[c] < m.date)).all() for c in m.filter(regex="_obs$")),
        market_state=m[["positive", "dispersion", "corr20", "liquidity", "market_value"]]
        .iloc[80:]
        .notna()
        .all()
        .all(),
        universe_calendar=m.date.is_monotonic_increasing
        and m.date.is_unique
        and m.date.dt.dayofweek.lt(5).all(),
        time_range=m.date.min() == pd.Timestamp("2018-01-02")
        and m.date.max() == pd.Timestamp("2024-12-31"),
    )
    checks = {k: bool(v) for k, v in checks.items()}
    report = dict(
        core="PASS_WITH_LIMITATIONS" if all(checks.values()) else "BLOCKED",
        checks=checks,
        accounting=accounting(),
        statuses=dict(
            expanded="MISSING",
            fundamental="BLOCKED",
            valuation="BLOCKED",
            macro_vintages="MISSING",
            full_weights="INSUFFICIENT_COVERAGE",
            official_actions="BLOCKED",
            foreign_market="VERIFIED_WITH_LIMITATIONS" if "ratio" in m else "BLOCKED",
            foreign_stock="MISSING",
            sector_pit="BLOCKED",
        ),
        dates=len(m),
        members=member.ticker.nunique(),
        eligible_rows=int(x.eligible.sum()),
        missing_member_quotes=int((~member.tradable).sum()),
        invalid_ranges=int(x.invalid_range.sum()),
        proxy_max_abs_member_return=float(member.ret.abs().max()),
        sparse_weights=int(x.weight.count()),
    )
    print(report)
    dump(GATE, report)
    require(all(checks.values()), "Core gate blocked")
    manifest = dict(
        version="DATA v1.0",
        schema="1.0",
        sources=json.loads(Path("config/sources.json").read_text()),
        inputs=before,
        processing=digest_map(code_inputs()),
        period=[str(m.date.min()), str(m.date.max())],
        limitations="Proxy returns, partial weights, no vintage or total-return certification. See docs/DATA_LIMITATIONS.md.",
        rules=dict(history=60, extreme_quarantine=252, threshold=0.1, external_max_days=7),
        products=digest_map(
            [
                PANEL,
                GATE,
                QC / "DATA_ISSUES.csv",
                QC / "dataset_inventory.csv",
                QC / "transition_reconciliation.csv",
                *PROC.glob("*.parquet"),
            ]
        ),
    )
    dump(MANIFEST, manifest)


def check_gate():
    require(json.loads(GATE.read_text())["core"] in ("PASS", "PASS_WITH_LIMITATIONS"), "blocked")
    f = json.loads(MANIFEST.read_text())
    require(
        f["processing"] == digest_map(code_inputs()) and f["inputs"] == digest_map(files()),
        "changed inputs, rerun freeze-data",
    )
    require(all(sha(p) == v for p, v in f["products"].items()), "damaged freeze")
    return sha(MANIFEST)

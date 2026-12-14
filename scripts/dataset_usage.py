"""Trace source files to eligible model inputs. Run with python -m scripts.dataset_usage."""

import json, re
import numpy as np
from pathlib import Path
import pandas as pd
from src.vnresearch.audit import read, sha
from src.vnresearch.features import STATE

doc = Path("docs/audit")
models = pd.read_csv(doc / "MODEL_FEATURE_USAGE_MATRIX.csv").set_index("experiment_id")
panel = pd.read_parquet("outputs/extended-v11/panel.parquet")
web = panel.loc[panel.source == "CafeF supplement"]
manifest = json.load(open("qc/DATA_v1.0.json"))
inv = pd.read_csv("qc/dataset_inventory.csv")
assert set(manifest["inputs"]) == set(inv.path)
all_ids = set(models.index)
reg = set(models.index[models.regime.ne("none")])
enh = set(models.index[models.regime.str.startswith("expanded")])


def users(columns):
    return {n for n, v in models.features.items() if set(v.split()) & set(columns)}


market = reg | users(STATE + ["beta", "corr", "idio"])
ext = enh | users(["fx_change"])
flow = enh | users(["flow_z"])
new = enh | users(["gold_change"])
rows = []
core = "data/research/research_panel_core.parquet"
add = "outputs/extended-v11/panel.parquet"


def base(r):
    p = Path(r.path)
    assert sha(p) == r.sha256
    branch = r.branch
    path = r.path.removeprefix("data/snapshots/" + branch + "/")
    return dict(
        workstream=1,
        branch=branch,
        source_commit=r.commit if pd.notna(r.commit) else "local archive",
        original_path=path,
        local_path=r.path,
        integrated_path="",
        dataset=p.stem,
        rows=r.rows,
        tickers=r.tickers,
        start=r.start,
        end=r.end,
        schema=r.schema,
        source=r.source,
        sha256=r.sha256,
        qc_status=r.status,
        coverage=f"{r.rows} rows, {r.missing} missing cells",
        pit="unverified",
        scope="Core audit",
        processing="inventory and hash",
        imported=True,
        independent_verification="structure only",
        standardized=False,
        panel=False,
        regime="none",
        global_ml=False,
        regime_aware_ml=False,
        feature_engineering=False,
        training=False,
        oos=False,
        experiments="",
        features="",
        status="EXCLUDED_WITH_JUSTIFICATION",
        exclusion="metadata or diagnostic only",
        limitations="No economic observations selected",
    )


def use(
    d,
    ids,
    features,
    method="none",
    scope="Core",
    path=core,
    limit="Historical price proxy",
    timing="end-of-day assumption",
):
    d.update(
        scope=scope,
        panel=True,
        integrated_path=path,
        regime=method,
        features=features,
        feature_engineering=True,
        training=bool(ids - {"momentum"}),
        oos=bool(ids),
        experiments=" ".join(sorted(ids)),
        global_ml=bool(ids - reg - {"momentum"}),
        regime_aware_ml=bool(ids & reg),
        pit=timing,
        processing="selected observations transformed and joined",
        standardized=True,
        independent_verification="checked with limitations",
        status="PARTIALLY_UTILIZED",
        exclusion="",
        limitations=limit,
    )


def exclude(d, reason, status="EXCLUDED_WITH_JUSTIFICATION"):
    d.update(status=status, exclusion=reason, limitations=reason)


def periods(d, p):
    a = read(p)
    if "year" in a and "quarter" in a:
        q = [pd.Period(f"{y}Q{k}", freq="Q") for y, k in zip(a.year, a.quarter) if k in (1, 2, 3, 4)]
    else:
        q = [
            pd.Period(f"{y}Q{k}", freq="Q")
            for k, y in re.findall(r"Quý\s*([1-4])\D+(\d{4})", " ".join(a.columns))
        ]
    if q:
        d.update(start=str(min(q)), end=str(max(q)), tickers=1)


# Attribute files by dated observations, not merely by storage in the panel.
calendar = pd.Index(panel.date.unique()).sort_values()
pred = pd.read_parquet("outputs/replay-full/predictions.parquet").query("model=='global'")
training = pd.read_parquet("outputs/replay-full/targets20.parquet").query(
    "date.dt.year>=2019 and label_end_date.dt.year<2024 and target_return==target_return",
    engine="python",
)


def stock_usage(d, sym, dates):
    z = panel[panel.ticker.eq(sym)]
    ix = calendar.get_indexer(list(dates))
    eligible = set(z[z.eligible].date)
    # Include prior observations in trailing windows, and exit marks for previously eligible signals.
    diff = np.zeros(len(calendar) + 1, dtype=int)
    np.add.at(diff, np.maximum(ix - 21, 0), 1)
    np.add.at(diff, np.minimum(ix + 253, len(calendar)), -1)
    impact = set(calendar[diff.cumsum()[:-1] > 0]) & eligible
    train = impact & set(training.loc[training.ticker.eq(sym), "date"])
    test = impact & set(pred.loc[pred.ticker.eq(sym), "date"])
    states = bool(impact & set(calendar[80:]))
    ids = set()
    if states:
        ids |= reg
    if train or test:
        ids |= all_ids - {"momentum"}
    if not test and train and max(train).year < 2019:
        ids -= {"global_rolling", "soft_rolling"}
    if test:
        ids.add("momentum")
    if not train and not test and states:
        d["features"] = "regime aggregate history only"
    d.update(
        experiments=" ".join(sorted(ids)),
        global_ml=bool(ids - reg - {"momentum"}),
        regime_aware_ml=bool(ids & reg),
        training=bool(train or (states and min(impact).year < 2024)),
        oos=bool(test or (states and max(impact).year >= 2021)),
        regime="all via aggregates" if states else "none",
        stock_train_dates=len(train),
        stock_score_dates=len(test),
    )
    if not ids:
        exclude(d, "No eligible signal in the covered stock windows", "INTEGRATED_NOT_USED")
        d.update(features="grid and eligibility checks only", feature_engineering=False)
    elif not d["training"]:
        d["exclusion"] = "Test-window inputs only"
    d["coverage"] += f", {len(train)} train-window and {len(test)} test-window dates"


seen = set()
for r in inv.sort_values("path").itertuples():
    d = base(r)
    p = Path(r.path)
    name = p.stem
    if r.branch == "Trung" and r.source == "Alpha":
        if "03_index" in r.path or "04_commodity" in r.path or "05_macro" in r.path:
            d["workstream"] = 3
        peer = Path(d["original_path"].removeprefix("data/"))
        assert sha(peer) == r.sha256
        exclude(
            d,
            "Byte-identical local copy at " + str(peer) + ". See that row for downstream use",
            "VERIFIED_NOT_INTEGRATED",
        )
        d["independent_verification"] = "exact duplicate"
    elif r.branch == "Trung" and "cafef_prices/" in r.path and p.suffix == ".parquet":
        sym = name.split("_")[0]
        z = panel[(panel.ticker == sym) & (panel.source == "Trung/CafeF")]
        if z.empty:
            exclude(d, "Outside reconstructed VN30 roster")
        else:
            use(
                d,
                all_ids,
                "OHLCV, value, eligibility, adjusted returns, stock factors, market aggregates, labels",
                "all via aggregates",
            )
            d["coverage"] += f", {len(z)} mapped, {z.eligible.sum()} eligible"
            stock_usage(d, sym, z.date)
    elif r.branch == "Trung":
        d.update(workstream=2, scope="Extension")
        if (
            "/market/" in r.path
            or "/universe/" in r.path
            or "/external_inputs/" in r.path
            or name == "stock_features"
        ):
            exclude(
                d,
                "Alternative calendar, incomplete roster or derived bars superseded by independently keyed panel. TICKER_* roster is synthetic",
            )
        elif p.suffix == ".parquet":
            if "/raw/" in r.path:
                periods(d, p)
            exclude(
                d,
                "No verified original announcement and revision timestamps. Effective shares also unverified",
                "BLOCKED",
            )
            d.update(
                pit="fiscal periods or regulatory proxy only",
                processing="contributor accounting chain retained separately",
            )
            if name in ["fundamental_pit", "valuation_pit"]:
                d.update(
                    independent_verification="accounting and lag audit",
                    processing="audited under qc/fundamental_qc.csv",
                )
    elif r.branch in ["qc", "hien"]:
        d.update(workstream=4 if r.branch == "qc" else 3, scope="QC evidence")
        if name == "transition_reconciliation":
            d.update(
                independent_verification="102 matched factors", processing="compared to Alpha fixes"
            )
            exclude(
                d,
                "Matching Alpha factors are checks only. Independent vendor basis used for returns",
                "VERIFIED_NOT_INTEGRATED",
            )
        if r.branch == "hien":
            exclude(d, "QC summary only. Underlying series assessed separately against local archive")
    elif r.branch == "CafeF web":
        feed, sym = name.split("_")[:2]
        records = read(p)
        dates = pd.to_datetime(records.Ngay, format="%d/%m/%Y")
        keys = {(sym, t) for t in dates if t.year <= 2024}
        fresh = keys - seen if feed == "PriceHistory" else keys
        if feed == "PriceHistory":
            seen.update(keys)
        if feed == "GDKhoiNgoai":
            d.update(workstream=3, scope="Extension")
            if sym != "VNINDEX":
                exclude(d, "MWG probe alone gives no cross-sectional coverage")
            elif not dates.isin(panel.date).any():
                exclude(d, "Outside trading calendar")
            else:
                use(
                    d,
                    flow,
                    "ratio flow_z net_volume_ratio",
                    "expanded GMM/HMM",
                    "Extension",
                    core + " | " + add,
                    "Incomplete market flow",
                    "strict prior date",
                )
        elif sym == "VNINDEX" and dates.isin(panel.date).any():
            use(d, market | flow, "VNINDEX return, risk, volume, trend, flow denominator", "all")
        elif sym == "VN30INDEX" and dates.isin(panel.date).any():
            use(d, set(), "index benchmark only")
            d.update(
                status="INTEGRATED_NOT_USED",
                feature_engineering=False,
                oos=True,
                experiments="vn30-0",
                exclusion="benchmark only, no predictor",
            )
        else:
            selected = fresh & set(zip(web.ticker, web.date))
            if selected:
                use(
                    d,
                    all_ids,
                    "supplemental quotes, rolling features, targets and aggregates",
                    "all via aggregates",
                )
                d["coverage"] += f", {len(selected)} new grid keys"
                stock_usage(d, sym, [dt for _, dt in selected])
            else:
                exclude(
                    d,
                    "Cross-check only. No unique supplemental grid key after date and provider priority",
                )
        if sym in ("VNINDEX", "VN30INDEX") and d["panel"]:
            in_calendar = dates[dates.isin(calendar)]
            if sym == "VN30INDEX":
                d["oos"] = bool((in_calendar >= pd.Timestamp("2021-02-01")).any())
                if not d["oos"]:
                    d.update(experiments="", exclusion="Pre-inception index marks")
            else:
                d["training"] = bool(in_calendar.min().year < 2024)
                d["oos"] = bool(in_calendar.max().year >= 2021)
                if not d["training"]:
                    d["exclusion"] = "Test-window inputs only"
    elif r.branch == "workspace":
        if "01_stock" in r.path or name.startswith("_transition"):
            d.update(
                independent_verification="Alpha adjustment reconciliation",
                processing="qc/alpha_market_inventory.csv and qc/transition_reconciliation.csv",
            )
            exclude(
                d,
                "Incomplete adjusted coverage and different price basis. Audit only to avoid double adjustment",
                "VERIFIED_NOT_INTEGRATED",
            )
        elif name == "vn30":
            use(d, all_ids, "session grid, label timing, VN30 fallback", "all via calendar")
        elif name == "vnindex":
            use(
                d,
                reg | users(["volume_z"]),
                "index overlap check and volume fallback",
                "all",
                limit="Stale tail excluded",
            )
            d.update(
                training=False,
                exclusion="Only volume fallback on 17 May 2024, after final training cutoff",
            )
        elif name in ["weight_vn30", "sector_mapping"]:
            use(d, set(), "membership cross-check" if name == "weight_vn30" else "sector diagnostics")
            d.update(
                status="INTEGRATED_NOT_USED",
                feature_engineering=name == "sector_mapping",
                pit="sparse weights or static labels",
                exclusion="Diagnostic only",
                limitations="Incomplete historical mapping",
            )
        elif name in ["market_breadth", "cross_sectional"]:
            exclude(d, "1827-row legacy calendar replaced by eligible-roster aggregates")
        elif name in [
            "fx_usdvnd",
            "rate_lsqd",
            "sp500",
            "dxy",
            "dji",
            "vxx",
            "xauusd",
            "vn30f1m_raw",
        ]:
            d["workstream"] = 1 if name.startswith("vn30") else 3
            feat = dict(
                fx_usdvnd="fx_change fx_vol",
                rate_lsqd="on_change on_vol",
                sp500="sp_change",
                dxy="dxy_change",
                dji="dji_change",
                vxx="vxx_change",
                xauusd="gold_change",
                vn30f1m_raw="futures_volume_z",
            )[name]
            use(
                d,
                users(feat.split()) | enh,
                feat,
                "expanded GMM/HMM",
                "Extension",
                add if name in ["vxx", "xauusd", "vn30f1m_raw"] else core,
                "Date-only proxy, no dissemination vintage",
                "prior weekday, extra day for gold",
            )
        elif not name.startswith("_"):
            d["workstream"] = 1 if name == "vn30f1m" else 3
            exclude(
                d,
                dict(
                    vn30f1m="Unverified roll adjustments, volume differs from raw",
                    hsi="1397 flat changes, identity suspect",
                    if1="Unknown roll basis and Sundays",
                    oxy="Near zero source match rate",
                    nasdaq="Weekend rows and weak identity match",
                    xauusdt="Duplicate gold proxy with calendar padding",
                ).get(name, "2024 date shifts vary across weekdays. No reliable correction"),
            )
    rows.append(d)
for title, ws, reason in [
    ("Expanded 1921 securities", 1, "No archive"),
    ("ITA price history", 2, "Failed contributor retrieval"),
    ("Free float history", 2, "No verified time series"),
    ("Announcement vintages", 2, "Regulatory proxies only"),
    ("Security foreign flow and ownership", 3, "Only market observations and a probe"),
    ("Government bond yields", 3, "No observed curve"),
    ("Official actions and full weights", 4, "Partial evidence"),
    ("CPI PMI credit release vintages", 3, "Assumed publication dates"),
] + [
    (z.dataset, 3, "Reported by QC only, file absent")
    for z in pd.read_csv("data/snapshots/hien/qc/macro_external_qc.csv").itertuples()
]:
    d = {k: "" for k in rows[0]}
    d.update(
        workstream=ws,
        dataset=title,
        branch="hien" if title.endswith(".parquet") else "unavailable",
        source_commit=manifest["sources"]["hien"] if title.endswith(".parquet") else "",
        status="MISSING",
        scope="Extension",
        exclusion=reason,
        limitations=reason,
        imported=False,
        panel=False,
        training=False,
        oos=False,
        global_ml=False,
        regime_aware_ml=False,
        feature_engineering=False,
        standardized=False,
        regime="none",
        qc_status="MISSING",
        pit="unknown",
        processing="absent",
    )
    rows.append(d)
for path, feat in [
    ("config/membership.csv", "dated membership"),
    ("data/processed/universe_vn30_daily.parquet", "eligibility"),
    ("data/processed/stock_daily_core_clean.parquet", "bars, factors and flags"),
    ("data/processed/external_market_features.parquet", "prior-date controls"),
    ("data/processed/rates.parquet", "overnight changes and volatility"),
    ("data/processed/foreign_flow.parquet", "flow_z ratio net_volume_ratio"),
    ("data/processed/market_breadth.parquet", "positive above50"),
    ("data/processed/cross_sectional.parquet", "dispersion corr20"),
    ("data/processed/market_features.parquet", "market and external controls"),
    (core, "Core panel"),
    (add, "expanded panel"),
]:
    p = Path(path)
    a = read(p)
    t = a["date" if "date" in a else "effective_from"]
    d = {k: "" for k in rows[0]}
    d.update(
        workstream=4,
        dataset=p.stem,
        branch="integration",
        source_commit="derived, see manifest",
        source="reconstructed",
        local_path=path,
        rows=len(a),
        schema=json.dumps(a.dtypes.astype(str).to_dict()),
        tickers=a.ticker.nunique() if "ticker" in a else None,
        start=t.min(),
        end=t.max(),
        coverage=f"{len(a)} rows",
        sha256=sha(p),
        imported=False,
        qc_status="PASS_WITH_LIMITATIONS",
    )
    ids = (
        set(models.index[models.snapshot.eq("DATA v1.1")])
        if path == add
        else market | flow | ext
        if "market_features" in path
        else reg | users(STATE)
        if "breadth" in path or "cross_sectional" in path
        else all_ids
    )
    use(
        d,
        ids,
        feat,
        "expanded GMM/HMM" if path == add else "all",
        "Extension" if path == add else "Core",
        path,
    )
    if p.stem in ["rates", "external_market_features", "foreign_flow"]:
        use(
            d,
            flow
            if p.stem == "foreign_flow"
            else ext | new
            if p.stem == "external_market_features"
            else ext,
            feat,
            "expanded GMM/HMM",
            "Extension",
            path,
            "Partial releases",
            "strict prior date",
        )
        d["workstream"] = 3
    if p.stem == "membership":
        d["tickers"] = 50
    rows.append(d)
p = Path("data/processed/stock_master_alpha.parquet")
a = read(p)
d = {k: "" for k in rows[0]}
d.update(
    workstream=4,
    dataset=p.stem,
    branch="integration",
    local_path=str(p),
    source="Alpha",
    rows=len(a),
    tickers=a.ticker.nunique(),
    schema=json.dumps(a.dtypes.astype(str).to_dict()),
    sha256=sha(p),
    coverage="49 names",
    start=a.available_start.min(),
    end=a.available_end.max(),
    processing="QC inventory only",
    scope="Core audit",
    standardized=True,
    pit="static",
    qc_status="VERIFIED_WITH_LIMITATIONS",
    panel=False,
    training=False,
    oos=False,
    feature_engineering=False,
    regime="none",
    global_ml=False,
    regime_aware_ml=False,
    imported=False,
)
exclude(
    d,
    "ROS absent from Alpha. Effective roster determines eligible identities",
    "VERIFIED_NOT_INTEGRATED",
)
rows.append(d)
df = pd.DataFrame(rows)
assert df.loc[~df.training, "exclusion"].ne("").all()
df.to_csv(doc / "DATASET_UTILIZATION_MATRIX.csv", index=False)
print(df.groupby(["branch", "status"]).size().rename("count").to_csv().strip())

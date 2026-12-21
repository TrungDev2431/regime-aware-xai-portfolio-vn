"""Audit Hien's delivery and build the exploratory panel. No performance inputs."""

import hashlib
import json
import stat
import zipfile
from pathlib import Path, PurePosixPath

import numpy as np
import pandas as pd

AUD = Path("data_audit")
RAW = Path("data/raw_hien/v12")
OUT = Path("outputs/hien-v12")
CMP = Path("results/data_comparison")
RES = Path("results/v12")
BASE = Path("outputs/extended-v11")
CFG = json.loads(Path("config/hien-v12.json").read_text())
INDEXES = CFG["indexes"]
NEW = [f"{k}_r{h}" for k in INDEXES for h in CFG["horizons"]]
KEY = ["date", "ticker"]
FIN = ["pooled_log_assets", "pooled_leverage"]
LOCK = json.loads((AUD / "baseline.json").read_text())
UNITS = dict(
    gold_xauusd="USD per oz",
    fx_usdvnd="vendor USD/VND scale, conversion unverified",
    rate_lsqd="annual percent, changes pp and bp",
    oxy="adjusted USD",
    vxx="USD proxy",
    nasdaq="NQ futures points",
    foreign_flow="simulated VND, shares, ratios",
    rates="percent, pp, bp",
    macro_pit="PMI points and YoY percent",
    external_market_features="mixed levels, ratios, percent, VND",
)


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def save_json(p, obj):
    p.write_text(json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n")


def extract(archive, root, expected):
    """Never use ZIP paths as destinations. Verify every member before writing."""
    blobs = {}
    with zipfile.ZipFile(archive) as z:
        for m in z.infolist():
            p = PurePosixPath(m.filename)
            require(
                not p.is_absolute()
                and ".." not in p.parts
                and "\\" not in m.filename
                and not stat.S_ISLNK(m.external_attr >> 16),
                "unsafe path",
            )
            if m.is_dir():
                continue
            require(
                m.filename in expected and p.name not in blobs and m.file_size <= 2_000_000,
                "unexpected member",
            )
            raw = z.read(m)
            require(hashlib.sha256(raw).hexdigest() == expected[m.filename], "member digest")
            blobs[p.name] = raw
    require(len(blobs) == len(expected), "incomplete ZIP")
    root.mkdir(exist_ok=True, parents=True)
    require(not root.is_symlink(), "raw path")
    for name, raw in blobs.items():
        dest = root / name
        if dest.exists():
            require(not dest.is_symlink() and dest.read_bytes() == raw, "raw conflict")
        else:
            with dest.open("xb") as f:
                f.write(raw)


def validate(d):
    require("datetime" in d and pd.api.types.is_datetime64_any_dtype(d.datetime), "date schema")
    t = d.datetime
    require(
        t.notna().all()
        and t.is_unique
        and t.is_monotonic_increasing
        and t.eq(t.dt.normalize()).all(),
        "nonunique or invalid date",
    )
    require(t.dt.dayofweek.lt(5).all() and t.dt.year.between(2018, 2024).all(), "unexpected session")


def check_index(d, k):
    validate(d)
    require(d.source.eq("yahoo_finance:" + INDEXES[k]).all(), "index identity")
    require(pd.to_datetime(d.downloaded_at, utc=True).notna().all(), "collection date")
    bars = d[["open", "high", "low", "close"]]
    require(
        np.isfinite(bars).all().all()
        and bars.gt(0).all().all()
        and d.high.eq(bars.max(axis=1)).all()
        and d.low.eq(bars.min(axis=1)).all(),
        "invalid index bar",
    )


def audit():
    require(sha("data.zip") == LOCK["sha256"]["data.zip"], "delivery changed")
    extract("data.zip", RAW, LOCK["members"])
    old = pd.read_csv("docs/audit/DEFERRED_INPUTS.csv").set_index("original_dataset")
    qc = pd.read_csv("data/snapshots/hien/qc/macro_external_qc.csv").set_index("dataset")
    require(
        set(old.index) == set(qc.index) == {Path(n).name for n in LOCK["members"]}, "roster mismatch"
    )
    rows = []
    for n in sorted(old.index):
        path = RAW / n
        d = pd.read_parquet(path)
        validate(d)
        k = path.stem.removesuffix("_clean")
        ref = qc.loc[n]
        require(
            (len(d), len(d.columns), d.isna().sum().sum()) == (ref.rows, ref.cols, ref.null_cells),
            "QC mismatch " + n,
        )
        source = (
            d.source.iloc[0]
            if "source" in d
            else "Hien build_macro_pit.py"
            if k == "macro_pit"
            else "Hien build_external_features.py"
        )
        new = k in INDEXES
        clean = "_clean" in n
        field = "rate" if "rate" in d else "close"
        overlap = conflicts = equal = 0
        if new:
            check_index(d, k)
            other = Path("quant_research_data/03_index_global") / (k + ".parquet")
            decision = "integrate"
            reason = "Use unadjusted closes only in the regional extension. Legacy Alpha series has identity or calendar discrepancies."
        elif clean:
            other = Path("data/recovery/v2/macro") / n
            decision = "duplicate"
            reason = "All input marks already recovered. Keep the frozen series and transformations."
        else:
            decision = "exclude"
            reason = {
                "rates": "Overnight observations duplicate the cleaned rate. The 10Y yield and slope use a constructed sinusoid.",
                "macro_pit": "Manually entered histories and assumed releases lack original release and vintage evidence.",
                "foreign_flow": "Seeded simulation. Preserve observed CafeF flows.",
                "external_market_features": "Mixed synthetic inputs and weekday calendar. Regenerate eligible returns directly from source closes.",
            }[k]
        if clean:
            a = pd.read_parquet(other)
            a["datetime"] = pd.to_datetime(a.datetime).dt.normalize()
            j = d.merge(a, on="datetime", validate="1:1")
            overlap = len(j)
            equal = int(
                np.isclose(
                    j[field + "_x"], j[field + "_y"], atol=0.052 if k == "nikkei" else 0.0051, rtol=0
                ).sum()
            )
            conflicts = overlap - equal
            if not new:
                require(
                    overlap == len(a) == len(d) and np.array_equal(j[field + "_x"], j[field + "_y"]),
                    "unexpected revision",
                )
            else:
                require(d.source.nunique() == 1, "source switch")
        if k == "foreign_flow":
            trend = d.datetime.dt.year.map(
                dict(
                    zip(
                        range(2018, 2025),
                        [-0.01, 0.005, -0.025, -0.035, 0.015, -0.045, -0.045],
                        strict=True,
                    )
                )
            )
            expected = (trend + np.random.RandomState(42).normal(0, 0.03, len(d))).clip(-0.2, 0.15)
            np.testing.assert_allclose(d.foreign_flow_ratio, expected, atol=1e-14)
        if k == "rates":
            rate = pd.read_parquet(RAW / "rate_lsqd_clean.parquet")
            pd.testing.assert_series_equal(d.datetime, rate.datetime)
            np.testing.assert_array_equal(d.rate_overnight, rate.rate)
            overlap = equal = len(rate)
            base = d.datetime.dt.year.map(
                dict(zip(range(2018, 2025), [4.6, 3.8, 2.7, 2.2, 4.8, 2.9, 2.7], strict=True))
            )
            np.testing.assert_allclose(
                d.yield_gov_bond_10y, base + 0.3 * np.sin(np.linspace(0, 15, len(d)))
            )
        if k == "external_market_features":
            f = pd.read_parquet(RAW / "foreign_flow.parquet")
            np.testing.assert_allclose(d.foreign_flow_ratio, f.foreign_flow_ratio, equal_nan=True)
        missing = d.isna().sum()
        dates = d.datetime
        rows.append(
            dict(
                filename=n,
                sha256=sha(path),
                format="Parquet",
                source=source,
                data_type="regional index" if new else "market series" if clean else k,
                coverage=f"{k} {dates.min().date()} to {dates.max().date()}",
                rows=len(d),
                frequency="daily or weekday grid",
                issuer_quarters=0,
                variables=" ".join(d.columns),
                units=UNITS.get(k, "index points"),
                existing_overlap=f"{overlap} same-date marks, {equal} within tolerance"
                if clean or k == "rates"
                else "conceptual overlap only, no accepted keys",
                conflicts=conflicts,
                duplicate_dates=dates.duplicated().sum(),
                duplicate_input_marks=equal if not new else 0,
                quality_issues=reason
                if not clean
                else "No vintage archive. "
                + ("Alpha disagrees on level or date." if new else "Overlapping source."),
                nulls=json.dumps(missing[missing > 0].to_dict()),
                collection_or_build=next(
                    (d[c].iloc[0] for c in ["downloaded_at", "created_at"] if c in d), "unknown"
                ),
                publication="unverified",
                restatements="no revision history",
                availability_status=CFG["availability"] if new else "no new usable release",
                decision=decision,
                reason=reason,
            )
        )
    inv = pd.DataFrame(rows)
    inv.to_csv(AUD / "new_data_inventory.csv", index=False)
    print("File audit", inv.decision.value_counts().to_dict())
    return inv


def align(d, calendar, k):
    check_index(d, k)
    obs = k + "_obs"
    x = pd.DataFrame({obs: d.datetime.astype("datetime64[ns]")})
    for h in CFG["horizons"]:
        x[f"{k}_r{h}"] = d.close / d.close.shift(h) - 1
        x[f"{k}_base{h}"] = x[obs].shift(h)
    cal = pd.DatetimeIndex(calendar).astype("datetime64[ns]")
    require(cal.is_unique and cal.is_monotonic_increasing, "invalid calendar")
    x[k + "_available"] = cal.append(pd.DatetimeIndex([pd.NaT])).take(
        cal.searchsorted(x[obs], side="right")
    )
    out = pd.merge_asof(
        pd.DataFrame({"date": cal}),
        x,
        left_on="date",
        right_on=obs,
        allow_exact_matches=False,
        direction="backward",
        tolerance=pd.Timedelta(days=CFG["max_age_days"]),
    )
    used = out.dropna(subset=[obs])
    require(
        ((used[obs] < used[k + "_available"]) & (used[k + "_available"] <= used.date)).all(),
        "future close",
    )
    return out


def balances(d):
    """Frozen consolidated balances in VND, released before use, expire after 185 days."""
    require(not d.duplicated(KEY).any() and d.ticker.str.fullmatch("[A-Z0-9]+").all(), "issuer keys")
    require(
        (
            (d.publication_date < d.available_from)
            & (d.available_from <= d.date)
            & (d.period_end <= d.publication_date)
            & ((d.date - d.period_end).dt.days <= 185)
        ).all(),
        "release or expiry",
    )
    require(
        d.total_assets.gt(0).all() and d.total_assets.eq(d.total_liabilities + d.total_equity).all(),
        "balance units",
    )
    a = d[KEY].copy()
    a[FIN[0]] = np.log(d.total_assets)
    a[FIN[1]] = d.total_liabilities / d.total_assets
    np.testing.assert_allclose(a[FIN], d[["log_assets", "leverage"]])
    return a


def integrate(inv):
    for name, digest in LOCK["sha256"].items():
        if name.startswith(("qc/", "outputs/", "config/")):
            require(sha(name) == digest, "baseline changed " + name)
    require(
        set(inv.query("decision=='integrate'").filename) == {k + "_clean.parquet" for k in INDEXES},
        "eligibility",
    )
    OUT.mkdir(exist_ok=True, parents=True)
    panel = pd.read_parquet(BASE / "panel.parquet")
    cal = pd.DataFrame({"date": sorted(panel.date.unique())})
    for k in INDEXES:
        s = align(pd.read_parquet(RAW / (k + "_clean.parquet")), cal.date, k)
        cal = cal.merge(s, on="date", validate="1:1")
    require(
        not panel.duplicated(KEY).any() and set(cal.columns) & set(panel.columns) == {"date"},
        "key collision",
    )
    updated = panel.merge(cal, on="date", validate="m:1", how="left")
    pd.testing.assert_frame_equal(panel, updated[panel.columns], check_exact=True)
    fin = balances(pd.read_parquet("data/recovery/field/daily.parquet"))
    model = pd.read_parquet(BASE / "design.parquet")
    both = model.merge(fin, on=KEY, how="left", validate="1:1")
    ref = pd.read_parquet("outputs/field-expanded/design.parquet")
    pd.testing.assert_frame_equal(both[KEY + FIN], ref[KEY + FIN])
    dataset = both.merge(cal, on="date", how="left", validate="m:1")
    pd.testing.assert_frame_equal(dataset[both.columns], both, check_exact=True)
    files = {}
    for name, d in [("panel", updated), ("design", dataset), ("asof", cal)]:
        p = OUT / (name + ".parquet")
        if p.exists():
            pd.testing.assert_frame_equal(pd.read_parquet(p), d, check_exact=True)
        else:
            d.to_parquet(p, index=False)
        files[str(p)] = sha(p)
    meta = dict(
        version=CFG["version"],
        parent=LOCK["sha256"]["qc/DATA_v1.1.json"],
        archive=sha("data.zip"),
        config=sha("config/hien-v12.json"),
        new_fields=NEW,
        rows=len(updated),
        design_rows=len(dataset),
        sources={k: sha(RAW / (k + "_clean.parquet")) for k in INDEXES},
        artifacts=files,
    )
    save_json(AUD / "DATA_v1.2.json", meta)
    print("Panel verified", len(updated), len(dataset), cal[NEW].count().to_dict())
    return dataset


def coverage(inv, d):
    from src.vnresearch.utilization import FULL

    CMP.mkdir(exist_ok=True, parents=True)
    test = d[d.monthly & d.date.dt.year.ge(2021)].copy()
    old = pd.read_parquet(BASE / "design.parquet")
    ref = pd.read_parquet("outputs/field-expanded/design.parquet")
    prior = old.merge(ref[KEY + FIN], on=KEY, how="left", validate="1:1")
    prior = prior[prior.monthly & prior.date.dt.year.ge(2021)]
    pd.testing.assert_frame_equal(prior[KEY + FULL + FIN], test[KEY + FULL + FIN], check_exact=True)
    fields = pd.read_csv("qc/all_verified_fields.csv")
    statements = pd.read_csv("qc/final_period_status.csv").query("roster")
    fiscal = ["ticker", "fiscal_period"]
    assets = fields.query("financial_field=='total_assets'")
    require(
        set(map(tuple, assets[fiscal].values))
        == set(map(tuple, statements[statements.balance][fiscal].values)),
        "accounting keys",
    )

    def covered(names):
        x = fields[fields.financial_field.isin(names)]
        return int(x.groupby(fiscal).financial_field.nunique().eq(len(names)).sum())

    pdf = set()
    for store in ["v2", "field"]:
        for p in Path("data/recovery", store, "objects").iterdir():
            with p.open("rb") as stream:
                if b"%PDF-" in stream.read(1024):
                    pdf.add(p.name)
    summary = []

    def add(name, b, a=None):
        summary.append(
            dict(
                metric=name,
                baseline=b,
                updated=b if a is None else a,
                difference=0 if a is None else a - b,
            )
        )

    add("delivered files", 0, len(inv))
    for label, n in inv.decision.value_counts().items():
        add("delivery " + label, 0, n)
    n_inputs = len(json.loads(Path("qc/DATA_v1.0.json").read_text())["inputs"])
    add("Core input files plus new regional histories", n_inputs, n_inputs + len(INDEXES))
    add("financial source PDFs", len(pdf))
    add("historical roster", statements.ticker.nunique())
    add("issuer quarters searched", len(statements))
    add("verified balance sheets", len(assets))
    add("issuers with balances", assets.ticker.nunique())
    add("fixed experiment quarters", assets.model_input.sum())
    add("fixed experiment issuers", assets[assets.model_input].ticker.nunique())
    add("net income and revenue keys", covered(["net_income", "net_revenue"]))
    add("CFO and capex keys", covered(["cfo", "capex"]))
    add("new income statements", 0)
    add("new cash flow statements", 0)
    add("monthly scores", len(prior), len(test))
    add(
        "scores with balances",
        prior[FIN].notna().all(axis=1).sum(),
        test[FIN].notna().all(axis=1).sum(),
    )
    add("source index sessions", 0, inv.query("decision=='integrate'").rows.sum())
    add("repeated input marks skipped", 0, inv.duplicate_input_marks.sum())
    add("legacy Asian mark disagreements", 0, inv.conflicts.sum())
    add("duplicate dates in files", 0, inv.duplicate_dates.sum())
    add("regional monthly observations", 0, test[NEW].count().sum())
    add("monthly scores with all regional fields", 0, test[NEW].notna().all(axis=1).sum())
    pd.DataFrame(summary).to_csv(CMP / "coverage_summary.csv", index=False)

    def groups(col):
        for v, frame in [("baseline", prior), ("updated", test)]:
            for k, g in frame.groupby(col if col == "ticker" else frame.date.dt.to_period("Q")):
                for name in FIN + NEW:
                    n = g[name].count() if name in g else 0
                    yield dict(
                        version=v,
                        **{col: k},
                        feature=name,
                        defined=name in g,
                        rows=len(g),
                        present=n,
                        missing_rate=1 - n / len(g) if name in g else np.nan,
                    )

    for key, file in [("ticker", "security_coverage"), ("period", "coverage_by_period")]:
        pd.DataFrame(groups(key)).to_csv(CMP / (file + ".csv"), index=False)
    fiscal_counts = statements.groupby("fiscal_period").balance.agg(["sum", "size"])
    fiscal_counts.rename(columns={"sum": "baseline", "size": "searched"}).assign(
        updated=fiscal_counts["sum"]
    ).to_csv(CMP / "filing_quarters.csv")
    f = []
    for label, frame in [("baseline", prior), ("updated", test)]:
        for name in FULL + FIN + NEW:
            f.append(
                dict(
                    version=label,
                    feature=name,
                    defined=name in frame,
                    rows=len(frame),
                    present=frame[name].count() if name in frame else 0,
                    missing_rate=frame[name].isna().mean() if name in frame else np.nan,
                )
            )
    pd.DataFrame(f).to_csv(CMP / "feature_coverage.csv", index=False)
    source = pd.read_parquet(OUT / "asof.parquet")
    used = []
    for k in INDEXES:
        for year, g in source.groupby(source.date.dt.year):
            obs = g[k + "_obs"]
            used.append(
                dict(
                    index=k,
                    year=year,
                    sessions=len(g),
                    matched=obs.count(),
                    distinct_dates=obs.nunique(),
                    max_age=(g.date - obs).dt.days.max(),
                    one=g[k + "_r1"].count(),
                    five=g[k + "_r5"].count(),
                )
            )
    pd.DataFrame(used).to_csv(CMP / "regional_alignment.csv", index=False)
    print(pd.DataFrame(summary).to_string(index=False))


def prepare():
    inv = audit()
    d = integrate(inv)
    coverage(inv, d)


if __name__ == "__main__":
    prepare()

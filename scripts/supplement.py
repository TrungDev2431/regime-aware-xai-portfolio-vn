"""Retrieve historical observations from the public CafeF pages. Never replace a response."""

import json, time, datetime, requests, sys
from pathlib import Path
import pandas as pd

root = Path("data/raw_external/cafef")
root.mkdir(parents=True, exist_ok=True)
session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://cafef.vn/"})


def page(feed, sym, start, end, i=1):
    path = root / f"{feed}_{sym}_{start}_{end}_{i}.json"
    if path.exists():
        return json.loads(path.read_bytes())["payload"]
    params = dict(
        Symbol=sym,
        StartDate=pd.Timestamp(start).strftime("%m/%d/%Y"),
        EndDate=pd.Timestamp(end).strftime("%m/%d/%Y"),
        PageIndex=i,
        PageSize=2000,
    )
    for attempt in range(3):
        time.sleep(0.35 + attempt * 2)
        try:
            r = session.get(
                "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/" + feed + ".ashx",
                params=params,
                timeout=20,
            )
            r.raise_for_status()
            payload = r.json()["Data"]
            if not isinstance(payload, dict) or not payload.get("Data"):
                raise ValueError(str(payload)[:100])
            with path.open("x") as f:
                json.dump(
                    dict(
                        url=r.url,
                        downloaded_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        payload=payload,
                    ),
                    f,
                )
            return payload
        except (requests.RequestException, ValueError, KeyError) as e:
            if attempt == 2:
                raise


def series(feed, sym, start="20180101", end="20250102"):
    n = 0
    for i in range(1, 80):
        d = page(feed, sym, start, end, i)
        n += len(d["Data"])
        if n >= int(d["TotalCount"]):
            return
    raise ValueError(sym)


if __name__ == "__main__":
    if "index" in sys.argv:
        series("PriceHistory", "VNINDEX")
    if "probe" in sys.argv:
        for feed in ("PriceHistory", "GDKhoiNgoai"):
            p = page(feed, "MWG", "20180101", "20250102")
            print(feed, p.get("TotalCount"), len(p["Data"]), p["Data"][0], flush=True)
    if "repair" in sys.argv:
        calendar = pd.read_parquet("quant_research_data/02_index_vn/vn30.parquet").datetime
        names = set(" ".join(pd.read_csv("config/membership.csv").tickers).split())
        page("PriceHistory", "MWG", "20210825", "20210903")
        for sym in sorted(names):
            x = pd.read_parquet(f"data/snapshots/Trung/data/raw/cafef_prices/{sym}_prices.parquet")
            gaps = calendar[calendar.between(x.date.min(), x.date.max()) & ~calendar.isin(x.date)]
            for day in gaps:
                if sym == "ROS" and day.year > 2021:
                    continue
                try:
                    page(
                        "PriceHistory",
                        sym,
                        (day - pd.Timedelta(days=5)).strftime("%Y%m%d"),
                        (day + pd.Timedelta(days=5)).strftime("%Y%m%d"),
                    )
                except ValueError:
                    print("missing", sym, day, flush=True)
    if "market" in sys.argv:
        for feed in ("PriceHistory", "GDKhoiNgoai"):
            for year in range(2018, 2025):
                try:
                    series(feed, "VNINDEX", f"{year}0101", f"{year + 1}0101")
                except ValueError as e:
                    print(feed, e, flush=True)
                    break
    if "vn30" in sys.argv:
        for year in range(2018, 2025):
            series("PriceHistory", "VN30INDEX", f"{year}0101", f"{year + 1}0101")

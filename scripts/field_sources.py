"""Additional issuer searches in a separate content store."""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from scripts import disclosures as d

STORE = Path("data/recovery/field")


def activate():
    d.ROOT = STORE
    d.LOG = STORE / "requests.jsonl"
    d.CACHE = STORE / "objects"


def grab(url, pdf=False):
    activate()
    r = d.fetch(url, pdf)
    return d.read(r) if "sha" in r else b""


def saved(url):
    activate()
    return d.read(d.index()[url]).decode(errors="replace") if url in d.index() else ""


REE = "https://www.reecorp.com/danh-muc-bao-cao/bao-cao-tai-chinh/"
PNJ = "https://www.pnj.com.vn/quan-he-co-dong/bao-cao-tai-chinh/"
MWG = "https://mwg.vn/bao-cao"


def news(t):
    return f"https://cafef.vn/du-lieu/Ajax/PageNew/News.ashx?Symbol={t.lower()}&NewsType=96&PageIndex=1&PageSize=100"


if __name__ == "__main__" and sys.argv[1] == "probe":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(grab, [REE, PNJ, MWG, news("HPG")]))


def pages():
    for i in range(2, 14):
        grab(REE + f"page/{i}/")


def candidates():
    for title, url in re.findall('([^<>]{4,180})<a href="([^"]+pdf)"', saved(PNJ)):
        date = re.search(r"\d{2}/\d{2}/\d{4}", title)
        if (
            "hợp nhất" in title.lower()
            and date
            and "2020" <= date[0][-4:] <= "2025"
            and "2025" not in title.split("(")[0]
        ):
            yield "PNJ", PNJ, title, url, pd.to_datetime(date[0], dayfirst=True)
    for i in range(1, 14):
        page = REE if i == 1 else REE + f"page/{i}/"
        for date, title, url in re.findall(
            r'<time datetime="([\d-]+)".*?<h3 class="vii-report-item__title">([^<]+)</h3>.*?source="(https://www.reecorp.com/[^"]+.pdf)"',
            saved(page),
            re.DOTALL,
        ):
            if "hợp nhất" in title.lower() and "2017" <= date < "2025-04":
                yield "REE", page, title, url, pd.Timestamp(date)


def issuer_pdfs(t):
    for ticker, page, title, url, date in list(candidates()):
        if t == ticker and url.startswith(("https://cdn.pnj.io/", "https://www.reecorp.com/")):
            r = d.fetch(url, True)
            if r.get("status") in [403, 429]:
                break


def other():
    companies = sorted(
        set(" ".join(pd.read_csv("config/membership.csv").tickers).split())
        - {"FPT", "HPG", "PNJ", "REE"}
    )
    old = d.ROOT / "requests.jsonl" if d.ROOT != STORE else Path("data/recovery/v2/requests.jsonl")
    old = {r["url"]: r for r in map(json.loads, old.read_text().splitlines()) if "sha" in r}
    for t in companies:
        u = d.cafe(t)
        r = old[u]
        b = (Path("data/recovery/v2/objects") / r["sha"]).read_bytes()
        assert d.digest(b) == r["sha"]
        selected = [
            x
            for x in json.loads(b)["Data"]
            if "hợp nhất" in x["Name"].lower()
            and x["Year"] in [2020, 2024]
            and x["Quarter"] == 3
            and x["Link"].startswith("https://cafefnew.mediacdn.vn/")
        ]
        for x in selected:
            if d.fetch(x["Link"], True).get("status") in [403, 429]:
                return


if __name__ == "__main__" and sys.argv[1] == "batch":
    activate()

    def ree():
        pages()
        issuer_pdfs("REE")

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda f: f(), [ree, lambda: issuer_pdfs("PNJ"), other]))


def members():
    return sorted(set(" ".join(pd.read_csv("config/membership.csv").tickers).split()))


def flow_url(t):
    return f"https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/GDKhoiNgoai.ashx?Symbol={t}&StartDate=12%2F01%2F2024&EndDate=12%2F31%2F2024&PageIndex=1&PageSize=30"


if __name__ == "__main__" and sys.argv[1] == "flows":
    activate()
    for t in members():
        if d.fetch(flow_url(t)).get("status") in [403, 429]:
            break

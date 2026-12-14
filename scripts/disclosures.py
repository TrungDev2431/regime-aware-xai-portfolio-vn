"""Public disclosure acquisition. Content-addressed snapshots, one serial worker per host."""

from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, time, re, sys, html, subprocess
from urllib.parse import urlparse
import requests
import pandas as pd
from concurrent.futures import ThreadPoolExecutor

ROOT = Path("data/recovery/v2")
CACHE = ROOT / "objects"
LOG = ROOT / "requests.jsonl"
PILOT = "HPG FPT VNM MWG SSI VCB TCB NVL HAG".split()
Q = Path("data/snapshots/Trung/data/processed/fundamental_pit.parquet")


def records():
    return [json.loads(l) for l in LOG.read_text().splitlines()] if LOG.exists() else []


def index():
    return {r["url"]: r for r in records() if r.get("sha")}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read(r):
    b = (CACHE / r["sha"]).read_bytes()
    assert digest(b) == r["sha"]
    return b


def fetch(url, pdf=False, refresh=False):
    CACHE.mkdir(parents=True, exist_ok=True)
    if not refresh and url in index():
        r = index()[url]
        read(r)
        return r
    for i in range(3):
        time.sleep(1.2 * 2**i)
        t = time.monotonic()
        r = dict(url=url, host=urlparse(url).hostname, attempt=i + 1)
        try:
            res = requests.get(url, timeout=(8, 25))
            r.update(
                status=res.status_code,
                final=res.url,
                modified=res.headers.get("Last-Modified"),
                size=len(res.content),
            )
            res.raise_for_status()
            b = res.content
            if pdf and (b"%PDF-" not in b[:100] or b"%%EOF" not in b[-4096:]):
                raise ValueError("invalid PDF")
            h = digest(b)
            file = CACHE / h
            if not file.exists():
                with file.open("xb") as f:
                    f.write(b)
            assert digest(file.read_bytes()) == h
            r.update(sha=h)
        except (requests.RequestException, ValueError) as e:
            r.update(error=str(e))
        r.update(seconds=time.monotonic() - t, retrieved_at=datetime.now(timezone.utc).isoformat())
        with LOG.open("a") as f:
            f.write(json.dumps(r) + "\n")
        if r.get("sha") or r.get("status") not in (None, 500, 502, 503, 504):
            break
    return r


def cafe(t):
    return f"https://cafef.vn/du-lieu/Ajax/PageNew/FileBCTC.ashx?Symbol={t.lower()}&Type=1&Year=0"


def issuer():
    for y in range(2017, 2026):
        url = f"https://www.hoaphat.com.vn/quan-he-co-dong/bao-cao-tai-chinh?sort_year={y}"
        for j in range(1, 6):
            r = fetch(url + ("" if j == 1 else f"&page={j}"))
            if not r.get("sha") or f'page={j + 1}"' not in read(r).decode():
                break


def issuers():
    for url in [
        "https://www.hsx.vn/",
        "https://hnx.vn/",
        "https://congbothongtin.ssc.gov.vn/",
        "https://www.vsd.vn/",
        "https://finance.vietstock.vn/HPG/tai-tai-lieu.htm",
        "https://cafef.vn/du-lieu/hose/hpg-tai-lieu.chn",
        "https://archive.org/wayback/available?url=www.hoaphat.com.vn&timestamp=20230430",
        "https://fpt.com/vi/quan-he-co-dong",
        "https://www.vinamilk.com.vn/bao-cao-thuong-nien/bao-cao/2024/doc/en/bctc-vas.pdf",
        "https://file.hoaphat.com.vn/hoaphat-com-vn/2024/06/hpg-consolidated-financial-statements-for-the-year-ended-31-december-2023.pdf",
        "https://fpt.com/-/media/project/fpt-corporation/fpt/ir/information-disclosures/year-report/2023/october/20231019---fpt---bctc-hop-nhat-quy-3-nam-2023.pdf",
        "https://staticfile.hsx.vn/Uploads/FinancialReport/185/20240327_20240327%20-%20HAG%20-%20BCTC%20Hop%20nhat%20kiem%20toan%20nam%202023%20kem%20CV%20giai%20trinh.pdf",
    ]:
        fetch(url, url.endswith(".pdf"))


def yahoo():
    for sym in ["HSI", "KS11", "N225"]:
        fetch(
            f"https://query1.finance.yahoo.com/v8/finance/chart/%5E{sym}?period1=1514764800&period2=1735689600&interval=1d"
        )


def vendor(tickers):
    for t in tickers:
        r = fetch(cafe(t))
        if r.get("status") in (403, 429):
            break


def archive():
    for url, r in index().items():
        if "sort_year=" in url:
            for link, title, date in re.findall(
                r'<a[^>]*href="([^"]+)"[^>]*>([^<]+)</a>\s*</div>\s*<div class="time">\s*([\d/]+)',
                read(r).decode(),
            ):
                if "hợp nhất" in title.lower() and "giải trình" not in title.lower():
                    yield url, html.unescape(link), title.strip(), date


def listings(t):
    if cafe(t) in index():
        yield from json.loads(read(index()[cafe(t)]))["Data"] or []


def downloads():
    for _, link, _, _ in list(archive()):
        if link.lower().endswith(".pdf") and urlparse(link).hostname == "file.hoaphat.com.vn":
            if fetch(link, True).get("status") == 429:
                break


def sample():
    for t in PILOT:
        for x in listings(t):
            if x["Year"] == 2023 and "hợp nhất" in x["Name"].lower() and x["Quarter"] in [3, 5, 2]:
                if urlparse(x["Link"]).hostname == "cafefnew.mediacdn.vn":
                    if fetch(x["Link"], True).get("status") == 429:
                        return


if __name__ == "__main__":
    if sys.argv[1] == "pilot":
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda f: f(), [issuer, issuers, yahoo, lambda: vendor(PILOT)]))
    if sys.argv[1] == "pdf":
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda f: f(), [downloads, sample]))
    if sys.argv[1] == "all":
        vendor(sorted(set(pd.read_parquet(Q).ticker) - set(PILOT)))

FPT = "https://fpt.com/en/ir/information-disclosures"


def fpt():
    s = read(index()[FPT]).decode().replace('\\"', '"')
    for title, path, date in re.findall(
        '"name":"([^"]+)","pdfUrl":"([^"]+)".{0,120}?"actualPublishedAt":"([0-9-]+)"', s
    ):
        if (
            "2017" <= date < "2025-04"
            and path.startswith("/api/media/")
            and re.search(
                "consolidated|result.{0,35}issuance|outstanding shares|change.{0,20}shares",
                title,
                re.I,
            )
        ):
            yield FPT, "https://fpt.com" + path, title, date


def getfpt():
    for _, url, _, _ in list(fpt()):
        if fetch(url, True).get("status") == 429:
            break


def annual_sample():
    for t in sorted(set(pd.read_parquet(Q).ticker) - set(PILOT)):
        for x in listings(t):
            if (
                x["Year"] == 2023
                and x["Quarter"] == 5
                and "hợp nhất" in x["Name"].lower()
                and urlparse(x["Link"]).hostname == "cafefnew.mediacdn.vn"
            ):
                if fetch(x["Link"], True).get("status") in (403, 429):
                    return

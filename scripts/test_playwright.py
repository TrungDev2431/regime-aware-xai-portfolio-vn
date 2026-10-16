import io

import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    url = "https://s.cafef.vn/bao-cao-tai-chinh/FPT/incsta/2024/3/0/0/ket-qua-hoat-dong-kinh-doanh.chn"
    print(f"Navigating to {url}")
    page.goto(url, wait_until="networkidle")
    
    html = page.content()
    soup = BeautifulSoup(html, "lxml")
    tbl = soup.find("table", {"id": "tblGridData"})
    if tbl:
        df = pd.read_html(io.StringIO(str(tbl)))[0]
        print(df.head())
        print("Columns length:", len(df.columns))
    else:
        print("Table tblGridData not found!")
    browser.close()


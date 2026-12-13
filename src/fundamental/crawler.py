import io
import time

import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright


class CafeFCrawler:
    def __init__(self, headless=True):
        self.headless = headless
        self.report_map = {
            "IncomeStatement": "incsta",
            "BalanceSheet": "bsheet",
            "CashFlow": "cashflow"
        }

    def fetch_report(self, ticker, report_type, frequency="Quarterly", max_clicks=30, end_year=2024):
        """
        Fetch fundamental report for a ticker using Playwright on CafeF.
        """
        rtype = self.report_map.get(report_type, "incsta")
        q_param = "4" if frequency == "Quarterly" else "0"
        url = f"https://s.cafef.vn/bao-cao-tai-chinh/{ticker}/{rtype}/{end_year}/{q_param}/0/0/bao-cao.chn"
        all_dfs = []
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            page = browser.new_page()
            print(f"[{ticker}] Navigating to {url}")
            
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
            except Exception as e:  # noqa: BLE001
                print(f"[{ticker}] Failed to load page: {e}")
                browser.close()
                return pd.DataFrame()
            
            for i in range(max_clicks):
                try:
                    page.wait_for_selector("#tblGridData", state="visible", timeout=10000)
                except Exception as e:  # noqa: BLE001
                    print(f"[{ticker}] Could not find tblGridData at step {i}: {e}")
                    break
                    
                time.sleep(1) # wait for ajax
                html = page.content()
                soup = BeautifulSoup(html, "lxml")
                
                tbl_header = soup.find("table", {"id": "tblGridData"})
                tbl_data = soup.find("table", {"id": "tableContent"})
                if not tbl_header or not tbl_data:
                    print(f"[{ticker}] tables not found at step {i}")
                    break
                    
                try:
                    df_header = pd.read_html(io.StringIO(str(tbl_header)))[0]
                    df_data = pd.read_html(io.StringIO(str(tbl_data)))[0]
                except ValueError:
                    print(f"[{ticker}] No tables found in HTML parsing.")
                    break
                
                header_row = df_header.iloc[0] if len(df_header) > 0 else df_header.columns
                
                if df_data.shape[1] > len(header_row):
                    df_data = df_data.iloc[:, :len(header_row)]
                
                df_data.columns = header_row
                df = df_data
                
                last_col = str(df.columns[-1])
                if last_col.startswith("Tăng trưởng") or "Tăng trưởng" in last_col:
                    df = df.iloc[:, :-1]
                
                all_dfs.append(df)
                
                # Check for "Trước" button (Previous)
                prev_btn = page.locator("a[onclick*=rePre]")
                if prev_btn.count() > 0 and prev_btn.is_visible():
                    prev_header_text = tbl_header.get_text(" ", strip=True)
                    print(f"[{ticker}] Clicking previous (step {i})...")
                    prev_btn.click()
                    # Poll up to 4 seconds for AJAX header update
                    for _ in range(13):
                        time.sleep(0.3)
                        cur_hdr = page.locator("#tblGridData").inner_text(timeout=2000) if page.locator("#tblGridData").count() > 0 else ""
                        if " ".join(cur_hdr.split()) != prev_header_text:
                            break
                else:
                    print(f"[{ticker}] No previous button found. Stopping.")
                    break
                    
            browser.close()
            
        if not all_dfs:
            return pd.DataFrame()
            
        merged_df = all_dfs[0]
        for next_df in all_dfs[1:]:
            next_col_name = next_df.columns[0]
            next_df = next_df.drop(columns=[next_col_name])
            merged_df = pd.concat([merged_df, next_df], axis=1)
            
        # Drop duplicate columns (keep first)
        merged_df = merged_df.loc[:, ~merged_df.columns.duplicated()]
        
        # Rename the first column to 'Chi_tieu' because CafeF sets it to something like 'Trước Sau'
        merged_df.rename(columns={merged_df.columns[0]: 'Chi_tieu'}, inplace=True)
            
        return merged_df

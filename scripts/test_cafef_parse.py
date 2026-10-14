import requests
from bs4 import BeautifulSoup
import pandas as pd

url = "https://s.cafef.vn/bao-cao-tai-chinh/FPT/incsta/2024/3/0/0/ket-qua-hoat-dong-kinh-doanh.chn"
headers = {"User-Agent": "Mozilla/5.0"}
r = requests.get(url, headers=headers)
r.encoding = "utf-8"
soup = BeautifulSoup(r.text, "lxml")

# Get headers
header_tbl = soup.find("table", {"id": "tblGridData"})
if not header_tbl:
    header_tbl = soup.find("table", {"id": "tableContent"})
    
# let pandas do it
dfs = pd.read_html(str(header_tbl))
df = dfs[0]
print(df.head())


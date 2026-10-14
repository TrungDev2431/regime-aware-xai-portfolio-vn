import requests
from bs4 import BeautifulSoup

url = "https://s.cafef.vn/bao-cao-tai-chinh/FPT/incsta/2024/3/0/0/ket-qua-hoat-dong-kinh-doanh-cong-ty-co-phan-fpt.chn"
headers = {"User-Agent": "Mozilla/5.0"}
r = requests.get(url, headers=headers)
print("Status:", r.status_code)
if r.status_code == 200:
    soup = BeautifulSoup(r.text, "lxml")
    table = soup.find("table", {"id": "table2Excel"})
    if table:
        print("Found table!")
        print("Rows:", len(table.find_all("tr")))
    else:
        print("Table not found")


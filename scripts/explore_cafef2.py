import requests
from bs4 import BeautifulSoup
import re

url = "https://s.cafef.vn/bao-cao-tai-chinh/FPT/incsta/2024/3/0/0/ket-qua-hoat-dong-kinh-doanh-cong-ty-co-phan-fpt.chn"
headers = {"User-Agent": "Mozilla/5.0"}
r = requests.get(url, headers=headers)
print("Status:", r.status_code)
if r.status_code == 200:
    print(r.text.find("Ket qua hoat dong kinh doanh"))
    print(r.text.find("Doanh thu"))
    
    with open("cafef.html", "w", encoding="utf-8") as f:
        f.write(r.text)


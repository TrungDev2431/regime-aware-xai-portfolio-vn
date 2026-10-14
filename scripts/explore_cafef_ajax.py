import requests

url = "https://s.cafef.vn/Ajax/BCTC.aspx?sym=FPT&type=INCSTA&year=2024&quarter=0"
headers = {"User-Agent": "Mozilla/5.0"}
r = requests.get(url, headers=headers)
print("Status:", r.status_code)
if r.status_code == 200:
    print(r.text[:300])


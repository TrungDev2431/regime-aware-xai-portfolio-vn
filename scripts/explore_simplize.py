import requests

url = "https://api.simplize.vn/api/company/fi/statement/FPT?statement=KQKD&period=Q&year=2024"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Accept": "application/json"
}
r = requests.get(url, headers=headers)
print("Simplize Status:", r.status_code)
if r.status_code == 200:
    print(r.text[:200])

url_fireant = "https://restv2.fireant.vn/symbols/FPT/financial-reports?type=1&year=2024&quarter=3&limit=5"
r_fa = requests.get(url_fireant, headers=headers)
print("Fireant Status:", r_fa.status_code)
if r_fa.status_code == 200:
    print(r_fa.text[:200])


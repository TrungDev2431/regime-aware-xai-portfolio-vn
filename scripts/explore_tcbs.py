import requests, json
url = "https://apipubaws.tcbs.com.vn/tcanalysis/v1/finance/FPT/incomestatement?yearly=0&isAll=true"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"}
r = requests.get(url, headers=headers)
print(r.status_code)
if r.status_code == 200:
    data = r.json()
    print("Keys:", data[0].keys() if data else "Empty")


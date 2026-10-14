import requests, json
url = "https://fiin-fundamental.ssi.com.vn/FinancialStatement/DownloadStatement?language=vi&SecuritiesCode=FPT"
headers = {"User-Agent": "Mozilla/5.0"}
r = requests.get(url, headers=headers)
print(r.status_code)
if r.status_code == 200:
    print(r.text[:200])


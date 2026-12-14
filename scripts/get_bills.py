import requests
import pandas as pd
from pathlib import Path

BASE_URL = "https://www.govinfo.gov/bulkdata/json/BILLSTATUS/119"

def list_folder(folder):
    r = requests.get(f"{BASE_URL}/{folder}", headers={"Accept": "application/json"})
    return r.json()["files"]

XML_URLS = list_folder("")

OUT_URLS = []

while len(XML_URLS) != 0:
    CURRENT = XML_URLS.pop()
    if ".xml" in CURRENT['link']:
        OUT_URLS.append(CURRENT['link'])
    elif ".zip" in CURRENT['link']:
        continue
    else:
        XML_URLS += list_folder(CURRENT['justFileName'])
    
def get_xml(XML_URL):
    r = requests.get(XML_URL)
    filename = XML_URL.split("/")[-1]
    
    print(filename)
    
    path = Path("data/raw/bill_xml/") / filename
    if path.exists():
        return
    with open(f"data/raw/bill_xml/{filename}", "wb") as file:
        file.write(r.content)

for url in OUT_URLS:
    get_xml(url)
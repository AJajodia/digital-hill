from pathlib import Path

import pandas as pd
import requests

members = pd.read_csv("data/processed/members.csv")

# thank god Neeltje helped me with this
URL = "https://app-pub-pri-elastic.azurewebsites.net/search"
HEADERS = {"Content-Type": "application/json", "Accept": "application/json", "Origin": "https://bioguide.congress.gov"}

def get_bio(bioguide_id):
    out_path = Path(f"data/raw/bios/{bioguide_id}.html")
    print(bioguide_id)

    if out_path.exists():
        return
    payload = {
        "index": "bioguideprofiles",
        "matches": [{"fields": ["usCongressBioId"], "query": bioguide_id}],
        "applicationName": "bioguide.house.gov",
    }

    r = requests.post(URL, json=payload, headers=HEADERS)
    
    bio = r.json()["filteredHits"][0]['profileText']
    
    return bio
    
ids = members["bioguide_id"].dropna().unique()
bios = [get_bio(id) for id in ids]

pd.DataFrame({"bioguide_id": ids, "bio": bios}).to_csv("data/processed/bios.csv", index=False)

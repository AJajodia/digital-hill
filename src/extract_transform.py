import pandas as pd
import xml.etree.ElementTree as ET
from tqdm import tqdm
import numpy as np
import os
from dotenv import load_dotenv
load_dotenv()

# do members processing
members = pd.read_csv("data/raw/HS119_members.csv")
members = members.drop(labels = members.columns[8:], axis=1).dropna(subset=["bioguide_id"])
members["party"] = members["party_code"].replace({
    100: "Democrat",
    200: "Republican",
    328: "Independent"
})
members = members.drop(labels=["party_code"], axis=1)
members.to_csv("data/processed/members.csv", index=False)

# do bills processing
import pandas as pd
from pathlib import Path

folder = Path("data/raw/bill_xml")

bills = pd.DataFrame()

def grab_text(tree, tag):
    content = tree.findtext(tag)
    return content.strip() if content else None

def parse_xml(path):
    bill_tree = ET.parse(path).getroot().find("bill")
    if bill_tree is None:
        return
    committee = grab_text(bill_tree, "committees/item/name")
    sponsor = grab_text(bill_tree, "sponsors/item/bioguideId")

    bill_info = {
        "type": grab_text(bill_tree, "type"),
        "number": grab_text(bill_tree, "number"),
        "introducedDate": grab_text(bill_tree, "introducedDate"),
        "sponsor": sponsor,
        "title": grab_text(bill_tree, "title"),
        "committee": committee
    }
    
    edge_info = [
        {
            "type": grab_text(bill_tree, "type"),
            "number": grab_text(bill_tree, "number"),
            "sponsor": sponsor,
            "cosponsor": grab_text(cosponsor_tree, "bioguideId")
        } for cosponsor_tree in bill_tree.findall("cosponsors/item")
    ]
    
    return bill_info, edge_info

bills = []
cosponsors = []

for file in tqdm(list(folder.iterdir())):
    bill_info, edge_info = parse_xml(file)
    bills.append(bill_info)
    cosponsors += edge_info
    
pd.DataFrame(bills).to_csv("data/processed/bills.csv", index=False)
pd.DataFrame(cosponsors).to_csv("data/processed/cosponsors.csv", index=False)

# get bios
import requests

members = pd.read_csv("data/processed/members.csv")

# thank god Neeltje helped me with this
URL = "https://app-pub-pri-elastic.azurewebsites.net/search"
HEADERS = {"Content-Type": "application/json", "Accept": "application/json", "Origin": "https://bioguide.congress.gov"}

def get_bio(bioguide_id):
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

# do bios processing
from sklearn.decomposition import PCA
from google import genai
import time

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def embed(s):
    result = client.models.embed_content(
            model="gemini-embedding-2",
            contents=s
    )
    return np.array(result.embeddings[0].values)

bios = pd.read_csv("data/processed/bios.csv")

vectors = []

for bio in tqdm(bios["bio"]):
    vectors.append(embed(bio))
    time.sleep(1.0)

np.save('data/raw/bio_embeddings.npy', np.array(vectors))

bios = pd.read_csv("data/processed/bios.csv")
bio_embeddings = PCA(n_components=2).fit_transform(np.load('data/raw/bio_embeddings.npy'))

bios["embedding_1"] = bio_embeddings[:, 0]
bios["embedding_2"] = bio_embeddings[:, 1]

bios.to_csv("data/processed/bios.csv", index=False)
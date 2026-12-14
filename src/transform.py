import pandas as pd
import xml.etree.ElementTree as ET
from tqdm import tqdm
import numpy as np
from sklearn.decomposition import PCA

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

# do bios processing

bios = pd.read_csv("data/processed/bios.csv")
bio_embeddings = PCA(n_components=2).fit_transform(np.load('data/raw/bio_embeddings.npy'))

bios["embedding_1"] = bio_embeddings[:, 0]
bios["embedding_2"] = bio_embeddings[:, 1]

bios.to_csv("data/processed/bios.csv", index=False)
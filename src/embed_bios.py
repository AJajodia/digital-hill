import os
import time

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from google import genai
from tqdm import tqdm

load_dotenv()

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
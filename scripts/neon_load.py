import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
url = os.environ["NEON_DATABASE_URL_UNPOOLED"].replace("postgresql://", "postgresql+psycopg://")
engine = create_engine(url)

folder = Path("data/processed/")

table_names = ["bills", "bios", "cosponsors", "members"]

for table in table_names:
    data = pd.read_csv(folder / (table + ".csv"))
    data.to_sql(table, con=engine, index=False, if_exists="replace", chunksize=1000, method="multi")
import re
import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "DataCoSupplyChainDataset.csv")
TABLE_NAME = "orders"
CHUNK_SIZE = 10_000


def clean_column_name(col: str) -> str:
    col = col.strip().lower()
    col = re.sub(r"[^a-z0-9]+", "_", col)
    col = col.strip("_")
    return col


def main():
    print("Reading CSV...")
    df = pd.read_csv(CSV_PATH, encoding="latin-1")
    print(f"  Loaded {len(df):,} rows, {len(df.columns)} columns")

    df.columns = [clean_column_name(c) for c in df.columns]
    print(f"  Cleaned columns: {list(df.columns)}")

    engine = create_engine(DATABASE_URL)

    with engine.begin() as conn:
        conn.execute(text(f"DROP TABLE IF EXISTS {TABLE_NAME} CASCADE"))

    print(f"Uploading to table '{TABLE_NAME}' in chunks of {CHUNK_SIZE:,}...")
    df.to_sql(
        TABLE_NAME,
        engine,
        if_exists="fail",
        index=False,
        chunksize=CHUNK_SIZE,
        method="multi",
    )
    print("Done.")


if __name__ == "__main__":
    main()

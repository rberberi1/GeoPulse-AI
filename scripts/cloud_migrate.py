"""
Migrates the orders table from local Docker Postgres to Neon Cloud Postgres.
Safe to re-run: drops and recreates the destination table each time.
"""
import os
import sys
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
import pandas as pd

load_dotenv()

TABLE      = "orders"
CHUNK_SIZE = 10_000


def make_engine(url: str, label: str):
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    try:
        engine = create_engine(url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"  [{label}] Connected.")
        return engine
    except Exception as e:
        print(f"  [{label}] Connection failed: {e}")
        sys.exit(1)


def main():
    print("=" * 50)
    print("  GeoPulse AI — Cloud Migration")
    print("=" * 50)

    # ── Connections ───────────────────────────────────────────────────────────
    local_url = (
        f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )
    cloud_url = os.getenv("DATABASE_URL", "")

    if not cloud_url:
        print("ERROR: DATABASE_URL is not set in .env")
        sys.exit(1)

    print("\nConnecting to source (local Docker Postgres)...")
    source = make_engine(local_url, "Source")

    print("Connecting to destination (Neon Cloud)...")
    dest = make_engine(cloud_url, "Destination")

    # ── Read source ───────────────────────────────────────────────────────────
    with source.connect() as conn:
        total = conn.execute(text(f"SELECT COUNT(*) FROM {TABLE}")).scalar()

    print(f"\nReading {total:,} rows from local '{TABLE}' table...")
    with source.connect() as conn:
        df = pd.read_sql(f"SELECT * FROM {TABLE}", conn)
    print(f"  Loaded {len(df):,} rows into memory.")

    # ── Write to Neon ─────────────────────────────────────────────────────────
    print(f"\nWriting to Neon (chunks of {CHUNK_SIZE:,})...")

    # Drop first to avoid the pg_type composite-type conflict
    with dest.begin() as conn:
        conn.execute(text(f"DROP TABLE IF EXISTS {TABLE} CASCADE"))

    df.to_sql(
        TABLE,
        dest,
        if_exists="fail",
        index=False,
        chunksize=CHUNK_SIZE,
        method="multi",
    )
    print(f"  Wrote {len(df):,} rows.")

    # ── Verify ────────────────────────────────────────────────────────────────
    print("\nVerifying...")
    with dest.connect() as conn:
        cloud_count = conn.execute(text(f"SELECT COUNT(*) FROM {TABLE}")).scalar()

    if cloud_count == total:
        print(f"  Source: {total:,} rows")
        print(f"  Neon:   {cloud_count:,} rows")
        print("\nCloud Connection Successful")
    else:
        print(f"  WARNING: Row count mismatch — source={total:,}, neon={cloud_count:,}")
        sys.exit(1)


if __name__ == "__main__":
    main()

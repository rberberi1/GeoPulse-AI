"""
Docker entrypoint: seeds the database and inbox on first run, then starts Streamlit.
Safe to restart — skips steps that are already done.
"""
import os
import subprocess
import sys
import time
from pathlib import Path


def _db_url() -> str:
    url = os.getenv("DATABASE_URL", "")
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg2://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


def wait_for_db(retries: int = 15, delay: int = 3):
    from sqlalchemy import create_engine, text
    url = _db_url()
    for attempt in range(1, retries + 1):
        try:
            engine = create_engine(url)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"[DB] Connected successfully.")
            return engine
        except Exception as e:
            print(f"[DB] Attempt {attempt}/{retries} failed: {e}. Retrying in {delay}s...")
            time.sleep(delay)
    print("[DB] Could not connect after all retries. Exiting.")
    sys.exit(1)


def orders_loaded(engine) -> bool:
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM orders")).scalar()
            return count > 0
    except Exception:
        return False


def inbox_populated() -> bool:
    return bool(list(Path("data/inbox").glob("email_*.txt")))


def run(cmd: list[str]):
    result = subprocess.run(cmd, check=True)
    return result


print("=" * 50)
print("  GeoPulse AI — Starting Up")
print("=" * 50)

# Step 1: Wait for Postgres
print("\n[1/3] Waiting for database...")
engine = wait_for_db()

# Step 2: Ingest data if orders table is empty
print("\n[2/3] Checking dataset...")
if orders_loaded(engine):
    print("[OK] Orders table already populated — skipping ingestion.")
else:
    print("[...] Loading dataset into PostgreSQL (this may take a minute)...")
    run([sys.executable, "scripts/ingest_data.py"])
    print("[OK] Dataset loaded.")

# Step 3: Generate synthetic emails if inbox is empty
print("\n[3/3] Checking email inbox...")
if inbox_populated():
    print("[OK] Inbox already has emails — skipping generation.")
else:
    print("[...] Generating synthetic email inbox...")
    run([sys.executable, "scripts/generate_emails.py"])
    print("[OK] Inbox populated.")

# Step 4: Hand off to Streamlit
print("\n[OK] All systems ready. Launching dashboard...\n")
os.execvp("streamlit", [
    "streamlit", "run", "app/dashboard.py",
    "--server.port=8501",
    "--server.address=0.0.0.0",
    "--server.headless=true",
])

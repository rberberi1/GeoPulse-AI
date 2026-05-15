import os
import random
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

load_dotenv()

def _db_url() -> str:
    url = os.getenv("DATABASE_URL", "")
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg2://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url

DATABASE_URL = _db_url()

INBOX_DIR = Path(__file__).parent.parent / "data" / "inbox"
INBOX_DIR.mkdir(parents=True, exist_ok=True)

TONES = [
    "professional and polite, first follow-up",
    "frustrated and passive-aggressive, with a couple of typos",
    "very angry, using some ALL CAPS, demanding immediate resolution",
    "sarcastic and fed up, this is their third email",
    "confused and panicked, with run-on sentences and typos",
    "formal corporate supplier tone, citing SLA terms",
    "casual and friendly but clearly worried about the delay",
    "threatening to cancel the contract if not resolved today",
    "exhausted and resigned, been chasing this for weeks",
    "polite but firm second reminder, cc'ing a manager",
]


def fetch_orders(engine):
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT order_id, customer_city, order_status FROM orders ORDER BY RANDOM() LIMIT 10")
        ).fetchall()
    return rows


def build_prompt(order_id: int, city: str, status: str, tone: str) -> list:
    system = SystemMessage(content=(
        "You generate realistic synthetic supply chain emails for a test dataset. "
        "Each email must include: Subject:, From:, To:, a blank line, then the body. "
        "Output only the raw email text — no preamble, no commentary."
    ))
    user = HumanMessage(content=(
        f"Write a {tone} email about Order #{order_id}.\n"
        f"The order is currently '{status}' and is linked to {city}.\n\n"
        "The sender can be either a frustrated customer or a supplier. "
        "Reference the city and order status naturally. "
        "Make it feel like a real email someone dashed off — "
        "not a template. Vary sentence length and structure to match the tone."
    ))
    return [system, user]


def main():
    engine = create_engine(DATABASE_URL)
    llm = ChatAnthropic(model="claude-haiku-4-5-20251001", api_key=os.getenv("ANTHROPIC_API_KEY"))

    rows = fetch_orders(engine)
    print(f"Fetched {len(rows)} orders. Generating emails...\n")

    tones = random.sample(TONES, len(TONES))  # shuffle so we get varied tones

    for i, (order_id, city, status) in enumerate(rows):
        tone = tones[i % len(tones)]
        messages = build_prompt(order_id, city, status, tone)

        response = llm.invoke(messages)
        email_text = response.content.strip()

        out_path = INBOX_DIR / f"email_{order_id}.txt"
        out_path.write_text(email_text, encoding="utf-8")
        print(f"[{i+1}/10] Saved {out_path.name}  (tone: {tone})")

    print(f"\nDone. Emails written to {INBOX_DIR}")


if __name__ == "__main__":
    main()

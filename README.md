# GeoPulse AI

A supply chain intelligence platform that reads customer and supplier emails, cross-references them against a live order database, and uses a team of AI agents to assess risk, audit logistics, and draft professional replies — all visualised in a real-time dashboard.

---

## What It Does

1. **Ingests** a 180k-row supply chain dataset into a PostgreSQL database.
2. **Generates** a synthetic email inbox of realistic customer/supplier complaints using an LLM.
3. **Processes** each email through a multi-agent LangGraph pipeline that runs in parallel.
4. **Displays** the full analysis — risk score, logistics notes, order map, and a drafted reply — in a Streamlit dashboard.

---

## How the Agent Pipeline Works

```
Email Input
    │
    ▼
[Intake Clerk]        → Extracts order ID, issue category, sentiment
    │
    ▼
[DB Validator]        → Looks up the order in PostgreSQL
    │
    ├──────────────────────────────┐
    ▼                              ▼
[Logistics Auditor]         [Risk Analyst]          ← run in PARALLEL
Analyses shipping delay     Scores churn/refund risk
sets logistics_notes        sets priority + risk_score
    │                              │
    └──────────────┬───────────────┘
                   ▼
         [Response Drafter]   → Writes the final customer reply
```

All agents share a single state object. The two middle agents run concurrently and their outputs are merged before the response is drafted.

---

## Project Structure

```
GeoPulse AI/
├── app/
│   └── dashboard.py          # Streamlit UI
├── agents/
│   └── orchestrator.py       # LangGraph multi-agent graph
├── scripts/
│   ├── ingest_data.py        # Load CSV → PostgreSQL
│   └── generate_emails.py    # Generate synthetic inbox with LLM
├── data/
│   ├── DataCoSupplyChainDataset.csv
│   ├── inbox/                # Generated .txt emails
│   └── outbox/final_replies/ # Approved replies saved here
├── .env                      # DB + API credentials
├── docker-compose.yml        # PostgreSQL container
└── requirements.txt
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Dashboard | Streamlit, streamlit-folium, streamlit-aggrid |
| Agent Framework | LangGraph, LangChain |
| LLM | Anthropic Claude (Haiku) |
| Database | PostgreSQL 15 (Docker) + SQLAlchemy |
| Data | pandas, psycopg2 |
| Map | Folium (CartoDB Positron tiles) |

---

## Setup & Installation

### 1. Prerequisites

- Python 3.11+
- Docker Desktop running

### 2. Clone and create virtual environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```
DB_USER=admin
DB_PASSWORD=password123
DB_NAME=supply_chain
DB_HOST=localhost
DB_PORT=5433

ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...        # optional, not used by default
```

### 5. Start the database

```bash
docker-compose up -d
```

---

## Running the Project

Run these steps in order the first time. After that, only Step 3 is needed.

### Step 1 — Load the dataset

```bash
python scripts/ingest_data.py
```

Reads `data/DataCoSupplyChainDataset.csv` and loads all 180,519 rows into the `orders` table.

### Step 2 — Generate the email inbox

```bash
python scripts/generate_emails.py
```

Picks 10 random orders and uses the LLM to write realistic supplier/customer emails with mixed tones (professional, angry, frustrated, etc.). Saves them to `data/inbox/`.

### Step 3 — Launch the dashboard

```bash
venv\Scripts\streamlit run app\dashboard.py
```

Open `http://localhost:8501` in your browser.

---

## Using the Dashboard

1. **Select an email** from the sidebar dropdown.
2. The email content appears in the main panel.
3. Click **"Process with GeoPulse Agent"** to run the full pipeline.
4. Watch the live agent logs as each node completes.
5. Review the results:
   - **Priority / Risk Score / Issue Category** — top metrics
   - **Agent Intelligence** — expand to see the logistics note and risk reasoning
   - **Order Record** — full database row for the order
   - **Order Location** — map pin for the delivery address
   - **Suggested Response** — editable AI-drafted reply
6. Click **"Approve & Send Email"** to save the reply to `data/outbox/final_replies/`.
7. Click **"Escalate to Human"** to simulate routing the ticket to a manager.

---

## Re-running & Testing

Test the agent pipeline directly (no UI):

```bash
python agents/orchestrator.py
```

Picks a random inbox email, runs the full graph, and prints the state to the terminal.

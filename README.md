# GeoPulse AI

A supply chain intelligence platform that reads customer and supplier emails, cross-references them against a live order database, and uses a team of AI agents to assess risk, audit logistics, and draft professional replies — all visualised in a real-time Streamlit dashboard.

---

## Agent Architecture

```mermaid
flowchart TD
    INPUT(["📧  Incoming Email"]):::io
    INPUT --> CLERK

    CLERK["🗂️  Intake Clerk
    ─────────────────────
    Extracts order ID
    Issue category · Sentiment"]:::agent

    CLERK --> DB

    DB["🗄️  DB Validator
    ─────────────────────
    Looks up the order
    in PostgreSQL"]:::agent

    DB --> PARALLEL

    subgraph PARALLEL ["⚡  Parallel Execution"]
        direction LR
        LOG["🚚  Logistics Auditor
        ─────────────────────
        Shipping mode & route
        Delay vs schedule
        Generates tech note"]:::logistics

        RISK["⚠️  Risk Analyst
        ─────────────────────
        Scores risk 0 – 100
        Sets priority level
        Low · Medium · High"]:::risk
    end

    DB --> LOG
    DB --> RISK

    LOG --> DRAFTER
    RISK --> DRAFTER

    DRAFTER["✍️  Response Drafter
    ─────────────────────
    Combines all agent outputs
    Writes professional reply
    Tone-matched to priority"]:::drafter

    DRAFTER --> OUTPUT

    OUTPUT(["📬  AI Response
    Risk Score · Priority · Order Record"]):::io

    classDef io        fill:#1a1a2e,stroke:#4a7c59,stroke-width:2px,color:#ffffff,rx:20
    classDef agent     fill:#ffffff,stroke:#c8bfb5,stroke-width:1.5px,color:#2c2420
    classDef logistics fill:#dbeeff,stroke:#3a8fbf,stroke-width:2px,color:#1a3a5c
    classDef risk      fill:#fff0db,stroke:#d4851a,stroke-width:2px,color:#5c3500
    classDef drafter   fill:#e6f4eb,stroke:#4a7c59,stroke-width:2px,color:#1a3d28
```

> **Intake Clerk** and **DB Validator** run sequentially first. Then **Logistics Auditor** and **Risk Analyst** execute in parallel. LangGraph fans their outputs back in before the **Response Drafter** fires.

---

## What It Does

1. **Ingests** a 180,519-row supply chain dataset into PostgreSQL (Neon Cloud).
2. **Generates** a synthetic email inbox of realistic customer/supplier complaints using Claude.
3. **Processes** each email through a parallel multi-agent LangGraph pipeline.
4. **Displays** the full analysis — risk score, logistics notes, order map, and a drafted reply — in a live Streamlit dashboard.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Dashboard | Streamlit, streamlit-folium, streamlit-aggrid |
| Agent Framework | LangGraph, LangChain |
| LLM | Anthropic Claude Haiku |
| Database | PostgreSQL via Neon Cloud + SQLAlchemy |
| Data Processing | pandas, psycopg2-binary |
| Map | Folium (CartoDB Positron) |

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
│   ├── generate_emails.py    # Generate synthetic inbox with LLM
│   └── cloud_migrate.py      # Migrate local DB → Neon Cloud
├── data/
│   ├── inbox/                # Synthetic .txt emails
│   └── outbox/final_replies/ # Approved replies saved here
├── .env.example              # Environment variable template
├── docker-compose.yml        # Local PostgreSQL container
└── requirements.txt
```

---

## Streamlit Cloud Deployment

The app is deployable directly to [Streamlit Cloud](https://streamlit.io/cloud).

**Main file:** `app/dashboard.py`

**Required secrets (paste in app Settings → Secrets):**

```toml
DATABASE_URL = "postgresql://..."
ANTHROPIC_API_KEY = "sk-ant-..."
```

---

## Local Setup

### Prerequisites

- Python 3.11+
- Docker Desktop (for local PostgreSQL)

### 1. Clone and create virtual environment

```bash
python -m venv venv
source venv/Scripts/activate   # Windows
# source venv/bin/activate      # Mac/Linux
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

Copy `.env.example` to `.env` and fill in your values:

```
DB_USER=admin
DB_PASSWORD=password123
DB_NAME=supply_chain
DB_HOST=localhost
DB_PORT=5433
DATABASE_URL=postgresql://...   # Neon Cloud URL
ANTHROPIC_API_KEY=sk-ant-...
```

### 4. Start the database and seed data

```bash
docker-compose up -d
python scripts/ingest_data.py
python scripts/generate_emails.py
```

### 5. Launch the dashboard

```bash
streamlit run app/dashboard.py
```

Open `http://localhost:8501`.

---

## Using the Dashboard

1. Select an email from the sidebar.
2. Click **"Process with GeoPulse Agent"** to run the pipeline.
3. Watch live agent logs as each node completes.
4. Review **Priority**, **Risk Score**, **Logistics Notes**, the order record, and the map.
5. Edit the AI-drafted reply and click **"Approve & Send"** or **"Escalate to Human"**.

---

## Running the Agent Without the UI

```bash
python agents/orchestrator.py
```

Picks a random inbox email, runs the full graph, and prints all agent outputs to the terminal.

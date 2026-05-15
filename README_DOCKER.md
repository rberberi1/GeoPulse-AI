# Running GeoPulse AI with Docker

The entire stack — PostgreSQL database and Streamlit dashboard — runs with a single command.

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- Your `.env` file configured with real API keys (see below)

---

## 1. Configure environment variables

Copy the example file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```
DB_USER=admin
DB_PASSWORD=password123
DB_NAME=supply_chain
DB_HOST=localhost
DB_PORT=5433

ANTHROPIC_API_KEY=sk-ant-your-key-here
OPENAI_API_KEY=sk-your-key-here
```

> `DB_HOST` and `DB_PORT` are for local development only.  
> Inside Docker, the app connects to the `db` service automatically.

---

## 2. Start the system

```bash
docker-compose up --build
```

That's it. Docker will:

| Step | What happens |
|---|---|
| Build the image | Installs all Python dependencies |
| Start PostgreSQL | Waits until the database is healthy |
| Start the app | Runs the entrypoint which seeds data automatically |
| Seed the database | Loads 180k rows from the CSV (first run only, ~1 min) |
| Populate the inbox | Generates 10 synthetic emails using the LLM (first run only) |
| Launch Streamlit | Opens the dashboard on port 8501 |

Once you see `You can now view your Streamlit app`, open your browser at:

```
http://localhost:8501
```

---

## Subsequent Runs

On every restart after the first, the data is already in the database and the inbox is populated — startup takes only a few seconds:

```bash
docker-compose up
```

---

## Useful Commands

```bash
# Run in background
docker-compose up --build -d

# View live logs
docker-compose logs -f

# Stop everything
docker-compose down

# Stop and delete the database volume (full reset)
docker-compose down -v

# Open a shell inside the app container
docker-compose exec app bash

# Manually re-run the ingestion script
docker-compose exec app python scripts/ingest_data.py

# Manually regenerate the email inbox
docker-compose exec app python scripts/generate_emails.py
```

---

## Architecture

```
┌─────────────────────────────────────┐
│           docker-compose            │
│                                     │
│  ┌─────────────┐  ┌──────────────┐  │
│  │  geopulse_  │  │ geopulse_app │  │
│  │     db      │  │              │  │
│  │             │  │  Streamlit   │  │
│  │ PostgreSQL  │◄─│  + Agents    │  │
│  │    :5432    │  │    :8501     │  │
│  └─────────────┘  └──────────────┘  │
│                                     │
│  Volume: postgres_data (persists)   │
│  Volume: ./data (CSV + inbox)       │
└─────────────────────────────────────┘
```

The `app` service will not start until the `db` service passes its health check, so there is no risk of the app starting before the database is ready.

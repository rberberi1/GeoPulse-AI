import os
import operator
from typing import Annotated, Optional

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from typing_extensions import TypedDict

load_dotenv()

# ── Database ──────────────────────────────────────────────────────────────────

def _make_engine():
    url = os.getenv("DATABASE_URL", "")
    # Ensure SQLAlchemy uses the psycopg2 driver
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return create_engine(url, pool_pre_ping=True, connect_args={"sslmode": "require"})

_engine = _make_engine()

# ── Structured extraction schema ──────────────────────────────────────────────

class ExtractedInfo(BaseModel):
    order_id: Optional[int] = Field(None, description="Numeric order ID found in the email, e.g. 19169")
    issue_category: str = Field(description="One of: Delay, Fraud, Cancellation, Update, Inquiry, Other")
    sentiment: str = Field(description="One of: Positive, Neutral, Frustrated, Angry, Urgent")

# ── Shared state ──────────────────────────────────────────────────────────────

class OrchestratorState(TypedDict):
    raw_email: str
    extracted_info: Optional[ExtractedInfo]
    db_record: Optional[dict]
    priority: str           # Low | Medium | High  — written by risk_analyst
    logistics_notes: str    # technical delay analysis — written by logistics_auditor
    risk_score: int         # 0-100 — written by risk_analyst
    ai_response: str        # final drafted reply — written by response_drafter
    logs: Annotated[list[str], operator.add]

# ── LLM ──────────────────────────────────────────────────────────────────────

_llm = ChatAnthropic(
    model="claude-haiku-4-5-20251001",
    api_key=os.getenv("ANTHROPIC_API_KEY"),
)
_extractor = _llm.with_structured_output(ExtractedInfo)

# ── Node A: Intake Clerk ──────────────────────────────────────────────────────

def intake_clerk(state: OrchestratorState) -> dict:
    logs = ["[Intake Clerk] Parsing email with LLM..."]
    prompt = (
        "You are a supply chain intake agent. Extract structured information from the email.\n"
        "Find the order ID — it is always a number, often written as 'Order #XXXXX'.\n"
        "Classify the issue category and rate the sender's sentiment.\n\n"
        f"EMAIL:\n{state['raw_email']}"
    )
    result: ExtractedInfo = _extractor.invoke(prompt)
    if result.order_id:
        logs.append(
            f"  -> Extracted order_id={result.order_id}, "
            f"category={result.issue_category}, sentiment={result.sentiment}"
        )
    else:
        logs.append("  -> No order_id found in email.")
    return {"extracted_info": result, "logs": logs}

# ── Node B: DB Validator ──────────────────────────────────────────────────────

def db_validator(state: OrchestratorState) -> dict:
    logs = ["[DB Validator] Looking up order in Postgres..."]
    info: Optional[ExtractedInfo] = state.get("extracted_info")

    if not info or not info.order_id:
        logs.append("  -> Skipped: no order_id to look up.")
        return {"logs": logs}

    with _engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM orders WHERE order_id = :oid LIMIT 1"),
            {"oid": info.order_id},
        ).mappings().fetchone()

    if row:
        record = dict(row)
        logs.append(
            f"  -> Found order {info.order_id}: status={record.get('order_status')}, "
            f"city={record.get('order_city')}, shipping={record.get('shipping_mode')}"
        )
        return {"db_record": record, "logs": logs}

    logs.append(f"  -> Order {info.order_id} not found in database.")
    return {"logs": logs}

# ── Node C: Logistics Auditor (parallel) ─────────────────────────────────────

def logistics_auditor(state: OrchestratorState) -> dict:
    logs = ["[Logistics Auditor] Analyzing shipping performance..."]
    record = state.get("db_record")

    if not record:
        logs.append("  -> No DB record — skipping logistics analysis.")
        return {"logistics_notes": "No order data available for logistics analysis.", "logs": logs}

    days_actual    = record.get("days_for_shipping_real") or 0
    days_scheduled = record.get("days_for_shipment_scheduled") or 0
    shipping_mode  = record.get("shipping_mode", "Unknown")
    delivery_status = record.get("delivery_status", "Unknown")
    origin_country = record.get("order_country", "Unknown")
    dest_city      = record.get("order_city", "Unknown")
    delay_days     = int(days_actual) - int(days_scheduled)

    prompt = (
        "You are a senior logistics analyst. Write a concise technical note (2-3 sentences) "
        "explaining the shipping performance for this order. Be specific about shipping mode, "
        "route characteristics, and the operational reason for any delay.\n\n"
        f"Facts:\n"
        f"- Shipping mode: {shipping_mode}\n"
        f"- Scheduled days: {days_scheduled} | Actual days: {days_actual} "
        f"({'+'+ str(delay_days) if delay_days >= 0 else str(delay_days)} days)\n"
        f"- Delivery status: {delivery_status}\n"
        f"- Route: {origin_country} -> {dest_city}\n\n"
        "Output only the technical note, no preamble."
    )
    notes = _llm.invoke([HumanMessage(content=prompt)]).content.strip()

    if delay_days > 0:
        logs.append(f"  -> Delay of {delay_days}d detected via {shipping_mode}. Note generated.")
    else:
        logs.append(f"  -> Shipment on schedule via {shipping_mode}. Note generated.")

    return {"logistics_notes": notes, "logs": logs}

# ── Node D: Risk Analyst (parallel) ──────────────────────────────────────────

def risk_analyst(state: OrchestratorState) -> dict:
    logs = ["[Risk Analyst] Evaluating order risk profile..."]
    info   = state.get("extracted_info")
    record = state.get("db_record")

    if not record or not info:
        logs.append("  -> Insufficient data. Defaulting to Low / score 0.")
        return {"priority": "Low", "risk_score": 0, "logs": logs}

    order_total  = float(record.get("order_item_total") or 0)
    sentiment    = (info.sentiment or "").strip().lower()
    late_risk    = bool(record.get("late_delivery_risk"))
    order_status = (record.get("order_status") or "").upper()

    # Additive risk scoring
    score = 10  # baseline
    if sentiment == "angry":       score += 30
    elif sentiment == "urgent":    score += 20
    elif sentiment == "frustrated": score += 15
    if order_total > 200:          score += 20
    if late_risk:                  score += 20
    if order_status in ("CANCELED", "PENDING"): score += 10
    if order_total > 200 and sentiment == "angry": score += 10  # compound escalation
    score = min(score, 100)

    # Priority gate: High requires BOTH high-value AND angry
    if order_total > 200 and sentiment == "angry":
        priority = "High"
        logs.append(
            f"  -> HIGH PRIORITY: High-value order (${order_total:.2f}) + Angry sentiment. "
            f"Risk={score}/100. Churn/refund risk elevated."
        )
    elif score >= 45:
        priority = "Medium"
        logs.append(f"  -> MEDIUM PRIORITY: Risk={score}/100. Monitoring recommended.")
    else:
        priority = "Low"
        logs.append(f"  -> LOW PRIORITY: Risk={score}/100. Standard handling.")

    return {"priority": priority, "risk_score": score, "logs": logs}

# ── Node E: Response Drafter (fan-in) ────────────────────────────────────────

def response_drafter(state: OrchestratorState) -> dict:
    logs = ["[Response Drafter] Composing final response from all agent inputs..."]
    info   = state.get("extracted_info")
    record = state.get("db_record")

    if not info or not record:
        logs.append("  -> Cannot draft: missing order data.")
        return {"ai_response": "Unable to generate response — order data not found.", "logs": logs}

    priority        = state.get("priority", "Low")
    risk_score      = state.get("risk_score", 0)
    logistics_notes = state.get("logistics_notes", "N/A")
    late            = "YES" if record.get("late_delivery_risk") else "NO"

    priority_instruction = (
        "This is a HIGH PRIORITY case. Acknowledge the urgency immediately, "
        "offer a concrete resolution or escalation path, and provide a direct contact."
        if priority == "High" else
        "This is a MEDIUM PRIORITY case. Be empathetic and proactive in your response."
        if priority == "Medium" else
        "Handle with standard professionalism."
    )

    prompt = (
        "You are a senior supply chain customer service agent at GeoPulse.\n"
        "Draft a professional, empathetic reply grounded entirely in the facts below.\n\n"
        f"ORIGINAL EMAIL:\n{state['raw_email']}\n\n"
        f"ORDER FACTS:\n"
        f"- Order #{info.order_id} | Status: {record.get('order_status')} | Delivery: {record.get('delivery_status')}\n"
        f"- Shipping: {record.get('shipping_mode')} | Scheduled: {record.get('days_for_shipment_scheduled')}d "
        f"| Actual: {record.get('days_for_shipping_real')}d | Late risk: {late}\n"
        f"- Destination: {record.get('order_city')}, {record.get('order_country')}\n"
        f"- Product: {record.get('product_name')} ({record.get('category_name')})\n\n"
        f"LOGISTICS ANALYSIS:\n{logistics_notes}\n\n"
        f"RISK ASSESSMENT:\n"
        f"- Priority: {priority} | Risk Score: {risk_score}/100\n\n"
        f"TONE INSTRUCTION: {priority_instruction}\n\n"
        "Output: Subject:, From:, To:, blank line, body. Professional but warm."
    )
    response = _llm.invoke([HumanMessage(content=prompt)]).content.strip()
    logs.append(f"  -> Response drafted. Priority={priority}, Risk={risk_score}/100.")
    return {"ai_response": response, "logs": logs}

# ── Graph ─────────────────────────────────────────────────────────────────────

def build_graph():
    builder = StateGraph(OrchestratorState)

    builder.add_node("intake_clerk",      intake_clerk)
    builder.add_node("db_validator",      db_validator)
    builder.add_node("logistics_auditor", logistics_auditor)
    builder.add_node("risk_analyst",      risk_analyst)
    builder.add_node("response_drafter",  response_drafter)

    # Linear start
    builder.add_edge(START,          "intake_clerk")
    builder.add_edge("intake_clerk", "db_validator")

    # Fan-out: db_validator -> both parallel agents
    builder.add_edge("db_validator", "logistics_auditor")
    builder.add_edge("db_validator", "risk_analyst")

    # Fan-in: both parallel agents -> response_drafter
    builder.add_edge("logistics_auditor", "response_drafter")
    builder.add_edge("risk_analyst",      "response_drafter")

    builder.add_edge("response_drafter", END)
    return builder.compile()

graph = build_graph()

# ── Test harness ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import json
    import random
    from pathlib import Path

    inbox = Path(__file__).parent.parent / "data" / "inbox"
    chosen = random.choice(list(inbox.glob("email_*.txt")))
    raw_email = chosen.read_text(encoding="utf-8")

    print(f"=== Running parallel orchestrator on: {chosen.name} ===\n")
    print(raw_email[:400], "\n[...]\n")

    final_state = graph.invoke({
        "raw_email":        raw_email,
        "extracted_info":   None,
        "db_record":        None,
        "priority":         "Low",
        "logistics_notes":  "",
        "risk_score":       0,
        "ai_response":      "",
        "logs":             [],
    })

    print("=== LOGS ===")
    for line in final_state["logs"]:
        print(line)

    print("\n=== EXTRACTED INFO ===")
    if final_state["extracted_info"]:
        print(final_state["extracted_info"].model_dump_json(indent=2))

    print(f"\n=== RISK ASSESSMENT ===")
    print(f"Priority:   {final_state['priority']}")
    print(f"Risk Score: {final_state['risk_score']}/100")

    print(f"\n=== LOGISTICS NOTES ===")
    print(final_state["logistics_notes"])

    print(f"\n=== AI RESPONSE ===")
    print(final_state["ai_response"])

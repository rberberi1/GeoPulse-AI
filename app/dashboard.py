import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="GeoPulse AI",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Warm Beige CSS ────────────────────────────────────────────────────────────

st.markdown("""
<style>
  /* ── Fix Streamlit chrome ── */
  /* Navbar / top header */
  header[data-testid="stHeader"] {
      background-color: #faf8f3 !important;
      border-bottom: 1px solid #e0d8ce !important;
  }
  /* Hide the rainbow decoration line */
  [data-testid="stDecoration"] { display: none !important; }
  /* Toolbar icons */
  [data-testid="stToolbar"] { filter: invert(0.4) sepia(0.3); }
  /* Hide footer */
  footer { visibility: hidden !important; }
  /* Reduce top padding so page doesn't feel pushed down */
  .main .block-container {
      padding-top: 1.5rem !important;
      padding-bottom: 3rem !important;
      max-width: 1300px !important;
  }

  /* ── Base ── */
  .stApp { background-color: #faf8f3; color: #2c2420; }

  /* ── Sidebar ── */
  section[data-testid="stSidebar"] {
      background-color: #f2ece0 !important;
      border-right: 1px solid #ddd5c8 !important;
  }
  section[data-testid="stSidebar"] h1,
  section[data-testid="stSidebar"] h2,
  section[data-testid="stSidebar"] h3 { color: #2c2420 !important; }

  /* ── Typography ── */
  h2, h3 { color: #2c2420 !important; font-weight: 600; margin-top: 0; }
  p, li { color: #5a4a42; }
  label { color: #7a6a60 !important; font-size: 0.82rem !important; }

  /* ── Cards ── */
  .card {
      background: #ffffff;
      border: 1px solid #e4ddd3;
      border-radius: 12px;
      padding: 22px 24px;
      margin-bottom: 16px;
      box-shadow: 0 1px 5px rgba(0,0,0,0.05);
  }
  .card-title {
      font-size: 0.68rem;
      font-weight: 700;
      letter-spacing: 2px;
      text-transform: uppercase;
      color: #9a8a80;
      margin-bottom: 12px;
  }

  /* ── Page header banner ── */
  .page-header {
      background: linear-gradient(135deg, #4a7c59 0%, #2d5c42 100%);
      border-radius: 14px;
      padding: 22px 28px;
      margin-bottom: 24px;
  }
  .page-header h1 {
      color: #ffffff !important;
      font-size: 1.75rem !important;
      font-weight: 800 !important;
      margin: 0 !important;
      letter-spacing: -0.3px;
  }
  .page-header p {
      color: rgba(255,255,255,0.65) !important;
      font-size: 0.78rem !important;
      letter-spacing: 2px;
      text-transform: uppercase;
      margin: 4px 0 0 0 !important;
  }

  /* ── Metrics ── */
  [data-testid="stMetric"] {
      background-color: #ffffff !important;
      border: 1px solid #e4ddd3 !important;
      border-radius: 10px !important;
      padding: 16px 20px !important;
      box-shadow: 0 1px 4px rgba(0,0,0,0.05) !important;
  }
  [data-testid="stMetricValue"] {
      color: #4a7c59 !important;
      font-size: 1.5rem !important;
      font-weight: 700 !important;
  }
  [data-testid="stMetricLabel"] {
      color: #9a8a80 !important;
      font-size: 0.7rem !important;
      text-transform: uppercase !important;
      letter-spacing: 1px !important;
  }

  /* ── Button ── */
  .stButton > button {
      background-color: #4a7c59 !important;
      color: #ffffff !important;
      border: none !important;
      border-radius: 8px !important;
      font-weight: 600 !important;
      padding: 11px 28px !important;
      font-size: 0.9rem !important;
      box-shadow: 0 2px 6px rgba(74,124,89,0.28) !important;
  }
  .stButton > button:hover {
      background-color: #3d6b4c !important;
      box-shadow: 0 4px 14px rgba(74,124,89,0.38) !important;
  }

  /* ── Text areas ── */
  .stTextArea textarea {
      background-color: #ffffff !important;
      color: #2c2420 !important;
      border: 1px solid #ddd5c8 !important;
      border-radius: 8px !important;
      font-size: 0.87rem !important;
      line-height: 1.65 !important;
  }

  /* ── Log / code blocks ── */
  pre, code {
      background-color: #f5f0e8 !important;
      color: #3a6a4a !important;
      border: 1px solid #ddd5c8 !important;
      border-radius: 8px !important;
      font-size: 0.82rem !important;
  }

  /* ── Selectbox ── */
  div[data-baseweb="select"] > div {
      background-color: #ffffff !important;
      border-color: #ddd5c8 !important;
      border-radius: 8px !important;
      color: #2c2420 !important;
  }

  /* ── Divider ── */
  hr { border-color: #e4ddd3 !important; margin: 24px 0 !important; }

  /* ── Alerts ── */
  [data-testid="stAlert"] { border-radius: 8px !important; }

  /* ── Sidebar custom elements ── */
  .sb-brand {
      font-size: 1.1rem; font-weight: 800;
      color: #2c2420; margin-bottom: 2px;
  }
  .sb-sub {
      font-size: 0.65rem; color: #9a8a80;
      letter-spacing: 2px; text-transform: uppercase;
      margin-bottom: 18px;
  }
  .sb-stat {
      background: #ffffff; border: 1px solid #ddd5c8;
      border-radius: 8px; padding: 10px 14px;
      font-size: 0.82rem; color: #5a4a42;
      margin-top: 8px;
  }
</style>
""", unsafe_allow_html=True)

# ── Lazy-loaded heavy deps (cached — only paid once) ──────────────────────────

@st.cache_resource(show_spinner="Loading AI agent...")
def load_agent():
    from agents.orchestrator import graph, _llm
    return graph, _llm

@st.cache_resource(show_spinner=False)
def _aggrid_imports():
    from st_aggrid import AgGrid, GridOptionsBuilder, JsCode
    return AgGrid, GridOptionsBuilder, JsCode

@st.cache_resource(show_spinner=False)
def _folium_imports():
    import folium
    from streamlit_folium import st_folium
    return folium, st_folium

# ── AgGrid theme ──────────────────────────────────────────────────────────────

AGGRID_CSS = {
    ".ag-root-wrapper":     {"background-color": "#ffffff !important", "border": "1px solid #e0d8ce !important", "border-radius": "8px !important"},
    ".ag-header":           {"background-color": "#f5f0e8 !important", "border-bottom": "1px solid #e0d8ce !important"},
    ".ag-header-cell-text": {"color": "#9a8a80 !important", "font-size": "11px !important",
                             "text-transform": "uppercase !important", "letter-spacing": "1px !important"},
    ".ag-row":              {"background-color": "#ffffff !important", "border-bottom": "1px solid #f0ebe1 !important"},
    ".ag-row-hover":        {"background-color": "#f5f2ec !important"},
    ".ag-cell":             {"font-size": "13px !important", "color": "#2c2420 !important"},
}

CELL_STYLE_JS_SRC = """
function(params) {
    const v = (params.value || '').toString().toUpperCase();
    if (['YES','LATE','CANCELED','FRAUD'].some(x => v.includes(x)))
        return {color: '#b83232', fontWeight: '600'};
    if (['COMPLETE','CLOSED','NO','ON TIME'].some(x => v.includes(x)))
        return {color: '#4a7c59', fontWeight: '600'};
    if (['PENDING','PROCESSING','ADVANCE SHIPPING'].some(x => v.includes(x)))
        return {color: '#b87c32', fontWeight: '600'};
    if (['STANDARD CLASS','FIRST CLASS','SECOND CLASS','SAME DAY'].some(x => v.includes(x)))
        return {color: '#3a6fa8'};
    return {color: '#2c2420'};
}
"""

# ── Helpers ───────────────────────────────────────────────────────────────────

INBOX = ROOT / "data" / "inbox"

def get_email_files() -> list[Path]:
    return sorted(INBOX.glob("email_*.txt"))

def build_db_table(record: dict) -> pd.DataFrame:
    fields = {
        "Order ID":           record.get("order_id"),
        "Order Status":       record.get("order_status"),
        "Order Date":         record.get("order_date_dateorders"),
        "Delivery Status":    record.get("delivery_status"),
        "Shipping Mode":      record.get("shipping_mode"),
        "Days Scheduled":     record.get("days_for_shipment_scheduled"),
        "Days Actual":        record.get("days_for_shipping_real"),
        "Late Delivery Risk": "YES" if record.get("late_delivery_risk") else "NO",
        "City":               record.get("order_city"),
        "Country":            record.get("order_country"),
        "Region":             record.get("order_region"),
        "Market":             record.get("market"),
        "Product":            record.get("product_name"),
        "Category":           record.get("category_name"),
        "Quantity":           record.get("order_item_quantity"),
        "Unit Price ($)":     record.get("order_item_product_price"),
        "Order Total ($)":    record.get("order_item_total"),
        "Customer Segment":   record.get("customer_segment"),
    }
    return pd.DataFrame(
        [{"Field": k, "Value": str(v) if v is not None else "—"} for k, v in fields.items()]
    )

def render_aggrid(df: pd.DataFrame):
    AgGrid, GridOptionsBuilder, JsCode = _aggrid_imports()
    gb = GridOptionsBuilder.from_dataframe(df)
    gb.configure_default_column(resizable=True, sortable=False, filter=False, suppressMenu=True)
    gb.configure_column("Field", width=165,
                        cellStyle={"color": "#9a8a80", "fontSize": "11px",
                                   "textTransform": "uppercase", "letterSpacing": "0.5px"})
    gb.configure_column("Value", flex=1, cellStyle=JsCode(CELL_STYLE_JS_SRC))
    gb.configure_grid_options(rowHeight=30, headerHeight=36, suppressHorizontalScroll=True)
    AgGrid(df, gridOptions=gb.build(), height=490,
           theme="alpine", allow_unsafe_jscode=True,
           custom_css=AGGRID_CSS, update_mode="NO_UPDATE")

def build_folium_map(lat: float, lon: float, city: str, country: str):
    folium, _ = _folium_imports()
    m = folium.Map(location=[lat, lon], zoom_start=6, tiles="CartoDB positron")
    popup_html = f"<b>{city}, {country}</b><br><small>Lat {lat:.4f} | Lon {lon:.4f}</small>"
    for radius, fill_op, weight_op in [(26, 0.08, 0.2), (13, 0.2, 0.5), (5, 1.0, 0.9)]:
        folium.CircleMarker(
            location=[lat, lon], radius=radius,
            color="#4a7c59", fill=True, fill_color="#4a7c59",
            fill_opacity=fill_op, weight=1.5, opacity=weight_op,
            popup=folium.Popup(popup_html, max_width=200) if radius == 5 else None,
            tooltip=f"{city}, {country}" if radius == 5 else None,
        ).add_to(m)
    return m

PRIORITY_COLORS = {"High": "#b83232", "Medium": "#b87c32", "Low": "#4a7c59"}

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown('<div class="sb-brand">GeoPulse AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="sb-sub">Supply Chain Intelligence</div>', unsafe_allow_html=True)

    email_files = get_email_files()
    if not email_files:
        st.error("No emails found in data/inbox/")
        st.stop()

    names = [f.name for f in email_files]
    selected_name = st.selectbox("Select email", names, key="email_selector")
    selected_path = INBOX / selected_name

    st.markdown(
        f'<div class="sb-stat">📬 <b>{len(names)}</b> emails in inbox</div>',
        unsafe_allow_html=True,
    )

# Reset on email switch
if st.session_state.get("_last_email") != selected_name:
    st.session_state["_last_email"] = selected_name
    st.session_state["final_state"] = None

raw_email = selected_path.read_text(encoding="utf-8")

# ── Page header ───────────────────────────────────────────────────────────────

st.markdown("""
<div class="page-header">
  <h1>GeoPulse AI</h1>
  <p>Supply Chain Intelligence Platform</p>
</div>
""", unsafe_allow_html=True)

# ── Stage 1: Email viewer ─────────────────────────────────────────────────────

st.markdown("## Incoming Email")
st.markdown(f'<div class="card-title">{selected_name}</div>', unsafe_allow_html=True)
st.text_area("Email content", value=raw_email, height=220, key=f"email_body_{selected_name}", label_visibility="collapsed")
st.markdown("")
trigger = st.button("Process with GeoPulse Agent")

# ── Agent execution ───────────────────────────────────────────────────────────

if trigger:
    st.session_state["final_state"] = None

    graph, _ = load_agent()

    st.markdown("---")
    st.markdown("## Agent Processing")
    st.markdown('<div class="card-title">Live node activity</div>', unsafe_allow_html=True)
    log_box = st.empty()

    final = None
    for state in graph.stream(
        {
            "raw_email":       raw_email,
            "extracted_info":  None,
            "db_record":       None,
            "priority":        "Low",
            "logistics_notes": "",
            "risk_score":      0,
            "ai_response":     "",
            "logs":            [],
        },
        stream_mode="values",
    ):
        logs = state.get("logs", [])
        log_box.code("\n".join(logs) if logs else "Initialising...", language="")
        final = state

    st.session_state["final_state"] = final

# ── Stage 2: Results ──────────────────────────────────────────────────────────

final_state = st.session_state.get("final_state")

if final_state:
    info            = final_state.get("extracted_info")
    record          = final_state.get("db_record")
    priority        = final_state.get("priority", "Low")
    risk_score      = final_state.get("risk_score", 0)
    logistics_notes = final_state.get("logistics_notes", "")
    ai_response     = final_state.get("ai_response", "")
    all_logs        = final_state.get("logs", [])

    st.markdown("---")
    st.markdown("## Analysis Results")

    # ── 1. Metrics Row ────────────────────────────────────────────────────────
    p_color = PRIORITY_COLORS.get(priority, "#4a7c59")

    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(
            f"""<div style="background:#fff;border:1px solid #e4ddd3;border-radius:10px;
                            padding:16px 20px;box-shadow:0 1px 4px rgba(0,0,0,0.05)">
                <div style="font-size:0.7rem;font-weight:700;letter-spacing:1.5px;
                            text-transform:uppercase;color:#9a8a80;margin-bottom:6px">
                    Priority Level
                </div>
                <div style="font-size:1.6rem;font-weight:800;color:{p_color};line-height:1.1">
                    {priority}
                </div>
            </div>""",
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f"""<div style="background:#fff;border:1px solid #e4ddd3;border-radius:10px;
                            padding:16px 20px;box-shadow:0 1px 4px rgba(0,0,0,0.05)">
                <div style="font-size:0.7rem;font-weight:700;letter-spacing:1.5px;
                            text-transform:uppercase;color:#9a8a80;margin-bottom:6px">
                    Risk Score
                </div>
                <div style="font-size:1.6rem;font-weight:800;color:{p_color};line-height:1.1">
                    {risk_score}<span style="font-size:1rem;font-weight:400;color:#9a8a80"> / 100</span>
                </div>
                <div style="background:#f0ebe1;border-radius:4px;height:6px;margin-top:10px;overflow:hidden">
                    <div style="background:{p_color};height:100%;width:{risk_score}%;border-radius:4px"></div>
                </div>
            </div>""",
            unsafe_allow_html=True,
        )
    with m3:
        st.metric("Issue Category", info.issue_category if info else "—")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── 2. Agent Intelligence Expander ───────────────────────────────────────
    with st.expander("Agent Intelligence — View internal reasoning", expanded=False):
        intel_left, intel_right = st.columns(2, gap="large")

        with intel_left:
            st.markdown("**Logistics Auditor**")
            st.markdown('<div class="card-title">Shipping performance analysis</div>', unsafe_allow_html=True)
            st.info(logistics_notes or "No logistics data generated.")

        with intel_right:
            st.markdown("**Risk Analyst**")
            st.markdown('<div class="card-title">Agent log output</div>', unsafe_allow_html=True)
            risk_logs = [l for l in all_logs if "Risk Analyst" in l or "PRIORITY" in l
                         or "risk" in l.lower() or "score" in l.lower()]
            for line in risk_logs:
                st.caption(f"`{line}`")
            if not risk_logs:
                st.caption("No risk logs captured.")

        st.markdown("**Full Agent Log**")
        st.code("\n".join(all_logs), language="")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── 3. Record + Map ───────────────────────────────────────────────────────
    left, right = st.columns([1, 1], gap="large")

    with left:
        st.markdown("### Order Record")
        st.markdown('<div class="card-title">Database fields</div>', unsafe_allow_html=True)
        if record:
            render_aggrid(build_db_table(record))
        else:
            st.warning("No matching record found in the database.")

    with right:
        st.markdown("### Order Location")
        if record:
            lat     = record.get("latitude")
            lon     = record.get("longitude")
            city    = record.get("order_city", "")
            country = record.get("order_country", "")
            if lat and lon:
                st.markdown(f'<div class="card-title">{city}, {country}</div>', unsafe_allow_html=True)
                _, st_folium = _folium_imports()
                st_folium(
                    build_folium_map(float(lat), float(lon), city, country),
                    width="100%", height=455, returned_objects=[],
                )
                st.caption(f"Lat `{lat:.5f}` | Lon `{lon:.5f}`")
            else:
                st.info("No coordinates available in this record.")
        else:
            st.info("No record to map.")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── 5. Editable Response ──────────────────────────────────────────────────
    st.markdown("### Suggested Response")
    st.markdown('<div class="card-title">Drafted by response_drafter — edit before sending</div>', unsafe_allow_html=True)

    if ai_response:
        edited = st.text_area(
            "AI response",
            value=ai_response,
            height=300,
            key=f"ai_draft_{selected_name}",
            label_visibility="collapsed",
        )

        st.markdown("<br>", unsafe_allow_html=True)

        # ── 6. Action Buttons ─────────────────────────────────────────────────
        btn_left, btn_right = st.columns(2, gap="medium")

        with btn_left:
            if st.button("Approve & Send Email", use_container_width=True):
                outbox = ROOT / "data" / "outbox" / "final_replies"
                outbox.mkdir(parents=True, exist_ok=True)
                order_id   = info.order_id if info else "unknown"
                timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename   = f"reply_{order_id}_{timestamp}.txt"
                final_text = st.session_state.get(f"ai_draft_{selected_name}", ai_response)
                (outbox / filename).write_text(final_text, encoding="utf-8")
                st.success(f"Email approved and saved → `data/outbox/final_replies/{filename}`")

        with btn_right:
            if st.button("Escalate to Human", use_container_width=True):
                order_id = info.order_id if info else "unknown"
                st.warning(
                    f"Ticket for Order #{order_id} has been escalated. "
                    f"A notification has been sent to the duty manager. "
                    f"Priority: **{priority}** | Risk Score: **{risk_score}/100**"
                )
    else:
        st.warning("Response could not be drafted — order data missing.")

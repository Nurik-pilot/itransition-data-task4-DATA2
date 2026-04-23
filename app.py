"""
BookStore Analytics Dashboard  –  Streamlit app
================================================
Data folder: DATA2/
  books.yaml | orders.parquet | users.csv

Run locally:
    pip install streamlit pandas pyarrow pyyaml python-dateutil plotly
    streamlit run app.py

Deploy to Streamlit Cloud:
    1. Push this file + DATA2/ folder to a GitHub repo
    2. go.streamlit.io → New app → choose repo → app.py
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml
from dateutil import parser as dateutil_parser

# ── path resolution ─────────────────────────────────────────────────────────
# app.py lives in the same folder as DATA2/
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "DATA2"

# ── page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BookStore Analytics",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── global CSS ───────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Mono:wght@300;400;500&family=Syne:wght@400;600;700;800&display=swap');

/* ── root ── */
html, body, [class*="css"] { font-family: 'Syne', sans-serif; }
.stApp { background: #f5f0e8; }

/* ── hide default streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }

/* ── custom header ── */
.db-header {
    background: #0d0d0d;
    border-radius: 8px;
    padding: 28px 36px;
    margin-bottom: 8px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
.db-header h1 {
    font-family: 'DM Serif Display', serif;
    font-size: 36px;
    color: #f5f0e8;
    margin: 0;
}
.db-header h1 span { color: #c8973a; font-style: italic; }
.db-eyebrow {
    font-family: 'DM Mono', monospace;
    font-size: 11px;
    letter-spacing: 0.25em;
    text-transform: uppercase;
    color: #6b6558;
    margin-bottom: 6px;
}
.db-meta {
    font-family: 'DM Mono', monospace;
    font-size: 11px;
    color: #6b6558;
    text-align: right;
    line-height: 1.8;
}

/* ── KPI card ── */
.kpi-card {
    border: 2px solid #0d0d0d;
    border-radius: 6px;
    padding: 24px 22px;
    background: #f5f0e8;
    position: relative;
    overflow: hidden;
}
.kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 4px; height: 100%;
}
.kpi-gold::before  { background: #c8973a; }
.kpi-teal::before  { background: #1a6b6e; }
.kpi-rust::before  { background: #b84c2a; }
.kpi-ink::before   { background: #0d0d0d; }

.kpi-label {
    font-family: 'DM Mono', monospace;
    font-size: 10px;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: #6b6558;
    margin-bottom: 10px;
}
.kpi-value {
    font-family: 'DM Serif Display', serif;
    font-size: 40px;
    color: #0d0d0d;
    line-height: 1;
}
.kpi-sub {
    font-family: 'DM Mono', monospace;
    font-size: 10px;
    color: #6b6558;
    margin-top: 8px;
}

/* ── info card ── */
.info-card {
    border: 2px solid #0d0d0d;
    border-radius: 6px;
    padding: 28px 26px;
    background: #f5f0e8;
    height: 100%;
}
.info-label {
    font-family: 'DM Mono', monospace;
    font-size: 10px;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: #6b6558;
    margin-bottom: 10px;
}
.info-value {
    font-family: 'DM Serif Display', serif;
    font-size: 26px;
    color: #0d0d0d;
    line-height: 1.2;
    word-break: break-word;
}
.info-icon { font-size: 26px; margin-bottom: 12px; }

/* ── id pills ── */
.ids-wrap { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.id-pill {
    font-family: 'DM Mono', monospace;
    font-size: 12px;
    padding: 4px 12px;
    border: 1.5px solid #1a6b6e;
    border-radius: 20px;
    color: #1a6b6e;
    background: rgba(26,107,110,0.07);
    display: inline-block;
}

/* ── section label ── */
.sec-label {
    font-family: 'DM Mono', monospace;
    font-size: 10px;
    letter-spacing: 0.3em;
    text-transform: uppercase;
    color: #6b6558;
    margin-bottom: 4px;
}
.sec-title {
    font-family: 'DM Serif Display', serif;
    font-size: 28px;
    color: #0d0d0d;
    margin-bottom: 24px;
}

/* ── tab styling ── */
.stTabs [data-baseweb="tab-list"] {
    gap: 0;
    border-bottom: 2px solid #0d0d0d;
    background: #ede7d5;
    border-radius: 0;
    padding: 0 4px;
}
.stTabs [data-baseweb="tab"] {
    font-family: 'Syne', sans-serif !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    letter-spacing: 0.12em !important;
    text-transform: uppercase !important;
    padding: 14px 24px !important;
    background: transparent !important;
    border: none !important;
    color: #6b6558 !important;
}
.stTabs [aria-selected="true"] {
    color: #0d0d0d !important;
    border-bottom: 3px solid #c8973a !important;
    border-radius: 0 !important;
}
.stTabs [data-baseweb="tab-panel"] {
    padding-top: 32px;
}

/* ── dataframe tweaks ── */
.stDataFrame { border: 2px solid #0d0d0d; border-radius: 4px; overflow: hidden; }

/* ── divider ── */
.db-divider { border-top: 1px solid rgba(13,13,13,0.15); margin: 28px 0; }
</style>
""",
    unsafe_allow_html=True,
)


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  DATA LOADING & CLEANING                                                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

@st.cache_data(show_spinner="Loading & cleaning data…")
def load_data():
    # ── books ─────────────────────────────────────────────────────────────
    with open(DATA_DIR / "books.yaml", encoding="utf-8") as f:
        books_raw = yaml.safe_load(f)

    books = pd.DataFrame(books_raw)
    books.columns = [c.lstrip(":") for c in books.columns]

    books["year"] = pd.to_numeric(
        books["year"].replace(" ", None), errors="coerce"
    )

    # unique author-sets
    books["author_set"] = books["author"].apply(
        lambda x: frozenset(str(x).split(", ")) if pd.notna(x) else frozenset()
    )
    unique_sets_map = {s: i for i, s in enumerate(books["author_set"].unique())}
    books["set_id"] = books["author_set"].map(unique_sets_map)
    books.drop(columns=["author_set"], inplace=True)

    # ── orders ────────────────────────────────────────────────────────────
    orders = pd.read_parquet(DATA_DIR / "orders.parquet")

    def parse_ts(ts):
        if pd.isna(ts):
            return None
        s = str(ts).strip()
        s = re.sub(r"A\.M\.", "AM", s, flags=re.IGNORECASE)
        s = re.sub(r"P\.M\.", "PM", s, flags=re.IGNORECASE)
        s = re.sub(r"[;,]", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        s = re.sub(r"(\d{2}:\d{2}:\d{2})\.\d+", r"\1", s)
        try:
            return dateutil_parser.parse(s, dayfirst=False)
        except Exception:
            return None

    orders["timestamp_parsed"] = orders["timestamp"].apply(parse_ts)
    orders["date"]  = pd.to_datetime(orders["timestamp_parsed"]).dt.date
    orders["year"]  = pd.to_datetime(orders["timestamp_parsed"]).dt.year
    orders["month"] = pd.to_datetime(orders["timestamp_parsed"]).dt.month
    orders["day"]   = pd.to_datetime(orders["timestamp_parsed"]).dt.day

    # unit_price → price + currency
    def parse_price(val):
        s = str(val).strip()
        currency = "EUR" if re.search(r"€|EUR", s, re.IGNORECASE) else "USD"
        s = re.sub(r"¢", ".", s)
        s = re.sub(r"(?<=\d)[€$](?=\d)", ".", s)
        num = re.sub(r"[^\d.]", "", s)
        parts = num.split(".")
        if len(parts) > 2:
            num = parts[0] + "." + "".join(parts[1:])
        num = num.rstrip(".")
        price = float(num) if num else None
        return price, currency

    orders[["price", "currency"]] = orders["unit_price"].apply(
        lambda x: pd.Series(parse_price(x))
    )

    orders["paid_price"] = orders.apply(
        lambda r: round(r["quantity"] * r["price"] * 1.2, 2)
        if r["currency"] == "EUR"
        else round(r["quantity"] * r["price"], 2),
        axis=1,
    )

    # ── users ─────────────────────────────────────────────────────────────
    users = pd.read_csv(DATA_DIR / "users.csv", encoding="utf-8")

    # Union-Find deduplication
    parent = list(range(len(users)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[b] = a

    idx_name  = defaultdict(list)
    idx_phone = defaultdict(list)
    idx_email = defaultdict(list)
    idx_addr  = defaultdict(list)

    for pos, (_, row) in enumerate(users.iterrows()):
        for bucket, col in [
            (idx_name,  "name"),
            (idx_phone, "phone"),
            (idx_email, "email"),
            (idx_addr,  "address"),
        ]:
            v = str(row[col]).strip().lower() if pd.notna(row.get(col)) else ""
            if v:
                bucket[v].append(pos)

    for bucket in [idx_name, idx_phone, idx_email, idx_addr]:
        for positions in bucket.values():
            for j in range(1, len(positions)):
                union(positions[0], positions[j])

    root_to_uid: dict[int, int] = {}
    uid_counter = [1]

    def get_uid(pos):
        root = find(pos)
        if root not in root_to_uid:
            root_to_uid[root] = uid_counter[0]
            uid_counter[0] += 1
        return root_to_uid[root]

    users["customer_id"] = [get_uid(i) for i in range(len(users))]

    # ── merge ─────────────────────────────────────────────────────────────
    orders = orders.merge(
        books[["id", "set_id"]],
        left_on="book_id", right_on="id", how="left",
    ).drop(columns="id_y").rename(columns={"id_x": "id"})

    orders = orders.merge(
        users[["id", "customer_id"]],
        left_on="user_id", right_on="id", how="left",
        suffixes=("", "_u"),
    )
    if "id_u" in orders.columns:
        orders.drop(columns=["id_u"], inplace=True)

    return books, orders, users


books, orders, users = load_data()


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  ANALYTICS                                                              ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# daily revenue
daily_rev = (
    orders.groupby("date")["paid_price"]
    .sum()
    .reset_index()
    .sort_values("date")
)
daily_rev.columns = ["date", "revenue"]

top5 = daily_rev.nlargest(5, "revenue").copy()
top5["date_str"] = pd.to_datetime(top5["date"]).dt.strftime("%Y-%m-%d")

# unique users
unique_users_count = users["customer_id"].nunique()

# unique author sets
unique_set_count = books["set_id"].nunique()

# most popular author set
set_sales = orders.groupby("set_id")["quantity"].sum().reset_index()
top_set_id  = set_sales.loc[set_sales["quantity"].idxmax(), "set_id"]
top_set_qty = set_sales["quantity"].max()
top_set_author = books.loc[books["set_id"] == top_set_id, "author"].values[0]

# best buyer by spending
customer_spend = orders.groupby("customer_id")["paid_price"].sum().reset_index()
top_cust_id  = customer_spend.loc[customer_spend["paid_price"].idxmax(), "customer_id"]
top_cust_spend = customer_spend["paid_price"].max()

top_cust_rows  = users[users["customer_id"] == top_cust_id]
top_cust_name  = top_cust_rows["name"].values[0]
top_cust_all_ids = sorted(top_cust_rows["id"].tolist())


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  UI                                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# ── Header ──────────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="db-header">
        <div>
            <div class="db-eyebrow">Analytics Report · DATA2</div>
            <h1>Book<span>Store</span> BI</h1>
        </div>
        <div class="db-meta">
            Orders · Users · Books<br>
            Streamlit Dashboard
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Tabs ─────────────────────────────────────────────────────────────────────
tab_overview, tab_users, tab_chart = st.tabs(
    ["📊  Overview", "👥  Users & Authors", "📈  Revenue Chart"]
)


# ═══════════════════════════════════════════════════════════════════════════
# TAB 1 · OVERVIEW
# ═══════════════════════════════════════════════════════════════════════════
with tab_overview:

    st.markdown('<div class="sec-label">Summary</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Key Metrics at a Glance</div>', unsafe_allow_html=True)

    # ── KPI row ──
    k1, k2, k3, k4 = st.columns(4)

    with k1:
        st.markdown(
            f"""<div class="kpi-card kpi-gold">
                <div class="kpi-label">Unique Real Users</div>
                <div class="kpi-value">{unique_users_count:,}</div>
                <div class="kpi-sub">after deduplication</div>
            </div>""",
            unsafe_allow_html=True,
        )

    with k2:
        st.markdown(
            f"""<div class="kpi-card kpi-teal">
                <div class="kpi-label">Author Sets</div>
                <div class="kpi-value">{unique_set_count:,}</div>
                <div class="kpi-sub">unique collaborations</div>
            </div>""",
            unsafe_allow_html=True,
        )

    with k3:
        top_day_row = top5.iloc[0]
        st.markdown(
            f"""<div class="kpi-card kpi-rust">
                <div class="kpi-label">Top Day Revenue</div>
                <div class="kpi-value">${top_day_row['revenue']:,.0f}</div>
                <div class="kpi-sub">{top_day_row['date_str']}</div>
            </div>""",
            unsafe_allow_html=True,
        )

    with k4:
        st.markdown(
            f"""<div class="kpi-card kpi-ink">
                <div class="kpi-label">Most Popular Authors</div>
                <div class="kpi-value" style="font-size:18px;padding-top:6px;">{top_set_author}</div>
                <div class="kpi-sub">by units sold</div>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown('<div class="db-divider"></div>', unsafe_allow_html=True)

    # ── Top-5 table ──
    st.markdown('<div class="sec-label">Revenue</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Top 5 Days by Revenue</div>', unsafe_allow_html=True)

    max_rev = top5["revenue"].max()

    ranks      = [f"  {i+1}" for i in range(len(top5))]
    dates      = top5["date_str"].tolist()
    revenues   = [f"${r:,.2f}" for r in top5["revenue"]]
    pcts       = [f"{r / max_rev * 100:.0f}%" for r in top5["revenue"]]

    row_colors = []
    for i in range(len(top5)):
        row_colors.append("#fff7e6" if i == 0 else ("#f5f0e8" if i % 2 == 0 else "#ede7d5"))

    fig_table = go.Figure(
        data=[
            go.Table(
                columnwidth=[40, 160, 160, 120],
                header=dict(
                    values=["<b>#</b>", "<b>DATE (YYYY-MM-DD)</b>", "<b>REVENUE (USD)</b>", "<b>SHARE</b>"],
                    fill_color="#0d0d0d",
                    font=dict(color="#f5f0e8", family="DM Mono, monospace", size=11),
                    align=["center", "left", "right", "center"],
                    height=40,
                    line_color="#0d0d0d",
                ),
                cells=dict(
                    values=[ranks, dates, revenues, pcts],
                    fill_color=[row_colors],
                    font=dict(color="#0d0d0d", family="DM Mono, monospace", size=13),
                    align=["center", "left", "right", "center"],
                    height=46,
                    line_color="rgba(13,13,13,0.12)",
                ),
            )
        ]
    )
    fig_table.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        height=280,
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_table, width='stretch')


# ═══════════════════════════════════════════════════════════════════════════
# TAB 2 · USERS & AUTHORS
# ═══════════════════════════════════════════════════════════════════════════
with tab_users:

    st.markdown('<div class="sec-label">People</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Users, Authors & Buyers</div>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)

    with c1:
        st.markdown(
            f"""<div class="info-card">
                <div class="info-icon">👤</div>
                <div class="info-label">Real Unique Users</div>
                <div class="info-value">{unique_users_count:,}</div>
                <div class="kpi-sub" style="margin-top:10px;">
                    Reconciled by name / phone / email / address
                </div>
            </div>""",
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            f"""<div class="info-card">
                <div class="info-icon">✍️</div>
                <div class="info-label">Unique Author Sets</div>
                <div class="info-value">{unique_set_count:,}</div>
                <div class="kpi-sub" style="margin-top:10px;">
                    Distinct co-authorship combinations
                </div>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    c3, c4 = st.columns(2)

    with c3:
        st.markdown(
            f"""<div class="info-card" style="border-color:#c8973a;">
                <div class="info-icon">🏆</div>
                <div class="info-label">Most Popular Author(s)</div>
                <div class="info-value">{top_set_author}</div>
                <div class="kpi-sub" style="margin-top:10px;">
                    {top_set_qty:,} units sold
                </div>
            </div>""",
            unsafe_allow_html=True,
        )

    with c4:
        ids_html = "".join(f'<span class="id-pill">#{i}</span>' for i in top_cust_all_ids)
        st.markdown(
            f"""<div class="info-card" style="border-color:#1a6b6e;">
                <div class="info-icon">💳</div>
                <div class="info-label">Top Customer (Best Buyer)</div>
                <div class="info-value">{top_cust_name}</div>
                <div class="kpi-sub" style="margin-top:8px;margin-bottom:10px;">
                    Total spent: ${top_cust_spend:,.2f} · All user IDs:
                </div>
                <div class="ids-wrap">{ids_html}</div>
            </div>""",
            unsafe_allow_html=True,
        )


# ═══════════════════════════════════════════════════════════════════════════
# TAB 3 · REVENUE CHART
# ═══════════════════════════════════════════════════════════════════════════
with tab_chart:

    st.markdown('<div class="sec-label">Trend</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Daily Revenue Over Time</div>', unsafe_allow_html=True)

    total_revenue = daily_rev["revenue"].sum()

    col_title, col_total = st.columns([3, 1])
    with col_title:
        st.markdown(
            "<p style='font-family:DM Mono,monospace;font-size:12px;color:#6b6558;"
            "letter-spacing:0.1em;text-transform:uppercase;'>Sum of paid_price per calendar day</p>",
            unsafe_allow_html=True,
        )
    with col_total:
        st.markdown(
            f"<p style='font-family:DM Serif Display,serif;font-size:28px;color:#c8973a;"
            f"text-align:right;margin:0;'>${total_revenue:,.2f}</p>"
            f"<p style='font-family:DM Mono,monospace;font-size:10px;color:#6b6558;"
            f"text-align:right;letter-spacing:0.15em;text-transform:uppercase;'>Total Revenue</p>",
            unsafe_allow_html=True,
        )

    fig = go.Figure()

    # area fill
    fig.add_trace(
        go.Scatter(
            x=daily_rev["date"],
            y=daily_rev["revenue"],
            fill="tozeroy",
            fillcolor="rgba(200,151,58,0.12)",
            line=dict(color="#c8973a", width=2.5),
            mode="lines",
            hovertemplate="<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>",
            name="Daily Revenue",
        )
    )

    # top-5 markers
    fig.add_trace(
        go.Scatter(
            x=top5["date"],
            y=top5["revenue"],
            mode="markers",
            marker=dict(color="#b84c2a", size=10, symbol="circle",
                        line=dict(color="#f5f0e8", width=2)),
            hovertemplate="<b>TOP DAY</b><br>%{x}<br>$%{y:,.2f}<extra></extra>",
            name="Top 5 Days",
        )
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=10, b=0),
        height=420,
        font=dict(family="DM Mono, monospace", size=11, color="#6b6558"),
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(13,13,13,0.08)",
            showline=True,
            linecolor="rgba(13,13,13,0.2)",
            tickfont=dict(size=10),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(13,13,13,0.08)",
            gridwidth=1,
            showline=False,
            tickprefix="$",
            tickfont=dict(size=10),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="right",  x=1,
            font=dict(size=11),
        ),
        hovermode="x unified",
    )

    st.plotly_chart(fig, width='stretch')

    st.markdown('<div class="db-divider"></div>', unsafe_allow_html=True)

    # mini table below chart
    st.markdown(
        "<p style='font-family:DM Mono,monospace;font-size:10px;letter-spacing:0.2em;"
        "text-transform:uppercase;color:#6b6558;'>Top 5 days highlighted on chart</p>",
        unsafe_allow_html=True,
    )
    top5_display = top5[["date_str", "revenue"]].copy()
    top5_display.columns = ["Date", "Revenue (USD)"]
    top5_display["Revenue (USD)"] = top5_display["Revenue (USD)"].map("${:,.2f}".format)
    top5_display.index = range(1, 6)
    st.dataframe(top5_display, width='stretch')

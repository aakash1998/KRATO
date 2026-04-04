"""
KRATO — AI Trading Agent Dashboard
Clean white trading terminal — redesigned
"""

import streamlit as st
import json
import sys
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
from pathlib import Path
import time

# ── Path setup ───────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

st.set_page_config(
    page_title="KRATO — AI Trading Terminal",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from storage.database import get_recent_decisions, verify_user, create_user, get_user

try:
    from data.fetcher import get_market_data
    from signals.indicators import calculate_rsi
    DATA_LIVE = True
except ImportError:
    DATA_LIVE = False

# ── Constants ────────────────────────────────────────────────────────────────
PAIRS        = ["BTC/USD", "ETH/USD", "SOL/USD"]  # overridden after login
TICKER_LABEL = {"BTC/USD": "BTC", "ETH/USD": "ETH", "SOL/USD": "SOL"}
COIN_COLOR   = {"BTC/USD": "#F59E0B", "ETH/USD": "#3B82F6", "SOL/USD": "#8B5CF6"}
COIN_FILL    = {"BTC/USD": "rgba(245,158,11,0.07)", "ETH/USD": "rgba(59,130,246,0.07)", "SOL/USD": "rgba(139,92,246,0.07)"}
LOG_PATH     = ROOT / "logs" / "decisions.log"
REFRESH_SEC  = 60

# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    background-color: #F8FAFC !important;
    color: #0F172A !important;
    font-family: 'DM Sans', sans-serif !important;
}
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 2.5rem 3rem 2.5rem !important; max-width: 1440px; }

/* Header */
.header-wrap {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 1.75rem;
    padding-bottom: 1.25rem;
    border-bottom: 1.5px solid #E2E8F0;
}
.logo {
    font-family: 'DM Sans', sans-serif;
    font-size: 1.75rem;
    font-weight: 700;
    color: #0F172A;
    letter-spacing: -0.5px;
}
.logo-sub {
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    color: #94A3B8;
    letter-spacing: 2.5px;
    margin-left: 10px;
    vertical-align: middle;
}
.live-badge {
    display: flex;
    align-items: center;
    gap: 7px;
    background: #F1F5F9;
    border: 1px solid #E2E8F0;
    border-radius: 20px;
    padding: 5px 14px;
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    color: #64748B;
    letter-spacing: 1px;
}
.live-dot {
    width: 7px; height: 7px;
    background: #22C55E;
    border-radius: 50%;
    animation: blink 1.8s infinite;
}
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0.3} }

/* Chips */
.chips-row { display:flex; gap:8px; margin-bottom:1.75rem; flex-wrap:wrap; }
.chip {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:8px;
    padding:6px 14px; font-family:'DM Mono',monospace; font-size:0.67rem; color:#64748B;
}
.chip b   { color:#0F172A; font-weight:500; margin-left:5px; }
.chip b.g { color:#16A34A; }
.chip b.r { color:#DC2626; }

/* Section title */
.section-title {
    font-size:0.68rem; font-weight:600; letter-spacing:2.5px;
    text-transform:uppercase; color:#94A3B8; margin-bottom:0.9rem;
}

/* Price cards */
.price-card {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:14px;
    padding:1.4rem 1.5rem 1.2rem; border-left:4px solid transparent;
    box-shadow:0 1px 4px rgba(0,0,0,0.05);
}
.coin-label {
    font-family:'DM Mono',monospace; font-size:0.67rem;
    color:#94A3B8; letter-spacing:2px; margin-bottom:0.4rem;
}
.coin-price {
    font-family:'DM Sans',sans-serif; font-size:2rem; font-weight:700;
    color:#0F172A; letter-spacing:-1px; line-height:1; margin-bottom:0.3rem;
}
.coin-change { font-family:'DM Mono',monospace; font-size:0.72rem; margin-bottom:0.85rem; }
.coin-change.up   { color:#16A34A; }
.coin-change.down { color:#DC2626; }

.badge {
    display:inline-block; padding:4px 12px; border-radius:6px;
    font-family:'DM Mono',monospace; font-size:0.65rem; font-weight:500; letter-spacing:1.5px;
}
.badge.buy  { background:#16A34A; color:#FFFFFF; }
.badge.sell { background:#DC2626; color:#FFFFFF; }
.badge.hold { background:#1E293B; color:#FFFFFF; }

.rsi-row { margin-top:1rem; }
.rsi-meta {
    display:flex; justify-content:space-between;
    font-family:'DM Mono',monospace; font-size:0.6rem; color:#CBD5E1; margin-bottom:4px;
}
.rsi-track { background:#F1F5F9; border-radius:99px; height:4px; width:100%; }
.rsi-fill  { height:4px; border-radius:99px; }
.rsi-zone-labels {
    display:flex; justify-content:space-between;
    font-family:'DM Mono',monospace; font-size:0.52rem; color:#CBD5E1; margin-top:3px;
}

/* Feed */
.feed-wrap {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:14px;
    overflow:hidden; box-shadow:0 1px 4px rgba(0,0,0,0.05);
}
.feed-head {
    display:grid; grid-template-columns:110px 55px 50px 50px 1fr;
    padding:10px 16px; background:#F8FAFC; border-bottom:1px solid #E2E8F0;
    font-family:'DM Mono',monospace; font-size:0.57rem; color:#94A3B8;
    letter-spacing:1.5px; text-transform:uppercase;
}
.feed-body { max-height:388px; overflow-y:auto; }
.feed-body::-webkit-scrollbar { width:3px; }
.feed-body::-webkit-scrollbar-thumb { background:#E2E8F0; border-radius:3px; }
.feed-row {
    display:grid; grid-template-columns:110px 55px 50px 50px 1fr;
    padding:9px 16px; border-bottom:1px solid #F8FAFC; align-items:center;
}
.feed-row:hover { background:#F8FAFC; }
.feed-row:last-child { border-bottom:none; }
.feed-time   { font-family:'DM Mono',monospace; font-size:0.61rem; color:#94A3B8; }
.feed-pair   { font-family:'DM Mono',monospace; font-size:0.7rem; font-weight:500; color:#0F172A; }
.feed-rsi    { font-family:'DM Mono',monospace; font-size:0.67rem; color:#475569; }
.feed-badge  {
    display:inline-block; padding:2px 7px; border-radius:4px;
    font-family:'DM Mono',monospace; font-size:0.58rem; font-weight:500; letter-spacing:1px;
}
.feed-badge.buy  { background:#DCFCE7; color:#15803D; }
.feed-badge.sell { background:#FEE2E2; color:#B91C1C; }
.feed-badge.hold { background:#F1F5F9; color:#475569; }
.feed-reason {
    font-size:0.67rem; color:#94A3B8; padding-left:8px;
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
}

/* Chart */
.chart-wrap {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:14px;
    padding:0.5rem 0.25rem 0; box-shadow:0 1px 4px rgba(0,0,0,0.05);
}

/* Gauge */
.gauge-card {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:14px;
    box-shadow:0 1px 4px rgba(0,0,0,0.05); overflow:hidden;
}

/* Footer */
.footer {
    font-family:'DM Mono',monospace; font-size:0.6rem;
    color:#CBD5E1; text-align:right; margin-top:1rem;
}
</style>
""", unsafe_allow_html=True)

# ── Auth session state ────────────────────────────────────────────────────────
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""

# ── Login gate ────────────────────────────────────────────────────────────────
if not st.session_state.logged_in:
    st.markdown("""
<div style="display:flex;justify-content:center;padding:4rem 0 0.5rem;">
  <div style="width:380px;">
    <div style="text-align:center;padding-bottom:1.75rem;">
      <span style="font-family:'DM Sans',sans-serif;font-size:2.5rem;font-weight:700;
                   color:#0F172A;letter-spacing:-1px;">KRATO</span><br>
      <span style="font-family:'DM Mono',monospace;font-size:0.62rem;color:#94A3B8;
                   letter-spacing:3px;">AI TRADING TERMINAL</span>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1, 1])
    with center:
        username_input = st.text_input("Username", key="login_username")
        password_input = st.text_input("Password", type="password", key="login_password")
        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if st.button("Login", use_container_width=True):
                if verify_user(username_input, password_input):
                    st.session_state.logged_in = True
                    st.session_state.username = username_input
                    st.rerun()
                else:
                    st.error("Invalid username or password")
        with btn_col2:
            if st.button("Sign Up", use_container_width=True):
                if create_user(username_input, password_input):
                    st.success("Account created! Please login.")
                else:
                    st.error("Username already exists")
    st.stop()

# ── Load user settings ────────────────────────────────────────────────────────
_user_settings = get_user(st.session_state.username)
PAIRS = _user_settings.get("selected_pairs", PAIRS)

# ── Session state ─────────────────────────────────────────────────────────────
if "tick" not in st.session_state:
    st.session_state.tick = 0

# ── Data helpers ──────────────────────────────────────────────────────────────
def mock_df(pair: str) -> pd.DataFrame:
    import numpy as np
    np.random.seed(hash(pair) % 999 + st.session_state.tick)
    base   = {"BTC/USD": 66900, "ETH/USD": 2050, "SOL/USD": 80}[pair]
    n      = 144
    prices = base + np.cumsum(np.random.randn(n) * base * 0.003)
    prices = np.clip(prices, base * 0.85, base * 1.15)
    times  = [datetime.now() - timedelta(minutes=10*(n-i)) for i in range(n)]
    return pd.DataFrame({"timestamp": times, "close": prices})

def get_df(pair: str) -> pd.DataFrame:
    if DATA_LIVE:
        try:
            df = get_market_data(pair)
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            return df[df["timestamp"] >= datetime.now() - timedelta(hours=24)].copy()
        except Exception:
            pass
    return mock_df(pair)

def get_rsi(df: pd.DataFrame) -> float:
    if DATA_LIVE:
        try:
            return float(calculate_rsi(df.copy())["rsi"].dropna().iloc[-1])
        except Exception:
            pass
    close = df["close"]
    delta = close.diff()
    gain  = delta.clip(lower=0).rolling(14).mean()
    loss  = (-delta.clip(upper=0)).rolling(14).mean()
    rs    = gain / loss.replace(0, 1e-9)
    rsi   = 100 - 100 / (1 + rs)
    v     = rsi.dropna()
    return float(v.iloc[-1]) if not v.empty else 50.0

def load_log(n: int = 20) -> list:
    try:
        rows = get_recent_decisions(n)
        out = []
        for row in rows:
            out.append({
                "timestamp": row[0],
                "pair": row[1],
                "rsi": row[2],
                "decision": row[3],
                "reason": row[4]
            })
        return out
    except Exception:
        return []

def dc(decision: str) -> str:
    d = decision.upper()
    return "buy" if d == "BUY" else "sell" if d == "SELL" else "hold"

def rsi_color(rsi: float) -> str:
    return "#DC2626" if rsi < 30 else "#16A34A" if rsi > 70 else "#94A3B8"

# ── Load all data ─────────────────────────────────────────────────────────────
all_data = {}
for pair in PAIRS:
    df    = get_df(pair)
    rsi   = get_rsi(df)
    price = float(df["close"].iloc[-1])
    prev  = float(df["close"].iloc[-2]) if len(df) > 1 else price
    log   = load_log(5)
    last  = next((d for d in log if d.get("pair") == pair), {})
    all_data[pair] = {
        "df": df, "rsi": rsi, "price": price, "prev": prev,
        "decision": last.get("decision", "HOLD"),
        "reason":   last.get("reason", "Awaiting signal…"),
    }

feed  = load_log(20)
buys  = sum(1 for d in feed if d.get("decision","").upper() == "BUY")
sells = sum(1 for d in feed if d.get("decision","").upper() == "SELL")
holds = sum(1 for d in feed if d.get("decision","").upper() == "HOLD")

# ── HEADER ────────────────────────────────────────────────────────────────────
header_main, header_right = st.columns([6, 1])
with header_main:
    st.markdown("""
<div class="header-wrap" style="border-bottom:none;margin-bottom:0;">
  <div>
    <span class="logo">KRATO</span>
    <span class="logo-sub">AI TRADING TERMINAL</span>
  </div>
</div>
""", unsafe_allow_html=True)
with header_right:
    st.markdown(f"""
<div style="font-family:'DM Mono',monospace;font-size:0.65rem;color:#94A3B8;
            text-align:right;margin-bottom:4px;">{st.session_state.username}</div>
<div class="live-badge" style="justify-content:flex-end;margin-bottom:6px;">
  <span class="live-dot"></span>
  {"LIVE" if DATA_LIVE else "DEMO"} &nbsp;·&nbsp; {datetime.now().strftime("%H:%M:%S")}
</div>
""", unsafe_allow_html=True)
    if st.button("Logout", key="logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()
st.markdown('<hr style="border:none;border-top:1.5px solid #E2E8F0;margin:0 0 1.75rem 0;">', unsafe_allow_html=True)

# ── STAT CHIPS ────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="chips-row">
  <div class="chip">PAIRS<b>{len(PAIRS)}</b></div>
  <div class="chip">SIGNALS<b>{len(feed)}</b></div>
  <div class="chip">BUY<b class="g">{buys}</b></div>
  <div class="chip">SELL<b class="r">{sells}</b></div>
  <div class="chip">HOLD<b>{holds}</b></div>
  <div class="chip">REFRESH<b>60s</b></div>
</div>
""", unsafe_allow_html=True)

# ── [1] PRICE CARDS ───────────────────────────────────────────────────────────
st.markdown('<div class="section-title">Live Prices</div>', unsafe_allow_html=True)
card_cols = st.columns(3, gap="medium")

for i, pair in enumerate(PAIRS):
    d       = all_data[pair]
    price   = d["price"]
    prev    = d["prev"]
    rsi     = d["rsi"]
    dec     = d["decision"].upper()
    tick    = TICKER_LABEL[pair]
    coin_c  = COIN_COLOR[pair]
    cls     = dc(dec)
    pct     = ((price - prev) / prev * 100) if prev else 0
    arrow   = "▲" if pct >= 0 else "▼"
    chg_cls = "up" if pct >= 0 else "down"
    pfmt    = f"${price:,.2f}" if price < 10000 else f"${price:,.0f}"
    rc      = rsi_color(rsi)

    with card_cols[i]:
        st.markdown(f"""
<div class="price-card" style="border-left-color:{coin_c};">
  <div class="coin-label">{tick} / USD</div>
  <div class="coin-price">{pfmt}</div>
  <div class="coin-change {chg_cls}">{arrow} {abs(pct):.2f}%</div>
  <span class="badge {cls}">{dec}</span>
  <div class="rsi-row">
    <div class="rsi-meta">
      <span style="color:#94A3B8;">RSI</span>
      <span style="color:{rc};font-weight:500;">{rsi:.1f}</span>
    </div>
    <div class="rsi-track">
      <div class="rsi-fill" style="width:{rsi:.1f}%;background:{rc};"></div>
    </div>
    <div class="rsi-zone-labels">
      <span>0</span><span>30</span><span>70</span><span>100</span>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── [2] CHART  +  [3] FEED ────────────────────────────────────────────────────
left, right = st.columns([3, 2], gap="medium")

with left:
    st.markdown('<div class="section-title">24h Price Chart</div>', unsafe_allow_html=True)
    fig = go.Figure()

    for pair in PAIRS:
        df   = all_data[pair]["df"].sort_values("timestamp")
        base = df["close"].iloc[0]
        pct  = (df["close"] - base) / base * 100
        col  = COIN_COLOR[pair]
        fill = COIN_FILL[pair]
        tick = TICKER_LABEL[pair]

        fig.add_trace(go.Scatter(
            x=df["timestamp"], y=pct,
            fill="tozeroy", fillcolor=fill,
            line=dict(color="rgba(0,0,0,0)", width=0),
            showlegend=False, hoverinfo="skip",
        ))
        fig.add_trace(go.Scatter(
            x=df["timestamp"], y=pct,
            name=tick, mode="lines",
            line=dict(color=col, width=2.2),
            hovertemplate=f"<b>{tick}</b>  %{{y:+.2f}}%<extra></extra>",
        ))

    fig.update_layout(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="DM Mono, monospace", color="#94A3B8", size=10),
        legend=dict(
            orientation="h", y=1.08, x=0,
            font=dict(size=11, color="#0F172A"),
            bgcolor="rgba(0,0,0,0)",
        ),
        margin=dict(l=0, r=4, t=30, b=0),
        hovermode="x unified",
        xaxis=dict(
            gridcolor="#F1F5F9", showline=False,
            tickfont=dict(size=9, color="#94A3B8"),
            tickformat="%H:%M",
        ),
        yaxis=dict(
            gridcolor="#F1F5F9", showline=False,
            tickfont=dict(size=9, color="#94A3B8"),
            ticksuffix="%",
            zeroline=True, zerolinecolor="#E2E8F0", zerolinewidth=1,
        ),
        height=370,
    )

    st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="section-title">Decision Feed — Last 20</div>', unsafe_allow_html=True)

    if feed:
        rows = ""
        for entry in feed:
            ts = entry.get("timestamp", "")
            try:
                ts_fmt = datetime.fromisoformat(ts).strftime("%m/%d %H:%M:%S")
            except Exception:
                ts_fmt = ts[:16]
            pair_raw = entry.get("pair", "—").replace("/USD", "")
            rsi_val  = entry.get("rsi", 0)
            dec_raw  = entry.get("decision", "HOLD").upper()
            reason   = entry.get("reason", "")
            badge_c  = dc(dec_raw)
            rows += f"""<div class="feed-row">
  <span class="feed-time">{ts_fmt}</span>
  <span class="feed-pair">{pair_raw}</span>
  <span class="feed-rsi">{float(rsi_val):.1f}</span>
  <span class="feed-badge {badge_c}">{dec_raw}</span>
  <span class="feed-reason">{reason}</span>
</div>"""

        st.markdown(f"""
<div class="feed-wrap">
  <div class="feed-head">
    <span>TIME</span><span>PAIR</span><span>RSI</span><span>SIG</span>
    <span style="padding-left:8px;">SIGNAL REASON</span>
  </div>
  <div class="feed-body">{rows}</div>
</div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
<div class="feed-wrap" style="padding:2.5rem;text-align:center;">
  <div style="font-family:'DM Mono',monospace;font-size:0.72rem;color:#CBD5E1;">
    No decisions yet — start the agent.
  </div>
</div>""", unsafe_allow_html=True)

# ── [4] RSI GAUGES ───────────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="section-title">RSI Gauges</div>', unsafe_allow_html=True)

g_cols = st.columns(3, gap="medium")
for i, pair in enumerate(PAIRS):
    rsi   = all_data[pair]["rsi"]
    tick  = TICKER_LABEL[pair]
    col   = COIN_COLOR[pair]
    gc    = "#DC2626" if rsi < 30 else "#16A34A" if rsi > 70 else col
    label = "OVERSOLD" if rsi < 30 else "OVERBOUGHT" if rsi > 70 else "NEUTRAL"

    fig_g = go.Figure(go.Indicator(
        mode="gauge+number",
        value=rsi,
        number=dict(font=dict(color="#0F172A", family="DM Mono, monospace", size=34)),
        gauge=dict(
            axis=dict(
                range=[0, 100],
                tickvals=[0, 30, 70, 100],
                tickfont=dict(color="#CBD5E1", size=9, family="DM Mono, monospace"),
                tickcolor="#E2E8F0",
            ),
            bar=dict(color=gc, thickness=0.6),
            bgcolor="#F8FAFC",
            borderwidth=0,
            steps=[
                dict(range=[0, 30],   color="rgba(220,38,38,0.07)"),
                dict(range=[30, 70],  color="rgba(241,245,249,1)"),
                dict(range=[70, 100], color="rgba(22,163,74,0.07)"),
            ],
            threshold=dict(line=dict(color=gc, width=2), thickness=0.8, value=rsi),
        ),
        title=dict(
            text=f"<b>{tick}</b>  <span style='font-size:0.55rem;color:#94A3B8'>{label}</span>",
            font=dict(size=13, family="DM Sans, sans-serif", color="#0F172A"),
        ),
        domain=dict(x=[0, 1], y=[0, 1]),
    ))
    fig_g.update_layout(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        margin=dict(l=16, r=16, t=16, b=8),
        height=210,
        font=dict(color="#94A3B8"),
    )
    with g_cols[i]:
        st.markdown('<div class="gauge-card">', unsafe_allow_html=True)
        st.plotly_chart(fig_g, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

# ── FOOTER ────────────────────────────────────────────────────────────────────
st.markdown(
    f'<div class="footer">Last refreshed {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} · Auto-refresh every {REFRESH_SEC}s</div>',
    unsafe_allow_html=True,
)

time.sleep(REFRESH_SEC)
st.session_state.tick += 1
st.rerun()
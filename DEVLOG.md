# KRATO — Development Log

A running record of every meaningful build session: what was built, why decisions were made,
and what to keep in mind going forward. Read this before picking up where you left off.

---

## [2026-04-03] Config Layer

### What is the config layer?

The config layer is the single source of truth for how KRATO behaves. Instead of hardcoding
values like "trade BTC" or "stop-loss at 2%" scattered throughout the codebase, everything
is declared in one place. This makes it easy to change behaviour without hunting through code.

### Files touched

| File | Purpose |
|------|---------|
| `config/settings.yaml` | All trading parameters, risk limits, and indicator config |
| `config/.env.example` | Template for secrets and environment-specific values |

### What each file does

**`config/settings.yaml`**
- Declares which pairs to trade (`BTC/USD`, `ETH/USD`, `SOL/USD`) and on what candle
  timeframe (`1h`).
- Sets hard risk limits that the agent will enforce before placing any order:
  - Max position size: 10 % of portfolio per trade
  - Max daily loss: 5 % before the agent pauses for the day
  - Stop-loss: 2 % adverse move triggers an exit
- Lists the four indicators the signal layer will compute: RSI, MACD, Bollinger Bands,
  and a 50-period SMA. Each entry includes the standard parameters used in retail trading.
- Sets `mode: paper` so no real orders are ever sent until you deliberately flip this.

**`config/.env.example`**
- A committed template (safe to push to GitHub) showing every environment variable the
  app needs, with placeholder values.
- The real secrets live in `config/.env` (never committed).
- Covers: Kraken API credentials, execution mode, database URL, and optional Telegram
  alert settings.

### Key decisions

1. **YAML for settings, `.env` for secrets.**
   Settings like timeframe and risk limits belong in version control — you want to see
   their history. Secrets (API keys, DB passwords) must never be committed. Splitting them
   into two files is a well-established pattern.

2. **Paper mode as the safe default.**
   `mode: paper` is set in both `settings.yaml` and `.env.example`. Switching to live
   requires a deliberate change in two places, making accidental live trading very unlikely.

3. **Risk limits chosen conservatively.**
   10 % max position and 2 % stop-loss are standard starting points for algorithmic
   strategies. They limit downside while leaving room to observe how the signals behave
   before tightening or loosening constraints.

4. **Indicator parameters are vanilla.**
   RSI(14), MACD(12,26,9), BB(20,2), SMA(50) are the textbook defaults. They are widely
   used, well-documented, and make it easy to compare KRATO's signals against public
   analysis. Custom parameters come later after backtesting.

5. **SQLite as the default database.**
   `DATABASE_URL=sqlite:///./krato.db` requires zero setup — perfect for local development
   and early testing. Switching to Postgres later only requires changing one env var.

### What comes next

- `config/settings.py` (or equivalent loader) — code that reads `settings.yaml` and
  `.env` at startup, validates all values, and exposes a typed `Settings` object to the
  rest of the app.
- Signal layer — compute the four indicators against live Kraken candle data.
- Risk engine — enforce the limits defined here before any order reaches the execution layer.

---
## MVP — Completed April 3, 2026

### What we built
End to end pipeline that runs every 60 seconds automatically.

### Components built
- data/fetcher.py — fetches live OHLCV data from Kraken CLI
- signals/indicators.py — calculates RSI
- strategy/brain.py — makes buy/sell/hold decision based on RSI
- log_manager/decision_logger.py — logs every decision to logs/decisions.log
- orchestrator.py — main loop that runs everything

### Key decisions
- Used Kraken CLI instead of raw API — simpler, no auth needed for market data
- Renamed logging/ to log_manager/ to avoid conflict with Python built-in
- Interval set to 60 seconds for MVP, will increase in V1
- Paper mode only — no real money

### Next — V1
- Add MACD, Bollinger Bands, Moving Average
- Signal aggregator
- Risk management
- Order execution in paper mode
- Database storage

## V1 — Completed April 3, 2026

### What we built
Full trading pipeline with multi-indicator analysis, paper trading, 
risk management, database storage, and live dashboard.

### Components built
- signals/indicators.py — added MACD, Bollinger Bands, MA50 alongside RSI
- signals/aggregator.py — combines all 4 indicators into one verdict using majority voting
- execution/paper_trading.py — paper buy/sell/status via Kraken CLI
- risk/pre_trade.py — blocks trades that exceed position size or daily loss limits
- strategy/position_sizing.py — calculates trade volume as 10% of available balance
- storage/database.py — SQLite database storing all decisions and trades
- orchestrator.py — fully wired pipeline running every 60 seconds
- dashboard/app.py — now reads from database, shows live updates

### Key decisions
- Signal aggregator requires 3 out of 4 indicator votes to act — reduces false signals
- Paper trading mode only — no real money
- Database replaced log file as source of truth for dashboard
- All __init__.py files added so modules import correctly
- Renamed logging/ to log_manager/ to avoid Python built-in conflict

### Next — V2
- VWAP and ATR indicators
- PnL analytics and Sharpe ratio
- Backtesting module
- Telegram alerts
- Dashboard polish
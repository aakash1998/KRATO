

# KRATO — AI Trading Agent
> Kraken + Auto | Built for the AI Trading Agents Hackathon on lablab.ai

KRATO is an autonomous AI crypto trading agent that monitors crypto markets, analyzes technical indicators, reads news sentiment, and makes intelligent buy/sell/hold decisions using a real LLM — fully automated, transparent, and risk-controlled.

---

## What it does
- Watches up to 10 crypto pairs on Kraken 24/7
- Fetches live news sentiment from Alpha Vantage (50 articles per coin)
- Analyzes 4 technical indicators: RSI, MACD, Bollinger Bands, MA50
- Makes AI-powered decisions using Groq (Llama 3.3 70B)
- Executes trades via Kraken CLI in paper trading mode
- Manages risk with pre-trade checks, position limits, and circuit breakers
- Logs every decision with confidence score and full reasoning
- Tracks performance in real time on a live dashboard
- User login, coin selection, and risk profile via web UI

---

## Project Structure
```
KRATO/
├── config/           # settings and API key templates
├── data/             # market data fetching, normalization, Alpha Vantage sentiment
├── signals/          # technical indicators and signal aggregation
├── strategy/         # Groq AI brain and position sizing
├── risk/             # pre-trade checks, post-trade monitoring, circuit breaker
├── execution/        # Kraken CLI interface, order management, paper trading
├── storage/          # SQLite database — decisions, trades, sentiment, users
├── analytics/        # PnL, Sharpe ratio, drawdown metrics
├── backtesting/      # test strategies against historical data
├── log_manager/      # decision, trade, and error logging
├── alerts/           # Telegram/email notifications
├── dashboard/        # real-time Streamlit monitoring UI
├── orchestrator.py   # main loop that runs everything
└── main.py           # entry point — start here
```

---

## Getting Started

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/KRATO.git
cd KRATO
```

### 2. Create and activate virtual environment
```bash
python -m venv venv

# Mac/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Install Kraken CLI
```bash
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/krakenfx/kraken-cli/releases/latest/download/kraken-cli-installer.sh | sh
sudo cp ~/.cargo/bin/kraken /usr/local/bin/
kraken --version
```

### 5. Set up environment variables
```bash
cp config/.env.example .env
```
Open `.env` and fill in your API keys:
```
KRAKEN_API_KEY=your_kraken_api_key
KRAKEN_API_SECRET=your_kraken_api_secret
GROQ_API_KEY=your_groq_api_key
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key
MODE=paper
```

### 6. Configure settings
Open `config/settings.yaml` and set:
- Which crypto pairs to watch (default: BTC/USD, ETH/USD, SOL/USD)
- Timeframe (default: 1h)
- Risk limits
- Active user

### 7. Initialize paper trading account
```bash
kraken paper init --balance 10000
```

### 8. Run KRATO
```bash
# Run everything — agent + dashboard
python main.py

# Run agent only
python main.py --mode agent

# Run dashboard only
python main.py --mode dashboard
```

### 9. Open the dashboard
Go to: http://localhost:8501
- Sign up or log in
- Select your coins from 752 available USD pairs
- Set your risk profile
- Click Start Agent

---

## API Keys Required

| Key | Where to get | Free tier |
|-----|-------------|-----------|
| Kraken API | kraken.com → Settings → API | Yes |
| Groq API | console.groq.com | Yes — 1000 req/day |
| Alpha Vantage | alphavantage.co | Yes — 25 req/day |

⚠️ Never commit your `.env` file. It is already in `.gitignore`.

---

## How the AI works

```
Kraken CLI (live prices)
        +
Alpha Vantage (news sentiment)
        +
RSI + MACD + Bollinger + MA50
        ↓
Groq LLM (Llama 3.3 70B)
"Given RSI=28, MACD bullish crossover, 
 price below lower Bollinger Band, 
 and BULLISH news sentiment — BUY with 78% confidence"
        ↓
Risk Check (position size, daily loss limit)
        ↓
Paper Trade Executed via Kraken CLI
        ↓
Logged to database with full reasoning
```

---

## Tech Stack
- Python 3.11+
- Kraken CLI (trading execution)
- Groq API — Llama 3.3 70B (AI decision making)
- Alpha Vantage API (news sentiment)
- pandas + pandas_ta (technical indicators)
- SQLite (persistent storage)
- Streamlit + Plotly (dashboard)
- python-dotenv (environment management)

---

## Architecture Overview

13 layers from data to dashboard:

```
Market Data → Normalize → Indicators → Signals
→ Alpha Vantage Sentiment → Groq AI Brain
→ Risk Check → Order Manager → Kraken CLI → Trade Executed
→ Database → Analytics → Dashboard
```

---

## Version History
- MVP — Live data, RSI, decisions, logging, dashboard
- V1 — All indicators, signal aggregator, paper trading, risk manager, database
- V2 — Groq AI brain, Alpha Vantage sentiment, user login, coin selection
- V3 (coming) — Braintrust evals, PnL analytics, Telegram alerts, Railway hosting

---

## Future Scope
- Multi-user support with isolated agent loops per user
- FastAPI backend + React frontend
- PostgreSQL instead of SQLite
- Real trading mode with live Kraken API
- Level 2 order book analysis
- VWAP and ATR indicators
- Backtesting module
- Performance leaderboard

---

## Team
Built for the [AI Trading Agents Hackathon](https://lablab.ai/ai-hackathons/ai-trading-agents) on lablab.ai

⚠️ This project is for educational and hackathon purposes. Trading involves real financial risk. Always test in paper mode first.
``
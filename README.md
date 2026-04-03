# KRATO — AI Trading Agent
> Kraken + Auto | Built for the AI Trading Agents Hackathon on lablab.ai

KRATO is an autonomous AI trading agent that monitors crypto markets, analyzes signals, and executes trades on Kraken — fully automated, transparent, and risk-controlled.

---

## What it does
- Watches multiple crypto pairs on Kraken 24/7
- Analyzes technical indicators (RSI, MACD, Moving Averages, Bollinger Bands)
- Makes buy/sell/hold decisions using an AI strategy engine
- Executes trades via Kraken CLI
- Manages risk with pre-trade checks, stop-losses, and circuit breakers
- Logs every decision and trade transparently
- Tracks performance in real time (PnL, Sharpe ratio, drawdown)

---

## Project Structure
```
KRATO/
├── config/           # settings and API key templates
├── data/             # market data fetching and normalization
├── signals/          # technical indicators and signal aggregation
├── strategy/         # AI brain — decision making and position sizing
├── risk/             # pre-trade checks, post-trade monitoring, circuit breaker
├── execution/        # Kraken CLI interface, order management, paper trading
├── storage/          # in-memory state and persistent database
├── analytics/        # PnL, Sharpe ratio, drawdown metrics
├── backtesting/      # test strategies against historical data
├── logging/          # decision, trade, and error logging
├── alerts/           # Telegram/email notifications
├── dashboard/        # real-time monitoring UI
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

### 4. Set up your environment variables
```bash
cp config/.env.example .env
```
Then open `.env` and fill in your Kraken API key and secret.

### 5. Configure your settings
Open `config/settings.yaml` and set:
- Which crypto pairs to watch
- Timeframe (e.g. 1h, 4h)
- Risk limits
- Paper trading or live mode

### 6. Run in paper trading mode (recommended first)
```bash
python main.py --mode paper
```

### 7. Run in live mode
```bash
python main.py --mode live
```

---

## Environment Variables
Copy `.env.example` to `.env` and fill in:
```
KRAKEN_API_KEY=your_api_key_here
KRAKEN_API_SECRET=your_api_secret_here
MODE=paper
```
⚠️ Never commit your `.env` file. It is already in `.gitignore`.

---

## Tech Stack
- Python 3.11+
- Kraken CLI
- pandas + pandas_ta (technical indicators)
- SQLite (persistent storage)
- Streamlit (dashboard)
- python-dotenv (environment management)

---

## Architecture Overview
```
Market Data → Normalize → Indicators → Signals → Strategy Brain
     → Risk Check → Order Manager → Kraken CLI → Trade Executed
          → Logged → Analytics Updated → Dashboard
```

---

## Pending Decisions (to finalize during build)
- [ ] Which crypto pairs to watch
- [ ] Which timeframe to trade on
- [ ] Entry and exit rules
- [ ] Slippage and fee accounting

---

## Team
Built for the [AI Trading Agents Hackathon](https://lablab.ai/ai-hackathons/ai-trading-agents) on lablab.ai

⚠️ This project is for educational and hackathon purposes. Trading involves real financial risk. Always test in paper mode first.
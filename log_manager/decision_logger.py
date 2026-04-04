import logging
import json
from datetime import datetime
from pathlib import Path

log_dir = Path(__file__).parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

log_file = log_dir / "decisions.log"

def log_decision(decision: dict):
    """
    Logs every decision the agent makes with a timestamp.
    decision: { pair, rsi, decision, reason }
    """
    try:
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "pair": decision["pair"],
            "rsi": round(decision["rsi"], 2),
            "decision": decision["decision"],
            "reason": decision["reason"]
        }

        with open(log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")

        logger.info(f"Decision logged for {decision['pair']}: {decision['decision']}")

    except Exception as e:
        logger.error(f"Failed to log decision: {e}")


if __name__ == "__main__":
    test_decision = {
        "pair": "BTC/USD",
        "rsi": 28.5,
        "decision": "BUY",
        "reason": "RSI 28.5 is below 30 — oversold"
    }
    log_decision(test_decision)
    print("Check logs/decisions.log")
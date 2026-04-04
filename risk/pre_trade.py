import logging
from execution.paper_trading import get_paper_status

logger = logging.getLogger(__name__)

MAX_POSITION_PCT = 0.10
MAX_DAILY_LOSS_PCT = 0.05
STARTING_BALANCE = 10000.0

def check_pre_trade(decision: str, volume: float, price: float) -> dict:
    """
    Checks if a trade is safe before executing.
    Returns { approved: bool, reason: str }
    """
    try:
        if decision == "HOLD":
            return {"approved": False, "reason": "Decision is HOLD — no trade needed"}

        status = get_paper_status()
        current_value = status.get("current_value", STARTING_BALANCE)

        trade_cost = volume * price
        max_allowed = current_value * MAX_POSITION_PCT
        if trade_cost > max_allowed:
            return {
                "approved": False,
                "reason": f"Trade size ${trade_cost:.2f} exceeds max allowed ${max_allowed:.2f}"
            }

        loss = STARTING_BALANCE - current_value
        loss_pct = loss / STARTING_BALANCE
        if loss_pct > MAX_DAILY_LOSS_PCT:
            return {
                "approved": False,
                "reason": f"Daily loss {loss_pct*100:.2f}% exceeds max {MAX_DAILY_LOSS_PCT*100:.2f}%"
            }

        return {
            "approved": True,
            "reason": f"Trade approved — size ${trade_cost:.2f} within limits"
        }

    except Exception as e:
        logger.error(f"Risk check failed: {e}")
        return {"approved": False, "reason": f"Risk check error — blocking trade: {e}"}


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    result = check_pre_trade("BUY", 0.001, 66900)
    print(f"\nRisk Check Result: {result['approved']}")
    print(f"Reason: {result['reason']}")
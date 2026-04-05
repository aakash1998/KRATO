import argparse
import subprocess
import sys
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def run_agent():
    """Start the trading agent orchestrator."""
    logger.info("Starting KRATO trading agent...")
    from orchestrator import run, load_config
    config = load_config()
    interval = config["orchestrator"]["interval_seconds"]
    run(interval_seconds=interval)

def run_dashboard():
    """Start the Streamlit dashboard."""
    logger.info("Starting KRATO dashboard...")
    dashboard_path = Path(__file__).parent / "dashboard" / "app.py"
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(dashboard_path),
        "--server.port", "8501"
    ])

def run_both():
    """Start both agent and dashboard simultaneously."""
    import threading
    logger.info("Starting KRATO — agent + dashboard...")

    agent_thread = threading.Thread(target=run_agent, daemon=True)
    agent_thread.start()

    run_dashboard()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="KRATO — AI Trading Agent")
    parser.add_argument(
        "--mode",
        choices=["agent", "dashboard", "all"],
        default="all",
        help="agent: run trading agent only | dashboard: run dashboard only | all: run both"
    )
    args = parser.parse_args()

    if args.mode == "agent":
        run_agent()
    elif args.mode == "dashboard":
        run_dashboard()
    else:
        run_both()

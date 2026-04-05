import requests
import time
import logging
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
from storage.database import save_sentiment

ROOT = Path(__file__).parent.parent

logger = logging.getLogger(__name__)

_cache = {}


def load_api_key() -> str:
    load_dotenv(dotenv_path=ROOT / ".env")
    key = os.getenv("ALPHA_VANTAGE_API_KEY", "")
    if not key:
        logger.error("ALPHA_VANTAGE_API_KEY not found in .env")
    return key


def format_symbol(pair: str) -> str:
    return pair.split("/")[0].strip()


def get_crypto_news_sentiment(pair: str) -> dict:
    symbol = format_symbol(pair)
    cache_key = f"news_{pair}"
    fallback = {
        "pair": pair,
        "symbol": symbol,
        "overall_sentiment": "NEUTRAL",
        "average_score": 0.0,
        "article_count": 0,
        "articles": [],
        "source": "fallback"
    }

    # Check cache
    if cache_key in _cache:
        entry = _cache[cache_key]
        if time.time() - entry["timestamp"] < 300:
            logger.info(f"Cache hit for {pair} — skipping API call")
            return entry["data"]

    logger.info(f"Fetching Alpha Vantage sentiment for {pair}...")

    try:
        response = requests.get(
            "https://www.alphavantage.co/query",
            params={
                "function": "NEWS_SENTIMENT",
                "tickers": f"CRYPTO:{symbol}",
                "apikey": load_api_key(),
                "limit": 5,
            },
            timeout=10
        )
    except Exception as e:
        logger.error(f"Request failed for {pair}: {e}")
        return fallback

    if response.status_code != 200:
        logger.error(f"Alpha Vantage returned status {response.status_code} for {pair}")
        return fallback

    data = response.json()

    if "Note" in data:
        logger.warning("Rate limit hit on Alpha Vantage — returning fallback")
        return fallback

    if "feed" not in data:
        logger.error(f"No 'feed' key in Alpha Vantage response for {pair}")
        return fallback

    feed = data["feed"]
    if not feed:
        result = {**fallback, "source": "alpha_vantage"}
        _cache[cache_key] = {"data": result, "timestamp": time.time()}
        return result

    articles = []
    for article in feed:
        articles.append({
            "title": article.get("title", ""),
            "time_published": article.get("time_published", ""),
            "sentiment_score": float(article.get("overall_sentiment_score", 0)),
            "sentiment_label": article.get("overall_sentiment_label", "Neutral"),
        })

    logger.info(f"Alpha Vantage returned {len(articles)} articles for {pair}")

    average_sentiment_score = sum(a["sentiment_score"] for a in articles) / len(articles)

    if average_sentiment_score > 0.15:
        overall_sentiment = "BULLISH"
    elif average_sentiment_score < -0.15:
        overall_sentiment = "BEARISH"
    else:
        overall_sentiment = "NEUTRAL"

    result = {
        "pair": pair,
        "symbol": symbol,
        "overall_sentiment": overall_sentiment,
        "average_score": round(average_sentiment_score, 4),
        "article_count": len(articles),
        "articles": articles,
        "source": "alpha_vantage"
    }

    _cache[cache_key] = {"data": result, "timestamp": time.time()}

    try:
        save_sentiment(result)
        logger.info(f"Sentiment saved to database for {pair}")
    except Exception as e:
        logger.error(f"Failed to save sentiment to database: {e}")

    return result


def get_all_sentiment(pairs: list) -> dict:
    results = {}
    for i, pair in enumerate(pairs):
        results[pair] = get_crypto_news_sentiment(pair)
        if i < len(pairs) - 1:
            time.sleep(2)
    return results


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s")

    test_pairs = ["BTC/USD", "ETH/USD", "SOL/USD", "ADA/USD", "XRP/USD"]

    print("\n--- First call (should hit API) ---")
    results = get_all_sentiment(test_pairs)
    for pair, data in results.items():
        print(f"{pair}: {data['overall_sentiment']} "
              f"(score: {data['average_score']}, "
              f"articles: {data['article_count']}, "
              f"source: {data['source']})")

    print("\n--- Second call (should be cache hits) ---")
    results2 = get_all_sentiment(test_pairs)
    for pair, data in results2.items():
        print(f"{pair}: {data['overall_sentiment']} (source: {data['source']})")

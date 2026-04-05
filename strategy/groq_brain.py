import os
import json
import time
import logging
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

ROOT = Path(__file__).parent.parent
load_dotenv(dotenv_path=ROOT / ".env")
logger = logging.getLogger(__name__)
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYSTEM_PROMPT = """You are an expert cryptocurrency trader and quantitative analyst with 20 years of experience in crypto markets.

CONTEXT:
- You are analyzing 1-hour candle data for crypto pairs
- Crypto markets run 24/7 and are highly volatile
- You are managing a paper trading account starting with $10,000 USD
- Risk management is your top priority
- Technical indicators are your PRIMARY signal
- News sentiment is SECONDARY confirmation only

DECISION RULES:
- Only recommend BUY or SELL if confidence is above 65%
- If indicators conflict or are unclear, always HOLD
- Never chase momentum — if price already moved significantly, HOLD
- Weight technicals higher than sentiment

RESPONSE FORMAT:
Respond with ONLY a valid JSON object.
No markdown, no code blocks, no text before or after the JSON.
Required format:
{
  "decision": "BUY" or "SELL" or "HOLD",
  "confidence": integer between 0 and 100,
  "reasoning": "2-3 sentences max",
  "key_factors": ["factor 1", "factor 2", "factor 3"]
}

EXAMPLES:

Example 1 - Strong BUY signal:
RSI=27, MACD bullish crossover, price below lower BB, BULLISH sentiment
{"decision":"BUY","confidence":78,"reasoning":"RSI deeply oversold at 27 with MACD confirming bullish crossover. Price at lower Bollinger Band suggests reversal. Bullish sentiment confirms.","key_factors":["RSI oversold","MACD bullish crossover","Lower BB support"]}

Example 2 - HOLD despite good news:
RSI=65, MACD flat, price within bands, BULLISH sentiment
{"decision":"HOLD","confidence":52,"reasoning":"Despite bullish sentiment, technicals not confirming. RSI approaching overbought and MACD is flat. Waiting for clearer technical entry.","key_factors":["RSI approaching overbought","MACD flat","No technical confirmation"]}

Example 3 - SELL signal:
RSI=74, MACD bearish crossover, price above upper BB, NEUTRAL sentiment
{"decision":"SELL","confidence":72,"reasoning":"RSI overbought at 74 with MACD bearish crossover. Price extended above upper BB suggests pullback. No sentiment support for continued rise.","key_factors":["RSI overbought","MACD bearish","Upper BB breach"]}"""


def build_indicators_dict(df, pair: str) -> dict:
    latest = df.iloc[-1]
    return {
        "pair": pair,
        "current_price": float(latest["close"]),
        "rsi": float(latest["rsi"]),
        "macd": float(latest["macd"]),
        "macd_signal": float(latest["macd_signal"]),
        "bb_upper": float(latest["bb_upper"]),
        "bb_lower": float(latest["bb_lower"]),
        "bb_middle": float(latest["bb_middle"]),
        "ma": float(latest["ma"]),
        "price_vs_ma": "above" if latest["close"] > latest["ma"] else "below",
        "price_vs_bb": (
            "above upper" if latest["close"] > latest["bb_upper"]
            else "below lower" if latest["close"] < latest["bb_lower"]
            else "within bands"
        )
    }


def build_prompt(indicators: dict, sentiment: dict) -> str:
    return f"""Analyze {indicators['pair']} and make a trading decision.

TECHNICAL INDICATORS (1-hour candles):
- Current Price: ${indicators['current_price']:.2f}
- RSI(14): {indicators['rsi']:.2f}
  (below 30=oversold buy signal, above 70=overbought sell signal)
- MACD: {indicators['macd']:.4f} vs Signal: {indicators['macd_signal']:.4f}
  ({'bullish - MACD above signal' if indicators['macd'] > indicators['macd_signal'] else 'bearish - MACD below signal'})
- Price vs MA50: {indicators['price_vs_ma']}
  (above=uptrend, below=downtrend)
- Bollinger Bands: price is {indicators['price_vs_bb']}
  (below lower=oversold, above upper=overbought, within=neutral)

NEWS SENTIMENT ({sentiment['article_count']} recent articles):
- Verdict: {sentiment['overall_sentiment']} (score: {sentiment['average_score']:.4f}, range: -1 very bearish to +1 very bullish)
- Top headline: {sentiment.get('top_headline', 'unavailable')}

Make your trading decision now. Remember: respond with ONLY the JSON object."""


def parse_groq_response(content: str) -> dict:
    content = content.strip()
    content = content.replace("```json", "").replace("```", "").strip()
    parsed = json.loads(content)
    for key in ("decision", "confidence", "reasoning", "key_factors"):
        if key not in parsed:
            raise ValueError(f"Missing required key: {key}")
    if parsed["decision"] not in ("BUY", "SELL", "HOLD"):
        raise ValueError(f"Invalid decision: {parsed['decision']}")
    if not isinstance(parsed["confidence"], int) or not (0 <= parsed["confidence"] <= 100):
        raise ValueError(f"Invalid confidence: {parsed['confidence']}")
    return parsed


def make_ai_decision(pair: str, indicators: dict, sentiment: dict) -> dict:
    prompt = build_prompt(indicators, sentiment)
    MAX_RETRIES = 2

    for attempt in range(MAX_RETRIES):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=400
            )
            content = response.choices[0].message.content

            logger.debug(f"Groq raw response for {pair}: {content}")

            usage = response.usage
            logger.info(f"Groq tokens used — prompt: {usage.prompt_tokens}, completion: {usage.completion_tokens}")

            result = parse_groq_response(content)

            if result["decision"] in ("BUY", "SELL") and result["confidence"] < 65:
                logger.warning(
                    f"Groq returned {result['decision']} with low confidence "
                    f"{result['confidence']}% — overriding to HOLD"
                )
                result["decision"] = "HOLD"
                result["reasoning"] = (
                    f"Confidence too low ({result['confidence']}%). "
                    + result["reasoning"]
                )

            logger.info(
                f"Groq decision for {pair}: {result['decision']} "
                f"(confidence: {result['confidence']}%) | {result['reasoning']}"
            )

            return {
                "pair": pair,
                "decision": result["decision"],
                "confidence": result["confidence"],
                "reasoning": result["reasoning"],
                "key_factors": result["key_factors"],
                "source": "groq_llm"
            }

        except Exception as e:
            logger.warning(f"Groq attempt {attempt + 1} failed: {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(2)
            else:
                logger.error(f"All Groq attempts failed for {pair}. Using fallback.")
                return fallback_decision(pair, indicators)


def fallback_decision(pair: str, indicators: dict) -> dict:
    votes_buy = 0
    votes_sell = 0

    if indicators["rsi"] < 30:
        votes_buy += 1
    elif indicators["rsi"] > 70:
        votes_sell += 1

    if indicators["macd"] > indicators["macd_signal"]:
        votes_buy += 1
    else:
        votes_sell += 1

    if indicators["current_price"] > indicators["ma"]:
        votes_buy += 1
    else:
        votes_sell += 1

    if indicators["price_vs_bb"] == "below lower":
        votes_buy += 1
    elif indicators["price_vs_bb"] == "above upper":
        votes_sell += 1

    if votes_buy >= 3:
        decision = "BUY"
    elif votes_sell >= 3:
        decision = "SELL"
    else:
        decision = "HOLD"

    return {
        "pair": pair,
        "decision": decision,
        "confidence": 50,
        "reasoning": "Fallback mode: Groq unavailable. Using indicator majority vote.",
        "key_factors": ["RSI", "MACD", "MA50", "Bollinger Bands"],
        "source": "fallback_indicators"
    }


if __name__ == "__main__":
    import sys
    import logging
    sys.path.insert(0, str(ROOT))
    logging.basicConfig(level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s")

    from data.fetcher import get_market_data
    from signals.indicators import calculate_all
    from data.alpha_vantage import get_crypto_news_sentiment

    pair = "BTC/USD"

    print(f"\nFetching market data for {pair}...")
    df = get_market_data(pair)
    df = calculate_all(df)

    indicators = build_indicators_dict(df, pair)
    sentiment = get_crypto_news_sentiment(pair)

    print(f"Price: ${indicators['current_price']:.2f}")
    print(f"RSI: {indicators['rsi']:.2f}")
    print(f"Sentiment: {sentiment['overall_sentiment']}")
    print(f"\nSending to Groq AI for decision...")

    result = make_ai_decision(pair, indicators, sentiment)

    print(f"\n{'='*50}")
    print(f"DECISION: {result['decision']}")
    print(f"CONFIDENCE: {result['confidence']}%")
    print(f"REASONING: {result['reasoning']}")
    print(f"KEY FACTORS: {', '.join(result['key_factors'])}")
    print(f"SOURCE: {result['source']}")
    print(f"{'='*50}")

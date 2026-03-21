"""
Market data fetching via yfinance with caching and error handling.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import threading
import time


# Simple in-memory cache
_cache: Dict[str, Dict[str, Any]] = {}
_cache_lock = threading.Lock()
CACHE_TTL = 15  # seconds


def _cache_get(key: str) -> Optional[Any]:
    with _cache_lock:
        entry = _cache.get(key)
        if entry and (time.time() - entry["ts"]) < CACHE_TTL:
            return entry["data"]
    return None


def _cache_set(key: str, data: Any):
    with _cache_lock:
        _cache[key] = {"data": data, "ts": time.time()}


def get_quote(ticker: str) -> Optional[Dict[str, Any]]:
    """Fetch real-time quote for a ticker."""
    key = f"quote_{ticker.upper()}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    try:
        tk = yf.Ticker(ticker.upper())
        info = tk.info
        hist = tk.history(period="2d", interval="1d")

        if hist.empty or not info:
            return None

        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        if current_price is None and not hist.empty:
            current_price = float(hist["Close"].iloc[-1])

        if current_price is None:
            return None

        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
        if prev_close is None and len(hist) >= 2:
            prev_close = float(hist["Close"].iloc[-2])
        if prev_close is None:
            prev_close = current_price

        change = current_price - prev_close
        pct_change = (change / prev_close * 100) if prev_close else 0.0

        result = {
            "ticker": ticker.upper(),
            "name": info.get("longName") or info.get("shortName", ticker.upper()),
            "price": round(current_price, 4),
            "prev_close": round(prev_close, 4),
            "change": round(change, 4),
            "pct_change": round(pct_change, 4),
            "volume": info.get("volume") or info.get("regularMarketVolume", 0),
            "avg_volume": info.get("averageVolume", 0),
            "market_cap": info.get("marketCap", 0),
            "pe_ratio": info.get("trailingPE", None),
            "week_52_high": info.get("fiftyTwoWeekHigh", None),
            "week_52_low": info.get("fiftyTwoWeekLow", None),
            "open": info.get("open") or info.get("regularMarketOpen", current_price),
            "high": info.get("dayHigh") or info.get("regularMarketDayHigh", current_price),
            "low": info.get("dayLow") or info.get("regularMarketDayLow", current_price),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
        }
        _cache_set(key, result)
        return result

    except Exception:
        return None


def get_chart_data(ticker: str, period: str = "1mo", interval: str = "1d") -> Optional[pd.DataFrame]:
    """Fetch OHLCV data for candlestick chart."""
    key = f"chart_{ticker.upper()}_{period}_{interval}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    try:
        tk = yf.Ticker(ticker.upper())
        df = tk.history(period=period, interval=interval)
        if df.empty:
            return None
        df.index = pd.to_datetime(df.index)
        _cache_set(key, df)
        return df
    except Exception:
        return None


PERIOD_MAP = {
    "1D":  ("1d",  "5m"),
    "5D":  ("5d",  "30m"),
    "1M":  ("1mo", "1d"),
    "3M":  ("3mo", "1d"),
    "6M":  ("6mo", "1d"),
    "1Y":  ("1y",  "1d"),
}


def get_chart_data_for_timeframe(ticker: str, timeframe: str) -> Optional[pd.DataFrame]:
    period, interval = PERIOD_MAP.get(timeframe, ("1mo", "1d"))
    return get_chart_data(ticker, period, interval)


def get_multiple_quotes(tickers: list) -> Dict[str, Optional[Dict]]:
    """Fetch quotes for multiple tickers (parallel)."""
    results = {}
    threads = []

    def _fetch(t):
        results[t] = get_quote(t)

    for ticker in tickers:
        th = threading.Thread(target=_fetch, args=(ticker,), daemon=True)
        threads.append(th)
        th.start()

    for th in threads:
        th.join(timeout=10)

    return results


def search_ticker(query: str) -> list:
    """Return a list of matching ticker suggestions."""
    COMMON = [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "BRK-B",
        "JPM", "V", "UNH", "JNJ", "XOM", "WMT", "PG", "MA", "HD", "CVX",
        "MRK", "ABBV", "LLY", "PEP", "KO", "AVGO", "COST", "MCD", "TMO",
        "ACN", "NEE", "DHR", "TXN", "UPS", "PM", "MS", "GS", "BA", "CAT",
        "AMD", "INTC", "QCOM", "IBM", "ORCL", "CRM", "ADBE", "NFLX", "PYPL",
        "SQ", "SHOP", "ZM", "UBER", "LYFT", "SNAP", "TWTR", "PINS", "RBLX",
        "SPY", "QQQ", "DIA", "IWM", "GLD", "SLV", "TLT", "VNQ", "EEM",
        "BTC-USD", "ETH-USD", "SOL-USD", "ADA-USD",
    ]
    q = query.upper().strip()
    if not q:
        return COMMON[:20]
    return [t for t in COMMON if q in t][:10]


def format_market_cap(mc: Optional[int]) -> str:
    if not mc:
        return "N/A"
    if mc >= 1e12:
        return f"${mc/1e12:.2f}T"
    if mc >= 1e9:
        return f"${mc/1e9:.2f}B"
    if mc >= 1e6:
        return f"${mc/1e6:.2f}M"
    return f"${mc:,.0f}"


def format_volume(vol: Optional[int]) -> str:
    if not vol:
        return "N/A"
    if vol >= 1e9:
        return f"{vol/1e9:.2f}B"
    if vol >= 1e6:
        return f"{vol/1e6:.2f}M"
    if vol >= 1e3:
        return f"{vol/1e3:.1f}K"
    return str(vol)

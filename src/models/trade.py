"""
Trade history model with local JSON persistence.
"""

import json
import os
from datetime import datetime
from typing import List, Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")
WATCHLIST_FILE = os.path.join(DATA_DIR, "watchlist.json")


class Trade:
    def __init__(
        self,
        ticker: str,
        side: str,
        shares: float,
        price: float,
        timestamp: Optional[str] = None,
    ):
        self.ticker = ticker.upper()
        self.side = side.upper()  # BUY or SELL
        self.shares = shares
        self.price = price
        self.total = shares * price
        self.timestamp = timestamp or datetime.now().isoformat()

    def to_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "side": self.side,
            "shares": self.shares,
            "price": self.price,
            "total": self.total,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Trade":
        t = cls(d["ticker"], d["side"], d["shares"], d["price"], d.get("timestamp"))
        t.total = d.get("total", t.shares * t.price)
        return t

    @property
    def formatted_time(self) -> str:
        try:
            dt = datetime.fromisoformat(self.timestamp)
            return dt.strftime("%m/%d/%Y %H:%M:%S")
        except Exception:
            return self.timestamp


class TradeHistory:
    def __init__(self):
        self._trades: List[Trade] = []
        self._ensure_data_dir()
        self._load()

    def _ensure_data_dir(self):
        os.makedirs(DATA_DIR, exist_ok=True)

    def _load(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f:
                    data = json.load(f)
                self._trades = [Trade.from_dict(d) for d in data]
            except (json.JSONDecodeError, KeyError):
                self._trades = []
        else:
            self._trades = []

    def save(self):
        self._ensure_data_dir()
        with open(HISTORY_FILE, "w") as f:
            json.dump([t.to_dict() for t in self._trades], f, indent=2)

    def add(self, trade: Trade):
        self._trades.insert(0, trade)
        self.save()

    @property
    def trades(self) -> List[Trade]:
        return list(self._trades)

    def clear(self):
        self._trades = []
        self.save()


class Watchlist:
    DEFAULT = ["AAPL", "MSFT", "NVDA", "TSLA", "GOOGL", "AMZN", "META", "SPY"]

    def __init__(self):
        self._tickers: List[str] = []
        self._ensure_data_dir()
        self._load()

    def _ensure_data_dir(self):
        os.makedirs(DATA_DIR, exist_ok=True)

    def _load(self):
        if os.path.exists(WATCHLIST_FILE):
            try:
                with open(WATCHLIST_FILE, "r") as f:
                    self._tickers = json.load(f)
            except (json.JSONDecodeError, ValueError):
                self._tickers = list(self.DEFAULT)
        else:
            self._tickers = list(self.DEFAULT)

    def save(self):
        self._ensure_data_dir()
        with open(WATCHLIST_FILE, "w") as f:
            json.dump(self._tickers, f)

    @property
    def tickers(self) -> List[str]:
        return list(self._tickers)

    def add(self, ticker: str) -> bool:
        t = ticker.upper().strip()
        if t and t not in self._tickers:
            self._tickers.append(t)
            self.save()
            return True
        return False

    def remove(self, ticker: str) -> bool:
        t = ticker.upper().strip()
        if t in self._tickers:
            self._tickers.remove(t)
            self.save()
            return True
        return False

    def contains(self, ticker: str) -> bool:
        return ticker.upper().strip() in self._tickers

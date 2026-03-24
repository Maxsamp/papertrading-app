"""
Portfolio model: cash, holdings, P&L tracking, persistence.
"""

import json
import os
from datetime import datetime
from typing import Dict, Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
PORTFOLIO_FILE = os.path.join(DATA_DIR, "portfolio.json")

DEFAULT_STARTING_CASH = 100_000.0


class Holding:
    def __init__(self, ticker: str, shares: float = 0, avg_cost: float = 0.0):
        self.ticker = ticker
        self.shares = shares
        self.avg_cost = avg_cost

    @property
    def cost_basis(self) -> float:
        return self.shares * self.avg_cost

    def market_value(self, current_price: float) -> float:
        return self.shares * current_price

    def unrealized_pnl(self, current_price: float) -> float:
        return (current_price - self.avg_cost) * self.shares

    def unrealized_pct(self, current_price: float) -> float:
        if self.avg_cost == 0:
            return 0.0
        return (current_price - self.avg_cost) / self.avg_cost * 100

    def to_dict(self) -> dict:
        return {"ticker": self.ticker, "shares": self.shares, "avg_cost": self.avg_cost}

    @classmethod
    def from_dict(cls, d: dict) -> "Holding":
        return cls(d["ticker"], d["shares"], d["avg_cost"])


class Portfolio:
    def __init__(self):
        self.cash: float = DEFAULT_STARTING_CASH
        self.starting_cash: float = DEFAULT_STARTING_CASH
        self.holdings: Dict[str, Holding] = {}
        self.realized_pnl: float = 0.0
        self._load()

    def _ensure_data_dir(self):
        os.makedirs(DATA_DIR, exist_ok=True)

    def _load(self):
        self._ensure_data_dir()
        if os.path.exists(PORTFOLIO_FILE):
            try:
                with open(PORTFOLIO_FILE, "r") as f:
                    data = json.load(f)
                self.cash = data.get("cash", DEFAULT_STARTING_CASH)
                self.starting_cash = data.get("starting_cash", DEFAULT_STARTING_CASH)
                self.realized_pnl = data.get("realized_pnl", 0.0)
                for h in data.get("holdings", []):
                    holding = Holding.from_dict(h)
                    if holding.shares > 0:
                        self.holdings[holding.ticker] = holding
            except (json.JSONDecodeError, KeyError):
                self._reset_to_default()
        else:
            self._reset_to_default()

    def _reset_to_default(self):
        self.cash = self.starting_cash
        self.holdings = {}
        self.realized_pnl = 0.0

    def save(self):
        self._ensure_data_dir()
        data = {
            "cash": self.cash,
            "starting_cash": self.starting_cash,
            "realized_pnl": self.realized_pnl,
            "holdings": [h.to_dict() for h in self.holdings.values() if h.shares > 0],
            "last_updated": datetime.now().isoformat(),
        }
        with open(PORTFOLIO_FILE, "w") as f:
            json.dump(data, f, indent=2)

    def get_holding(self, ticker: str) -> Optional[Holding]:
        return self.holdings.get(ticker.upper())

    def shares_owned(self, ticker: str) -> float:
        h = self.holdings.get(ticker.upper())
        return h.shares if h else 0.0

    def buy(self, ticker: str, shares: float, price: float) -> tuple[bool, str]:
        ticker = ticker.upper()
        total_cost = shares * price
        if total_cost > self.cash:
            return False, f"Insufficient funds. Need ${total_cost:,.2f}, have ${self.cash:,.2f}"
        if shares <= 0:
            return False, "Shares must be positive"

        self.cash -= total_cost

        if ticker in self.holdings:
            h = self.holdings[ticker]
            total_shares = h.shares + shares
            h.avg_cost = (h.shares * h.avg_cost + shares * price) / total_shares
            h.shares = total_shares
        else:
            self.holdings[ticker] = Holding(ticker, shares, price)

        self.save()
        return True, f"Bought {shares} shares of {ticker} at ${price:,.4f}"

    def sell(self, ticker: str, shares: float, price: float) -> tuple[bool, str]:
        ticker = ticker.upper()
        h = self.holdings.get(ticker)
        if not h or h.shares < shares:
            owned = h.shares if h else 0
            return False, f"Insufficient shares. Own {owned}, trying to sell {shares}"
        if shares <= 0:
            return False, "Shares must be positive"

        realized = (price - h.avg_cost) * shares
        self.realized_pnl += realized
        self.cash += shares * price

        h.shares -= shares
        if h.shares < 0.0001:
            del self.holdings[ticker]

        self.save()
        return True, f"Sold {shares} shares of {ticker} at ${price:,.4f}"

    def total_invested(self, prices: Dict[str, float]) -> float:
        return sum(h.market_value(prices.get(h.ticker, h.avg_cost)) for h in self.holdings.values())

    def total_value(self, prices: Dict[str, float]) -> float:
        return self.cash + self.total_invested(prices)

    def total_pnl(self, prices: Dict[str, float]) -> float:
        unrealized = sum(h.unrealized_pnl(prices.get(h.ticker, h.avg_cost)) for h in self.holdings.values())
        return unrealized + self.realized_pnl

    def total_pnl_pct(self, prices: Dict[str, float]) -> float:
        if self.starting_cash == 0:
            return 0.0
        return (self.total_pnl(prices) / self.starting_cash) * 100

    def reset(self, new_starting_cash: Optional[float] = None):
        if new_starting_cash is not None:
            self.starting_cash = new_starting_cash
        self.cash = self.starting_cash
        self.holdings = {}
        self.realized_pnl = 0.0
        self.save()

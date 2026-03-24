"""
Dashboard page — overview with movers and portfolio summary.
"""

import tkinter as tk
from tkinter import ttk
import threading
from src.utils.theme import Theme
from src.utils.market_data import get_multiple_quotes, format_market_cap, format_volume
from src.ui.widgets import Card, StatCard, StyledTable, SeparatorH


MOVER_TICKERS = ["AAPL", "MSFT", "NVDA", "TSLA", "GOOGL", "AMZN", "META", "SPY", "AMD", "NFLX"]


class DashboardPage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._app = app
        self._C = C
        self._quotes = {}
        self._build()
        self.after(100, self._refresh_movers)

    def _build(self):
        C = self._C

        # Title row
        title_row = tk.Frame(self, bg=C["bg_primary"], pady=16)
        title_row.pack(fill="x", padx=24)

        tk.Label(
            title_row, text="Dashboard",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 18, "bold"),
        ).pack(side="left")

        self._last_updated = tk.Label(
            title_row, text="",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 9),
        )
        self._last_updated.pack(side="right")

        # Portfolio stat cards
        stats_row = tk.Frame(self, bg=C["bg_primary"])
        stats_row.pack(fill="x", padx=24, pady=(0, 16))

        self._stat_total = StatCard(stats_row, "Total Value")
        self._stat_cash = StatCard(stats_row, "Cash Available")
        self._stat_invested = StatCard(stats_row, "Invested")
        self._stat_pnl = StatCard(stats_row, "Total P&L")
        self._stat_pnl_pct = StatCard(stats_row, "Return")

        for card in [self._stat_total, self._stat_cash, self._stat_invested,
                     self._stat_pnl, self._stat_pnl_pct]:
            card.pack(side="left", padx=(0, 8), pady=4, ipadx=4, ipady=4)

        SeparatorH(self).pack(fill="x", padx=24, pady=4)

        # Main content: movers + allocations
        content = tk.Frame(self, bg=C["bg_primary"])
        content.pack(fill="both", expand=True, padx=24, pady=8)

        # Left: movers table
        left = tk.Frame(content, bg=C["bg_card"])
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        tk.Label(
            left, text="Market Movers",
            bg=C["bg_card"], fg=C["text_primary"],
            font=(C["font_family"], 12, "bold"),
            pady=10, padx=12,
        ).pack(anchor="w")

        SeparatorH(left).pack(fill="x", padx=0)

        cols = [
            {"id": "ticker",  "text": "Ticker",   "width": 70,  "anchor": "w"},
            {"id": "price",   "text": "Price",    "width": 80,  "anchor": "e"},
            {"id": "change",  "text": "Change",   "width": 70,  "anchor": "e"},
            {"id": "pct",     "text": "%",        "width": 70,  "anchor": "e"},
            {"id": "volume",  "text": "Volume",   "width": 80,  "anchor": "e"},
            {"id": "mktcap",  "text": "Mkt Cap",  "width": 90,  "anchor": "e"},
        ]
        self._movers_table = StyledTable(left, cols)
        self._movers_table.pack(fill="both", expand=True, padx=8, pady=8)
        self._movers_table.bind_select(self._on_mover_select)

        # Right: portfolio holdings
        right = tk.Frame(content, bg=C["bg_card"])
        right.pack(side="left", fill="both", expand=False, padx=(8, 0))
        right.config(width=300)
        right.pack_propagate(False)

        tk.Label(
            right, text="Holdings",
            bg=C["bg_card"], fg=C["text_primary"],
            font=(C["font_family"], 12, "bold"),
            pady=10, padx=12,
        ).pack(anchor="w")

        SeparatorH(right).pack(fill="x")

        hold_cols = [
            {"id": "ticker", "text": "Ticker", "width": 60,  "anchor": "w"},
            {"id": "shares", "text": "Shares", "width": 60,  "anchor": "e"},
            {"id": "pnl",    "text": "P&L",    "width": 80,  "anchor": "e"},
            {"id": "pct",    "text": "%",       "width": 60,  "anchor": "e"},
        ]
        self._holdings_table = StyledTable(right, hold_cols)
        self._holdings_table.pack(fill="both", expand=True, padx=8, pady=8)

        # Status label at bottom
        self._status = tk.Label(
            self, text="",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 8),
        )
        self._status.pack(pady=4)

    def _refresh_movers(self):
        self._status.config(text="Fetching market data...")
        threading.Thread(target=self._fetch_movers, daemon=True).start()

    def _fetch_movers(self):
        quotes = get_multiple_quotes(MOVER_TICKERS)
        self.after(0, lambda: self._update_movers(quotes))

    def _update_movers(self, quotes: dict):
        C = self._C
        self._quotes = quotes
        self._movers_table.clear()

        rows = []
        for ticker, q in quotes.items():
            if q:
                rows.append((ticker, q))

        # Sort by abs pct change
        rows.sort(key=lambda x: abs(x[1].get("pct_change", 0)), reverse=True)

        for i, (ticker, q) in enumerate(rows):
            price = q.get("price", 0)
            change = q.get("change", 0)
            pct = q.get("pct_change", 0)
            vol = q.get("volume", 0)
            mc = q.get("market_cap", 0)
            sign = "+" if change >= 0 else ""
            tag = "bull" if change >= 0 else "bear"

            self._movers_table.add_row(
                [
                    ticker,
                    f"${price:,.2f}",
                    f"{sign}{change:+.2f}",
                    f"{sign}{pct:.2f}%",
                    format_volume(vol),
                    format_market_cap(mc),
                ],
                tags=(tag,),
                row_index=i,
            )

        from datetime import datetime
        self._last_updated.config(text=f"Updated {datetime.now().strftime('%H:%M:%S')}")
        self._status.config(text="")
        self._update_portfolio_stats()

    def _update_portfolio_stats(self):
        C = self._C
        portfolio = self._app.portfolio

        # Gather current prices
        prices = {}
        for ticker in portfolio.holdings:
            q = self._quotes.get(ticker)
            if q:
                prices[ticker] = q.get("price", 0)

        total = portfolio.total_value(prices)
        invested = portfolio.total_invested(prices)
        pnl = portfolio.total_pnl(prices)
        pnl_pct = portfolio.total_pnl_pct(prices)

        pnl_color = C["bull"] if pnl >= 0 else C["bear"]
        sign = "+" if pnl >= 0 else ""

        self._stat_total.update_value(f"${total:,.2f}")
        self._stat_cash.update_value(f"${portfolio.cash:,.2f}")
        self._stat_invested.update_value(f"${invested:,.2f}")
        self._stat_pnl.update_value(f"{sign}${abs(pnl):,.2f}", pnl_color)
        self._stat_pnl_pct.update_value(f"{sign}{pnl_pct:.2f}%", pnl_color)

        # Update holdings table
        self._holdings_table.clear()
        for i, (ticker, h) in enumerate(portfolio.holdings.items()):
            q = self._quotes.get(ticker)
            price = q.get("price", h.avg_cost) if q else h.avg_cost
            upnl = h.unrealized_pnl(price)
            upct = h.unrealized_pct(price)
            sign2 = "+" if upnl >= 0 else ""
            tag = "bull" if upnl >= 0 else "bear"
            self._holdings_table.add_row(
                [ticker, f"{h.shares:.4g}", f"{sign2}${abs(upnl):.2f}", f"{sign2}{upct:.2f}%"],
                tags=(tag,),
                row_index=i,
            )

    def _on_mover_select(self, event):
        vals = self._movers_table.selected_values()
        if vals:
            ticker = str(vals[0])
            self._app.navigate_to_ticker(ticker)

    def on_show(self):
        """Called when this page becomes visible."""
        self._refresh_movers()

"""
Portfolio page — holdings table, allocation chart, P&L summary.
"""

import tkinter as tk
from tkinter import ttk
import threading
import math
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from src.utils.theme import Theme
from src.utils.market_data import get_multiple_quotes
from src.ui.widgets import StyledTable, SeparatorH, StatCard


class PortfolioPage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._app = app
        self._C = C
        self._quotes = {}
        self._build()

    def _build(self):
        C = self._C

        # Header
        header = tk.Frame(self, bg=C["bg_primary"], pady=14)
        header.pack(fill="x", padx=24)

        tk.Label(
            header, text="Portfolio",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 18, "bold"),
        ).pack(side="left")

        refresh_btn = tk.Label(
            header, text="⟳  Refresh",
            bg=C["btn_neutral"], fg=C["text_secondary"],
            font=(C["font_family"], 9), padx=10, pady=5, cursor="hand2",
        )
        refresh_btn.pack(side="right")
        refresh_btn.bind("<Button-1>", lambda e: self.on_show())

        # Summary cards
        stats_row = tk.Frame(self, bg=C["bg_primary"])
        stats_row.pack(fill="x", padx=24, pady=(0, 12))

        self._stat_total = StatCard(stats_row, "Portfolio Value")
        self._stat_cash = StatCard(stats_row, "Cash")
        self._stat_invested = StatCard(stats_row, "Invested")
        self._stat_unrealized = StatCard(stats_row, "Unrealized P&L")
        self._stat_realized = StatCard(stats_row, "Realized P&L")
        self._stat_total_return = StatCard(stats_row, "Total Return")

        for c in [self._stat_total, self._stat_cash, self._stat_invested,
                   self._stat_unrealized, self._stat_realized, self._stat_total_return]:
            c.pack(side="left", padx=(0, 6), ipadx=4, ipady=4)

        SeparatorH(self).pack(fill="x", padx=24, pady=4)

        # Main content
        content = tk.Frame(self, bg=C["bg_primary"])
        content.pack(fill="both", expand=True, padx=24, pady=8)

        # Holdings table
        left = tk.Frame(content, bg=C["bg_card"])
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        tk.Label(
            left, text="Holdings",
            bg=C["bg_card"], fg=C["text_primary"],
            font=(C["font_family"], 12, "bold"),
            pady=10, padx=12,
        ).pack(anchor="w")

        SeparatorH(left).pack(fill="x")

        cols = [
            {"id": "ticker",   "text": "Ticker",      "width": 80,  "anchor": "w"},
            {"id": "shares",   "text": "Shares",      "width": 80,  "anchor": "e"},
            {"id": "avg_cost", "text": "Avg Cost",    "width": 90,  "anchor": "e"},
            {"id": "cur_price","text": "Price",       "width": 90,  "anchor": "e"},
            {"id": "mkt_val",  "text": "Mkt Value",   "width": 100, "anchor": "e"},
            {"id": "pnl",      "text": "Unr. P&L",   "width": 100, "anchor": "e"},
            {"id": "pct",      "text": "Return %",   "width": 85,  "anchor": "e"},
            {"id": "alloc",    "text": "Allocation",  "width": 80,  "anchor": "e"},
        ]
        self._table = StyledTable(left, cols)
        self._table.pack(fill="both", expand=True, padx=8, pady=8)
        self._table.bind_select(self._on_row_select)

        # Right: Pie chart
        right = tk.Frame(content, bg=C["bg_card"], width=280)
        right.pack(side="left", fill="y", padx=(8, 0))
        right.pack_propagate(False)

        tk.Label(
            right, text="Allocation",
            bg=C["bg_card"], fg=C["text_primary"],
            font=(C["font_family"], 12, "bold"),
            pady=10, padx=12,
        ).pack(anchor="w")

        SeparatorH(right).pack(fill="x")

        self._pie_frame = tk.Frame(right, bg=C["bg_card"])
        self._pie_frame.pack(fill="both", expand=True)

        self._pie_canvas = None
        self._no_holdings_lbl = tk.Label(
            self._pie_frame,
            text="No holdings yet.\nBuy stocks to see\nyour allocation.",
            bg=C["bg_card"], fg=C["text_muted"],
            font=(C["font_family"], 10), justify="center",
        )
        self._no_holdings_lbl.pack(expand=True)

        # Status
        self._status = tk.Label(
            self, text="",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 8),
        )
        self._status.pack(pady=4)

    def _on_row_select(self, event):
        vals = self._table.selected_values()
        if vals:
            ticker = str(vals[0])
            self._app.navigate_to_ticker(ticker)

    def on_show(self):
        portfolio = self._app.portfolio
        if not portfolio.holdings:
            self._table.clear()
            self._update_stats({})
            self._update_pie({})
            return

        tickers = list(portfolio.holdings.keys())
        self._status.config(text="Fetching prices...")
        threading.Thread(target=self._fetch_prices, args=(tickers,), daemon=True).start()

    def _fetch_prices(self, tickers: list):
        quotes = get_multiple_quotes(tickers)
        self.after(0, lambda: self._update_table(quotes))

    def _update_table(self, quotes: dict):
        C = self._C
        self._quotes = quotes
        portfolio = self._app.portfolio
        self._table.clear()

        prices = {}
        rows = []

        for ticker, h in portfolio.holdings.items():
            q = quotes.get(ticker)
            price = q.get("price", h.avg_cost) if q else h.avg_cost
            prices[ticker] = price
            mkt_val = h.market_value(price)
            pnl = h.unrealized_pnl(price)
            pct = h.unrealized_pct(price)
            rows.append((ticker, h.shares, h.avg_cost, price, mkt_val, pnl, pct))

        total_invested = sum(r[4] for r in rows)

        for i, (ticker, shares, avg, price, mkt_val, pnl, pct) in enumerate(rows):
            alloc = (mkt_val / total_invested * 100) if total_invested else 0
            sign = "+" if pnl >= 0 else ""
            tag = "bull" if pnl >= 0 else "bear"
            self._table.add_row(
                [
                    ticker,
                    f"{shares:.4g}",
                    f"${avg:,.4f}",
                    f"${price:,.4f}",
                    f"${mkt_val:,.2f}",
                    f"{sign}${abs(pnl):,.2f}",
                    f"{sign}{pct:.2f}%",
                    f"{alloc:.1f}%",
                ],
                tags=(tag,),
                row_index=i,
            )

        self._update_stats(prices)
        self._update_pie(prices)
        self._status.config(text="")

    def _update_stats(self, prices: dict):
        C = self._C
        portfolio = self._app.portfolio

        total = portfolio.total_value(prices)
        invested = portfolio.total_invested(prices)
        unrealized = sum(
            h.unrealized_pnl(prices.get(t, h.avg_cost))
            for t, h in portfolio.holdings.items()
        )
        realized = portfolio.realized_pnl
        total_pnl = unrealized + realized
        total_pct = (total_pnl / portfolio.starting_cash * 100) if portfolio.starting_cash else 0

        def _sign_color(v):
            return C["bull"] if v >= 0 else C["bear"]

        def _fmt(v):
            s = "+" if v >= 0 else ""
            return f"{s}${abs(v):,.2f}"

        self._stat_total.update_value(f"${total:,.2f}")
        self._stat_cash.update_value(f"${portfolio.cash:,.2f}")
        self._stat_invested.update_value(f"${invested:,.2f}")
        self._stat_unrealized.update_value(_fmt(unrealized), _sign_color(unrealized))
        self._stat_realized.update_value(_fmt(realized), _sign_color(realized))
        self._stat_total_return.update_value(
            f"{'+'if total_pct>=0 else ''}{total_pct:.2f}%",
            _sign_color(total_pct)
        )

        self._app.update_topbar()

    def _update_pie(self, prices: dict):
        C = self._C
        portfolio = self._app.portfolio

        if self._pie_canvas:
            try:
                self._pie_canvas.get_tk_widget().destroy()
            except Exception:
                pass
            self._pie_canvas = None

        holdings = portfolio.holdings
        if not holdings:
            self._no_holdings_lbl.pack(expand=True)
            return

        self._no_holdings_lbl.pack_forget()

        labels = []
        sizes = []

        total_val = sum(
            h.market_value(prices.get(t, h.avg_cost))
            for t, h in holdings.items()
        )
        cash_val = portfolio.cash
        grand_total = total_val + cash_val

        for ticker, h in holdings.items():
            val = h.market_value(prices.get(ticker, h.avg_cost))
            labels.append(ticker)
            sizes.append(val / grand_total * 100 if grand_total else 0)

        labels.append("CASH")
        sizes.append(cash_val / grand_total * 100 if grand_total else 100)

        COLORS = [
            "#4E9AF1", "#00C896", "#8B5CF6", "#FF4D6A", "#F59E0B",
            "#06B6D4", "#10B981", "#F97316", "#EC4899", "#84CC16",
        ]

        bg = C["bg_card"]
        fig = Figure(figsize=(3, 3), dpi=90, facecolor=bg)
        ax = fig.add_subplot(111)
        ax.set_facecolor(bg)

        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            colors=COLORS[:len(sizes)],
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops=dict(width=0.6, edgecolor=bg, linewidth=2),
            textprops=dict(color=C["text_secondary"], fontsize=7),
        )
        for at in autotexts:
            at.set_color(C["text_primary"])
            at.set_fontsize(7)

        fig.tight_layout(pad=0.5)

        canvas = FigureCanvasTkAgg(fig, master=self._pie_frame)
        canvas.draw()
        w = canvas.get_tk_widget()
        w.config(bg=bg, highlightthickness=0)
        w.pack(fill="both", expand=True)
        self._pie_canvas = canvas

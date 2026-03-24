"""
Trade page — order entry panel with chart.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
from src.utils.theme import Theme
from src.utils.market_data import get_quote, format_volume
from src.ui.chart import ChartPanel
from src.ui.widgets import SeparatorH
from src.models.portfolio import Portfolio
from src.models.trade import Trade, TradeHistory


class TradePage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._app = app
        self._C = C
        self._current_quote = None
        self._ticker = None
        self._build()

    def _build(self):
        C = self._C

        # Header
        header = tk.Frame(self, bg=C["bg_primary"], pady=12)
        header.pack(fill="x", padx=24)

        tk.Label(
            header, text="Trade",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 18, "bold"),
        ).pack(side="left")

        # Search in header
        search_border = tk.Frame(header, bg=C["border"], pady=1, padx=1)
        search_border.pack(side="right")
        self._search_var = tk.StringVar()
        search_entry = tk.Entry(
            search_border, textvariable=self._search_var,
            bg=C["bg_input"], fg=C["text_primary"],
            insertbackground=C["text_primary"],
            relief="flat", font=(C["font_family"], 11), width=18,
        )
        search_entry.pack(ipady=7, padx=10)
        search_entry.insert(0, "Ticker symbol")
        search_entry.config(fg=C["text_muted"])
        search_entry.bind("<FocusIn>", lambda e: self._clear_hint(search_entry))
        search_entry.bind("<Return>", lambda e: self._load_ticker(self._search_var.get()))

        # Main area
        content = tk.Frame(self, bg=C["bg_primary"])
        content.pack(fill="both", expand=True, padx=24, pady=4)

        # Order entry panel (right side)
        right = tk.Frame(content, bg=C["bg_card"], width=280)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)

        self._order_panel = OrderPanel(right, self._app)
        self._order_panel.pack(fill="both", expand=True)

        # Chart + quote (left side)
        left = tk.Frame(content, bg=C["bg_primary"])
        left.pack(side="left", fill="both", expand=True)

        # Quick stats row
        stats_row = tk.Frame(left, bg=C["bg_card"], pady=10)
        stats_row.pack(fill="x", pady=(0, 8))

        self._ticker_lbl = tk.Label(stats_row, text="--",
                                     bg=C["bg_card"], fg=C["text_primary"],
                                     font=(C["font_family"], 18, "bold"))
        self._ticker_lbl.pack(side="left", padx=16)

        self._price_lbl = tk.Label(stats_row, text="",
                                    bg=C["bg_card"], fg=C["text_primary"],
                                    font=(C["font_family"], 16, "bold"))
        self._price_lbl.pack(side="left", padx=8)

        self._change_lbl = tk.Label(stats_row, text="",
                                     bg=C["bg_card"], fg=C["text_secondary"],
                                     font=(C["font_family"], 11))
        self._change_lbl.pack(side="left")

        # Stats
        self._stat_frame = tk.Frame(stats_row, bg=C["bg_card"])
        self._stat_frame.pack(side="right", padx=16)

        self._stat_labels = {}
        for key in ["Open", "High", "Low", "Volume", "Owned"]:
            f = tk.Frame(self._stat_frame, bg=C["bg_card"])
            f.pack(side="left", padx=10)
            tk.Label(f, text=key, bg=C["bg_card"], fg=C["text_muted"],
                     font=(C["font_family"], 8)).pack()
            lbl = tk.Label(f, text="--", bg=C["bg_card"], fg=C["text_primary"],
                           font=(C["font_family"], 9, "bold"))
            lbl.pack()
            self._stat_labels[key] = lbl

        # Chart
        self._chart = ChartPanel(left)
        self._chart.pack(fill="both", expand=True)

    def _clear_hint(self, entry):
        if entry.get() in ("Ticker symbol", ""):
            entry.delete(0, "end")
            entry.config(fg=self._C["text_primary"])

    def load_ticker(self, ticker: str):
        """Load a specific ticker into the trade page."""
        self._ticker = ticker.upper()
        self._search_var.set(self._ticker)
        self._chart.load_chart(self._ticker)
        threading.Thread(target=self._fetch_quote, args=(self._ticker,), daemon=True).start()

    def _load_ticker(self, ticker: str):
        if not ticker or ticker == "Ticker symbol":
            return
        self.load_ticker(ticker.strip().upper())

    def _fetch_quote(self, ticker: str):
        q = get_quote(ticker)
        self.after(0, lambda: self._update_quote(ticker, q))

    def _update_quote(self, ticker: str, q: dict):
        C = self._C
        self._current_quote = q
        if not q:
            self._ticker_lbl.config(text=ticker)
            self._price_lbl.config(text="No data")
            return

        self._chart.set_quote(q)
        price = q.get("price", 0)
        change = q.get("change", 0)
        pct = q.get("pct_change", 0)
        color = C["bull"] if change >= 0 else C["bear"]
        sign = "+" if change >= 0 else ""

        self._ticker_lbl.config(text=ticker)
        self._price_lbl.config(text=f"${price:,.4f}", fg=color)
        self._change_lbl.config(
            text=f"{sign}{change:+.4f}  ({sign}{pct:.2f}%)",
            fg=color
        )

        self._stat_labels["Open"].config(text=f"${q.get('open', 0):,.2f}")
        self._stat_labels["High"].config(text=f"${q.get('high', 0):,.2f}")
        self._stat_labels["Low"].config(text=f"${q.get('low', 0):,.2f}")
        self._stat_labels["Volume"].config(text=format_volume(q.get("volume")))
        owned = self._app.portfolio.shares_owned(ticker)
        self._stat_labels["Owned"].config(text=f"{owned:.4g} sh")

        # Pass quote to order panel
        self._order_panel.set_quote(ticker, q)

    def on_show(self):
        pass


class OrderPanel(tk.Frame):
    """Buy/sell order entry panel."""

    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_card"], **kwargs)
        self._app = app
        self._C = C
        self._quote = None
        self._ticker = None
        self._side = tk.StringVar(value="BUY")
        self._build()

    def _build(self):
        C = self._C

        tk.Label(
            self, text="Place Order",
            bg=C["bg_card"], fg=C["text_primary"],
            font=(C["font_family"], 12, "bold"),
            pady=10, padx=14,
        ).pack(anchor="w")

        SeparatorH(self).pack(fill="x")

        inner = tk.Frame(self, bg=C["bg_card"], padx=14, pady=10)
        inner.pack(fill="both", expand=True)

        # Buy / Sell toggle
        toggle = tk.Frame(inner, bg=C["bg_input"])
        toggle.pack(fill="x", pady=(0, 16))

        self._buy_btn = tk.Label(
            toggle, text="BUY",
            bg=C["btn_buy"], fg="white",
            font=(C["font_family"], 10, "bold"),
            pady=8, cursor="hand2",
        )
        self._buy_btn.pack(side="left", fill="x", expand=True)
        self._buy_btn.bind("<Button-1>", lambda e: self._set_side("BUY"))

        self._sell_btn = tk.Label(
            toggle, text="SELL",
            bg=C["bg_input"], fg=C["text_secondary"],
            font=(C["font_family"], 10, "bold"),
            pady=8, cursor="hand2",
        )
        self._sell_btn.pack(side="left", fill="x", expand=True)
        self._sell_btn.bind("<Button-1>", lambda e: self._set_side("SELL"))

        # Order type row
        tk.Label(inner, text="ORDER TYPE", bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8, "bold")).pack(anchor="w", pady=(8, 2))
        order_type = tk.Frame(inner, bg=C["bg_input"])
        order_type.pack(fill="x", pady=(0, 12))
        tk.Label(order_type, text="Market Order", bg=C["bg_input"], fg=C["text_primary"],
                 font=(C["font_family"], 10), pady=6, padx=10).pack(anchor="w")

        # Ticker display
        ticker_row = tk.Frame(inner, bg=C["bg_card"])
        ticker_row.pack(fill="x", pady=(0, 4))
        tk.Label(ticker_row, text="SYMBOL", bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8, "bold")).pack(side="left")
        self._ticker_display = tk.Label(ticker_row, text="--",
                                         bg=C["bg_card"], fg=C["text_primary"],
                                         font=(C["font_family"], 10, "bold"))
        self._ticker_display.pack(side="right")

        # Market price
        price_row = tk.Frame(inner, bg=C["bg_card"])
        price_row.pack(fill="x", pady=(0, 12))
        tk.Label(price_row, text="MARKET PRICE", bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8, "bold")).pack(side="left")
        self._market_price_lbl = tk.Label(price_row, text="--",
                                           bg=C["bg_card"], fg=C["text_primary"],
                                           font=(C["font_family"], 10, "bold"))
        self._market_price_lbl.pack(side="right")

        SeparatorH(inner).pack(fill="x", pady=8)

        # Quantity input
        tk.Label(inner, text="SHARES / QUANTITY", bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8, "bold")).pack(anchor="w", pady=(0, 4))
        qty_border = tk.Frame(inner, bg=C["border"], pady=1, padx=1)
        qty_border.pack(fill="x", pady=(0, 4))
        self._qty_var = tk.StringVar(value="1")
        qty_entry = tk.Entry(
            qty_border, textvariable=self._qty_var,
            bg=C["bg_input"], fg=C["text_primary"],
            insertbackground=C["text_primary"],
            relief="flat", font=(C["font_family"], 12), justify="center",
        )
        qty_entry.pack(fill="x", ipady=9, padx=8)
        qty_entry.bind("<KeyRelease>", self._update_total)

        # Quick qty buttons
        qty_btns = tk.Frame(inner, bg=C["bg_card"])
        qty_btns.pack(fill="x", pady=(2, 12))
        for val in ["1", "5", "10", "25", "100"]:
            b = tk.Label(qty_btns, text=val, bg=C["bg_input"], fg=C["text_secondary"],
                         font=(C["font_family"], 8), padx=8, pady=3, cursor="hand2")
            b.pack(side="left", padx=2)
            b.bind("<Button-1>", lambda e, v=val: self._set_qty(v))
            b.bind("<Enter>", lambda e, l=b: l.config(bg=C["bg_hover"], fg=C["text_primary"]))
            b.bind("<Leave>", lambda e, l=b: l.config(bg=C["bg_input"], fg=C["text_secondary"]))

        SeparatorH(inner).pack(fill="x", pady=8)

        # Estimated total
        total_row = tk.Frame(inner, bg=C["bg_card"])
        total_row.pack(fill="x", pady=(0, 4))
        tk.Label(total_row, text="EST. TOTAL", bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8, "bold")).pack(side="left")
        self._total_lbl = tk.Label(total_row, text="$0.00",
                                    bg=C["bg_card"], fg=C["text_primary"],
                                    font=(C["font_family"], 11, "bold"))
        self._total_lbl.pack(side="right")

        # Buying power / owned shares
        power_row = tk.Frame(inner, bg=C["bg_card"])
        power_row.pack(fill="x", pady=(0, 16))
        tk.Label(power_row, text="BUYING POWER", bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8, "bold")).pack(side="left")
        self._buying_power_lbl = tk.Label(power_row, text="$0.00",
                                           bg=C["bg_card"], fg=C["text_secondary"],
                                           font=(C["font_family"], 9))
        self._buying_power_lbl.pack(side="right")

        owned_row = tk.Frame(inner, bg=C["bg_card"])
        owned_row.pack(fill="x", pady=(0, 16))
        tk.Label(owned_row, text="SHARES OWNED", bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8, "bold")).pack(side="left")
        self._owned_lbl = tk.Label(owned_row, text="0",
                                    bg=C["bg_card"], fg=C["text_secondary"],
                                    font=(C["font_family"], 9))
        self._owned_lbl.pack(side="right")

        # Status message
        self._status_lbl = tk.Label(inner, text="", bg=C["bg_card"],
                                     fg=C["bear"], font=(C["font_family"], 8),
                                     wraplength=230, justify="center")
        self._status_lbl.pack(pady=(0, 8))

        # Submit button
        self._submit_btn_frame = tk.Frame(inner, bg=C["btn_buy"], cursor="hand2")
        self._submit_btn_frame.pack(fill="x")
        self._submit_btn_lbl = tk.Label(
            self._submit_btn_frame, text="BUY",
            bg=C["btn_buy"], fg="white",
            font=(C["font_family"], 12, "bold"), pady=11,
        )
        self._submit_btn_lbl.pack(fill="x")
        for w in [self._submit_btn_frame, self._submit_btn_lbl]:
            w.bind("<Button-1>", lambda e: self._submit_order())

        self._update_buying_power()

    def _set_side(self, side: str):
        C = self._C
        self._side.set(side)
        if side == "BUY":
            self._buy_btn.config(bg=C["btn_buy"], fg="white")
            self._sell_btn.config(bg=C["bg_input"], fg=C["text_secondary"])
            self._submit_btn_frame.config(bg=C["btn_buy"])
            self._submit_btn_lbl.config(bg=C["btn_buy"], text="BUY")
        else:
            self._sell_btn.config(bg=C["btn_sell"], fg="white")
            self._buy_btn.config(bg=C["bg_input"], fg=C["text_secondary"])
            self._submit_btn_frame.config(bg=C["btn_sell"])
            self._submit_btn_lbl.config(bg=C["btn_sell"], text="SELL")
        self._update_total()

    def _set_qty(self, val: str):
        self._qty_var.set(val)
        self._update_total()

    def _update_total(self, event=None):
        if not self._quote:
            return
        try:
            qty = float(self._qty_var.get())
            price = self._quote.get("price", 0)
            total = qty * price
            self._total_lbl.config(text=f"${total:,.2f}")
        except ValueError:
            self._total_lbl.config(text="Invalid qty")

    def _update_buying_power(self):
        cash = self._app.portfolio.cash
        self._buying_power_lbl.config(text=f"${cash:,.2f}")
        if self._ticker:
            owned = self._app.portfolio.shares_owned(self._ticker)
            self._owned_lbl.config(text=f"{owned:.4g}")

    def set_quote(self, ticker: str, q: dict):
        self._ticker = ticker
        self._quote = q
        price = q.get("price", 0) if q else 0
        self._ticker_display.config(text=ticker)
        self._market_price_lbl.config(text=f"${price:,.4f}")
        self._update_total()
        self._update_buying_power()
        self._status_lbl.config(text="")

    def _submit_order(self):
        C = self._C
        if not self._ticker or not self._quote:
            self._status_lbl.config(text="No stock selected", fg=C["bear"])
            return

        try:
            qty = float(self._qty_var.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            self._status_lbl.config(text="Invalid quantity", fg=C["bear"])
            return

        price = self._quote.get("price", 0)
        side = self._side.get()
        portfolio = self._app.portfolio

        if side == "BUY":
            ok, msg = portfolio.buy(self._ticker, qty, price)
        else:
            ok, msg = portfolio.sell(self._ticker, qty, price)

        if ok:
            trade = Trade(self._ticker, side, qty, price)
            self._app.trade_history.add(trade)
            self._status_lbl.config(
                text=f"✓ Order filled: {side} {qty} {self._ticker} @ ${price:,.4f}",
                fg=C["bull"]
            )
            self._update_buying_power()
            # Update topbar
            self._app.update_topbar()
        else:
            self._status_lbl.config(text=msg, fg=C["bear"])

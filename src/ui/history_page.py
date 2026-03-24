"""
Trade history page.
"""

import tkinter as tk
from src.utils.theme import Theme
from src.ui.widgets import StyledTable, SeparatorH


class HistoryPage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._app = app
        self._C = C
        self._build()

    def _build(self):
        C = self._C

        header = tk.Frame(self, bg=C["bg_primary"], pady=14)
        header.pack(fill="x", padx=24)

        tk.Label(
            header, text="Trade History",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 18, "bold"),
        ).pack(side="left")

        # Filter row
        filter_frame = tk.Frame(header, bg=C["bg_primary"])
        filter_frame.pack(side="right")

        self._filter_var = tk.StringVar(value="ALL")
        for val in ["ALL", "BUY", "SELL"]:
            rb = tk.Radiobutton(
                filter_frame, text=val, variable=self._filter_var, value=val,
                bg=C["bg_primary"], fg=C["text_secondary"],
                selectcolor=C["bg_selected"],
                activebackground=C["bg_primary"],
                activeforeground=C["text_primary"],
                font=(C["font_family"], 9),
                command=self._apply_filter,
            )
            rb.pack(side="left", padx=4)

        SeparatorH(self).pack(fill="x", padx=24, pady=4)

        # Summary stats
        stats_frame = tk.Frame(self, bg=C["bg_card"], padx=16, pady=10)
        stats_frame.pack(fill="x", padx=24, pady=(0, 8))

        self._stat_labels = {}
        for key in ["Total Trades", "Buy Orders", "Sell Orders", "Total Volume"]:
            f = tk.Frame(stats_frame, bg=C["bg_card"])
            f.pack(side="left", padx=20)
            tk.Label(f, text=key, bg=C["bg_card"], fg=C["text_muted"],
                     font=(C["font_family"], 8)).pack()
            lbl = tk.Label(f, text="--", bg=C["bg_card"], fg=C["text_primary"],
                           font=(C["font_family"], 13, "bold"))
            lbl.pack()
            self._stat_labels[key] = lbl

        # Table
        table_frame = tk.Frame(self, bg=C["bg_card"])
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        cols = [
            {"id": "time",    "text": "Time",       "width": 150, "anchor": "w"},
            {"id": "ticker",  "text": "Ticker",     "width": 80,  "anchor": "w"},
            {"id": "side",    "text": "Side",       "width": 60,  "anchor": "c"},
            {"id": "qty",     "text": "Qty",        "width": 80,  "anchor": "e"},
            {"id": "price",   "text": "Price",      "width": 100, "anchor": "e"},
            {"id": "total",   "text": "Total",      "width": 110, "anchor": "e"},
        ]
        self._table = StyledTable(table_frame, cols)
        self._table.pack(fill="both", expand=True, padx=8, pady=8)

        self._empty_lbl = tk.Label(
            self, text="No trades yet. Start trading to see history.",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 10),
        )

    def _apply_filter(self):
        self.on_show()

    def on_show(self):
        C = self._C
        self._table.clear()
        trades = self._app.trade_history.trades
        filter_val = self._filter_var.get()

        filtered = [t for t in trades if filter_val == "ALL" or t.side == filter_val]

        if not filtered:
            self._empty_lbl.pack(pady=20)
        else:
            self._empty_lbl.pack_forget()

        buys = sum(1 for t in trades if t.side == "BUY")
        sells = sum(1 for t in trades if t.side == "SELL")
        total_vol = sum(t.total for t in trades)

        self._stat_labels["Total Trades"].config(text=str(len(trades)))
        self._stat_labels["Buy Orders"].config(text=str(buys))
        self._stat_labels["Sell Orders"].config(text=str(sells))
        self._stat_labels["Total Volume"].config(text=f"${total_vol:,.2f}")

        for i, trade in enumerate(filtered):
            tag = "bull" if trade.side == "BUY" else "bear"
            self._table.add_row(
                [
                    trade.formatted_time,
                    trade.ticker,
                    trade.side,
                    f"{trade.shares:.4g}",
                    f"${trade.price:,.4f}",
                    f"${trade.total:,.2f}",
                ],
                tags=(tag,),
                row_index=i,
            )

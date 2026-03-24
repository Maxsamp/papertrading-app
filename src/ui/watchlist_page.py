"""
Watchlist page — add/remove tickers, see live prices.
"""

import tkinter as tk
from tkinter import ttk
import threading
from src.utils.theme import Theme
from src.utils.market_data import get_multiple_quotes
from src.models.trade import Watchlist
from src.ui.widgets import SeparatorH, StyledTable


class WatchlistPage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._app = app
        self._C = C
        self._watchlist = app.watchlist
        self._build()
        self.after(200, self.on_show)

    def _build(self):
        C = self._C

        # Header
        header = tk.Frame(self, bg=C["bg_primary"], pady=14)
        header.pack(fill="x", padx=24)

        tk.Label(
            header, text="Watchlist",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 18, "bold"),
        ).pack(side="left")

        # Add ticker bar
        add_frame = tk.Frame(header, bg=C["bg_primary"])
        add_frame.pack(side="right")

        border = tk.Frame(add_frame, bg=C["border"], pady=1, padx=1)
        border.pack(side="left", padx=(0, 4))

        self._add_var = tk.StringVar()
        add_entry = tk.Entry(
            border, textvariable=self._add_var,
            bg=C["bg_input"], fg=C["text_primary"],
            insertbackground=C["text_primary"],
            relief="flat", font=(C["font_family"], 11), width=14,
        )
        add_entry.pack(ipady=7, padx=8)
        add_entry.insert(0, "Add ticker...")
        add_entry.config(fg=C["text_muted"])
        add_entry.bind("<FocusIn>", lambda e: self._clear_hint(add_entry))
        add_entry.bind("<Return>", lambda e: self._add_ticker())

        add_btn = tk.Frame(add_frame, bg=C["btn_primary"], cursor="hand2")
        add_btn.pack(side="left")
        add_btn_lbl = tk.Label(add_btn, text="+ Add", bg=C["btn_primary"], fg="white",
                                font=(C["font_family"], 10, "bold"), padx=12, pady=8)
        add_btn_lbl.pack()
        for w in [add_btn, add_btn_lbl]:
            w.bind("<Button-1>", lambda e: self._add_ticker())

        refresh_btn = tk.Frame(add_frame, bg=C["btn_neutral"], cursor="hand2")
        refresh_btn.pack(side="left", padx=(4, 0))
        refresh_lbl = tk.Label(refresh_btn, text="⟳ Refresh", bg=C["btn_neutral"],
                                fg=C["text_secondary"], font=(C["font_family"], 9), padx=10, pady=8)
        refresh_lbl.pack()
        for w in [refresh_btn, refresh_lbl]:
            w.bind("<Button-1>", lambda e: self.on_show())

        self._add_entry = add_entry

        SeparatorH(self).pack(fill="x", padx=24, pady=4)

        # Status
        self._status = tk.Label(
            self, text="",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 8),
        )
        self._status.pack(pady=2)

        # Table
        table_frame = tk.Frame(self, bg=C["bg_card"], padx=0)
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        cols = [
            {"id": "ticker",  "text": "Ticker",   "width": 80,  "anchor": "w"},
            {"id": "name",    "text": "Name",      "width": 200, "anchor": "w"},
            {"id": "price",   "text": "Price",     "width": 90,  "anchor": "e"},
            {"id": "change",  "text": "Change",    "width": 80,  "anchor": "e"},
            {"id": "pct",     "text": "% Change",  "width": 80,  "anchor": "e"},
            {"id": "volume",  "text": "Volume",    "width": 90,  "anchor": "e"},
            {"id": "action",  "text": "Action",    "width": 80,  "anchor": "c"},
        ]
        self._table = StyledTable(table_frame, cols)
        self._table.pack(fill="both", expand=True, padx=8, pady=8)
        self._table.bind_select(self._on_row_select)

        self._ticker_buttons = {}

    def _clear_hint(self, entry):
        if entry.get() in ("Add ticker...", ""):
            entry.delete(0, "end")
            entry.config(fg=self._C["text_primary"])

    def _add_ticker(self):
        val = self._add_var.get().strip().upper()
        if not val or val == "ADD TICKER...":
            return
        if self._watchlist.add(val):
            self._add_var.set("")
            self._add_entry.delete(0, "end")
            self._add_entry.insert(0, "Add ticker...")
            self._add_entry.config(fg=self._C["text_muted"])
            self.on_show()
        else:
            self._status.config(text=f"{val} already in watchlist", fg=self._C["text_muted"])

    def _remove_ticker(self, ticker: str):
        self._watchlist.remove(ticker)
        self.on_show()

    def on_show(self):
        tickers = self._watchlist.tickers
        if not tickers:
            self._table.clear()
            self._status.config(text="Your watchlist is empty. Add tickers above.")
            return
        self._status.config(text="Fetching prices...")
        threading.Thread(target=self._fetch, args=(tickers,), daemon=True).start()

    def _fetch(self, tickers: list):
        quotes = get_multiple_quotes(tickers)
        self.after(0, lambda: self._update_table(quotes))

    def _update_table(self, quotes: dict):
        C = self._C
        self._table.clear()

        for i, ticker in enumerate(self._watchlist.tickers):
            q = quotes.get(ticker)
            if q:
                price = q.get("price", 0)
                change = q.get("change", 0)
                pct = q.get("pct_change", 0)
                name = q.get("name", ticker)[:35]
                vol = q.get("volume", 0)
                from src.utils.market_data import format_volume
                sign = "+" if change >= 0 else ""
                tag = "bull" if change >= 0 else "bear"
                self._table.add_row(
                    [ticker, name, f"${price:,.4f}",
                     f"{sign}{change:+.4f}",
                     f"{sign}{pct:.2f}%",
                     format_volume(vol),
                     "View | Remove"],
                    tags=(tag,),
                    row_index=i,
                )
            else:
                self._table.add_row(
                    [ticker, "N/A", "N/A", "N/A", "N/A", "N/A", "View | Remove"],
                    row_index=i,
                )

        self._status.config(text="")

    def _on_row_select(self, event):
        vals = self._table.selected_values()
        if not vals:
            return
        ticker = str(vals[0])
        action = str(vals[6]) if len(vals) > 6 else ""

        # Show context menu
        menu = tk.Menu(self, tearoff=0, bg=self._C["bg_card"], fg=self._C["text_primary"],
                       activebackground=self._C["bg_hover"],
                       activeforeground=self._C["text_primary"],
                       relief="flat")
        menu.add_command(label=f"View Chart: {ticker}",
                         command=lambda: self._app.navigate_to_ticker(ticker))
        menu.add_command(label=f"Trade: {ticker}",
                         command=lambda: [self._app.navigate_to_ticker(ticker),
                                          self._app.show_page("Trade")])
        menu.add_separator()
        menu.add_command(label=f"Remove {ticker}",
                         command=lambda: self._remove_ticker(ticker))
        try:
            menu.tk_popup(event.widget.winfo_rootx() + 20,
                          event.widget.winfo_rooty() + 20)
        finally:
            menu.grab_release()

"""
Markets page — stock search and detailed quote view with chart.
"""

import tkinter as tk
from tkinter import ttk
import threading
from src.utils.theme import Theme
from src.utils.market_data import get_quote, search_ticker, format_market_cap, format_volume
from src.ui.chart import ChartPanel
from src.ui.widgets import Card, SeparatorH, StyledEntry


class MarketsPage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._app = app
        self._C = C
        self._current_quote = None
        self._build()

    def _build(self):
        C = self._C

        # Search bar at top
        search_frame = tk.Frame(self, bg=C["bg_primary"], pady=12)
        search_frame.pack(fill="x", padx=24)

        tk.Label(
            search_frame, text="Markets",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 18, "bold"),
        ).pack(side="left")

        search_right = tk.Frame(search_frame, bg=C["bg_primary"])
        search_right.pack(side="right")

        entry_border = tk.Frame(search_right, bg=C["border"], pady=1, padx=1)
        entry_border.pack(side="left")

        self._search_var = tk.StringVar()
        self._search_entry = tk.Entry(
            entry_border,
            textvariable=self._search_var,
            bg=C["bg_input"], fg=C["text_primary"],
            insertbackground=C["text_primary"],
            relief="flat", font=(C["font_family"], 11),
            width=20,
        )
        self._search_entry.pack(ipady=7, padx=10)
        self._search_entry.insert(0, "Search ticker... (AAPL, TSLA)")
        self._search_entry.config(fg=C["text_muted"])
        self._search_entry.bind("<FocusIn>", self._search_focus_in)
        self._search_entry.bind("<FocusOut>", self._search_focus_out)
        self._search_entry.bind("<Return>", lambda e: self._do_search())
        self._search_var.trace_add("write", self._on_search_type)

        # Search button
        btn = tk.Frame(search_right, bg=C["btn_primary"], cursor="hand2")
        btn.pack(side="left", padx=(4, 0))
        btn_lbl = tk.Label(btn, text="Search", bg=C["btn_primary"], fg="white",
                           font=(C["font_family"], 10, "bold"), padx=14, pady=8)
        btn_lbl.pack()
        for w in [btn, btn_lbl]:
            w.bind("<Button-1>", lambda e: self._do_search())

        # Autocomplete dropdown
        self._suggest_frame = tk.Frame(self, bg=C["bg_card"], relief="flat")
        self._suggest_labels = []

        # Main content
        content = tk.Frame(self, bg=C["bg_primary"])
        content.pack(fill="both", expand=True, padx=24, pady=4)

        # Left: quote details
        left = tk.Frame(content, bg=C["bg_card"], width=260)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)

        self._quote_panel = QuoteDetailPanel(left, self._app)
        self._quote_panel.pack(fill="both", expand=True)

        # Right: chart
        right = tk.Frame(content, bg=C["bg_primary"])
        right.pack(side="left", fill="both", expand=True)

        self._chart = ChartPanel(right)
        self._chart.pack(fill="both", expand=True)

    def _search_focus_in(self, e=None):
        if self._search_entry.get().startswith("Search ticker"):
            self._search_entry.delete(0, "end")
            self._search_entry.config(fg=self._C["text_primary"])

    def _search_focus_out(self, e=None):
        if not self._search_entry.get().strip():
            self._search_entry.insert(0, "Search ticker... (AAPL, TSLA)")
            self._search_entry.config(fg=self._C["text_muted"])

    def _on_search_type(self, *args):
        text = self._search_var.get().strip()
        if text.startswith("Search"):
            self._hide_suggestions()
            return
        suggestions = search_ticker(text)
        if suggestions and text:
            self._show_suggestions(suggestions[:6])
        else:
            self._hide_suggestions()

    def _show_suggestions(self, tickers: list):
        C = self._C
        self._suggest_frame.place(x=24, y=58, width=200)
        self._suggest_frame.lift()

        for w in self._suggest_labels:
            w.destroy()
        self._suggest_labels.clear()

        for ticker in tickers:
            lbl = tk.Label(
                self._suggest_frame, text=ticker,
                bg=C["bg_card"], fg=C["text_primary"],
                font=(C["font_family"], 10),
                anchor="w", padx=12, pady=6, cursor="hand2",
            )
            lbl.pack(fill="x")
            lbl.bind("<Button-1>", lambda e, t=ticker: self._select_suggestion(t))
            lbl.bind("<Enter>", lambda e, l=lbl: l.config(bg=C["bg_hover"]))
            lbl.bind("<Leave>", lambda e, l=lbl: l.config(bg=C["bg_card"]))
            self._suggest_labels.append(lbl)

    def _hide_suggestions(self):
        self._suggest_frame.place_forget()

    def _select_suggestion(self, ticker: str):
        self._search_entry.delete(0, "end")
        self._search_entry.insert(0, ticker)
        self._search_entry.config(fg=self._C["text_primary"])
        self._hide_suggestions()
        self._load_ticker(ticker)

    def _do_search(self):
        text = self._search_entry.get().strip()
        if not text or text.startswith("Search"):
            return
        self._hide_suggestions()
        self._load_ticker(text.upper())

    def _load_ticker(self, ticker: str):
        threading.Thread(target=self._fetch_quote, args=(ticker,), daemon=True).start()
        self._chart.load_chart(ticker)

    def _fetch_quote(self, ticker: str):
        q = get_quote(ticker)
        self.after(0, lambda: self._on_quote(ticker, q))

    def _on_quote(self, ticker: str, q):
        self._current_quote = q
        self._quote_panel.update(ticker, q)
        if q:
            self._chart.set_quote(q)

    def load_ticker(self, ticker: str):
        """Called from outside to load a specific ticker."""
        self._search_entry.delete(0, "end")
        self._search_entry.insert(0, ticker)
        self._search_entry.config(fg=self._C["text_primary"])
        self._load_ticker(ticker)

    def on_show(self):
        pass


class QuoteDetailPanel(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_card"], **kwargs)
        self._app = app
        self._C = C
        self._ticker = None
        self._build()

    def _build(self):
        C = self._C

        tk.Label(
            self, text="Quote Details",
            bg=C["bg_card"], fg=C["text_primary"],
            font=(C["font_family"], 12, "bold"),
            pady=10, padx=12,
        ).pack(anchor="w")

        SeparatorH(self).pack(fill="x")

        self._content = tk.Frame(self, bg=C["bg_card"], padx=14)
        self._content.pack(fill="both", expand=True)

        self._empty_label = tk.Label(
            self._content, text="Search for a stock\nto see details",
            bg=C["bg_card"], fg=C["text_muted"],
            font=(C["font_family"], 10),
            justify="center",
        )
        self._empty_label.pack(expand=True)

        # Trade button
        self._trade_btn_frame = tk.Frame(self, bg=C["bg_card"], pady=12)
        self._trade_btn_frame.pack(fill="x", padx=14)

        btn = tk.Frame(self._trade_btn_frame, bg=C["btn_primary"], cursor="hand2")
        btn.pack(fill="x")
        btn_lbl = tk.Label(btn, text="Trade This Stock",
                           bg=C["btn_primary"], fg="white",
                           font=(C["font_family"], 10, "bold"), pady=9)
        btn_lbl.pack(fill="x")
        for w in [btn, btn_lbl]:
            w.bind("<Button-1>", lambda e: self._go_trade())
            w.bind("<Enter>", lambda e: [btn.config(bg=C["btn_primary_hover"]),
                                          btn_lbl.config(bg=C["btn_primary_hover"])])
            w.bind("<Leave>", lambda e: [btn.config(bg=C["btn_primary"]),
                                          btn_lbl.config(bg=C["btn_primary"])])

    def _go_trade(self):
        if self._ticker:
            self._app.navigate_to_ticker(self._ticker)
            self._app.show_page("Trade")

    def update(self, ticker: str, q: dict):
        C = self._C
        self._ticker = ticker
        self._empty_label.pack_forget()

        for w in self._content.winfo_children():
            if w != self._empty_label:
                w.destroy()

        if not q:
            err = tk.Label(
                self._content, text=f"No data found for '{ticker}'",
                bg=C["bg_card"], fg=C["bear"],
                font=(C["font_family"], 10),
            )
            err.pack(pady=20)
            return

        price = q.get("price", 0)
        change = q.get("change", 0)
        pct = q.get("pct_change", 0)
        color = C["bull"] if change >= 0 else C["bear"]
        sign = "+" if change >= 0 else ""

        tk.Label(
            self._content, text=q.get("name", ticker),
            bg=C["bg_card"], fg=C["text_secondary"],
            font=(C["font_family"], 9), wraplength=220, anchor="w",
        ).pack(anchor="w", pady=(10, 2))

        tk.Label(
            self._content, text=f"${price:,.4f}",
            bg=C["bg_card"], fg=C["text_primary"],
            font=(C["font_family"], 20, "bold"),
        ).pack(anchor="w")

        tk.Label(
            self._content, text=f"{sign}{change:+.4f}  ({sign}{pct:.2f}%)",
            bg=C["bg_card"], fg=color,
            font=(C["font_family"], 10),
        ).pack(anchor="w", pady=(0, 14))

        SeparatorH(self._content).pack(fill="x", pady=4)

        rows = [
            ("Open",     f"${q.get('open', 0):,.4f}"),
            ("High",     f"${q.get('high', 0):,.4f}"),
            ("Low",      f"${q.get('low', 0):,.4f}"),
            ("Prev Close", f"${q.get('prev_close', 0):,.4f}"),
            ("Volume",   format_volume(q.get("volume"))),
            ("Avg Vol",  format_volume(q.get("avg_volume"))),
            ("Mkt Cap",  format_market_cap(q.get("market_cap"))),
            ("52W High", f"${q.get('week_52_high', 0):,.2f}" if q.get("week_52_high") else "N/A"),
            ("52W Low",  f"${q.get('week_52_low', 0):,.2f}" if q.get("week_52_low") else "N/A"),
            ("P/E Ratio", f"{q.get('pe_ratio', 'N/A')}"),
            ("Sector",   q.get("sector", "N/A")),
        ]

        for label, value in rows:
            row_f = tk.Frame(self._content, bg=C["bg_card"])
            row_f.pack(fill="x", pady=2)
            tk.Label(row_f, text=label, bg=C["bg_card"], fg=C["text_muted"],
                     font=(C["font_family"], 8), width=10, anchor="w").pack(side="left")
            tk.Label(row_f, text=value, bg=C["bg_card"], fg=C["text_primary"],
                     font=(C["font_family"], 8, "bold"), anchor="e").pack(side="right")

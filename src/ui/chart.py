"""
Embedded candlestick chart using matplotlib/mplfinance inside Tkinter.
"""

import tkinter as tk
from tkinter import ttk
import threading
import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.gridspec as gridspec
from matplotlib.patches import FancyBboxPatch
import matplotlib.dates as mdates
import numpy as np

from src.utils.theme import Theme
from src.utils.market_data import get_chart_data_for_timeframe


TIMEFRAMES = ["1D", "5D", "1M", "3M", "6M", "1Y"]


class ChartPanel(tk.Frame):
    """Full candlestick chart panel with timeframe selector."""

    def __init__(self, parent, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._C = C
        self._ticker = None
        self._timeframe = "1M"
        self._loading = False
        self._build_ui()

    def _build_ui(self):
        C = self._C

        # Header with ticker info and timeframe buttons
        header = tk.Frame(self, bg=C["bg_card"], pady=8)
        header.pack(fill="x")

        self._ticker_label = tk.Label(
            header, text="Select a stock", bg=C["bg_card"],
            fg=C["text_primary"], font=(C["font_family"], 18, "bold"),
        )
        self._ticker_label.pack(side="left", padx=16)

        self._price_label = tk.Label(
            header, text="", bg=C["bg_card"],
            fg=C["text_primary"], font=(C["font_family"], 16, "bold"),
        )
        self._price_label.pack(side="left", padx=8)

        self._change_label = tk.Label(
            header, text="", bg=C["bg_card"],
            fg=C["text_secondary"], font=(C["font_family"], 11),
        )
        self._change_label.pack(side="left")

        # Timeframe buttons on the right
        tf_frame = tk.Frame(header, bg=C["bg_card"])
        tf_frame.pack(side="right", padx=16)

        self._tf_buttons = {}
        for tf in TIMEFRAMES:
            btn = tk.Label(
                tf_frame, text=tf, bg=C["bg_card"],
                fg=C["text_secondary"], font=(C["font_family"], 9, "bold"),
                padx=10, pady=4, cursor="hand2",
            )
            btn.pack(side="left", padx=2)
            btn.bind("<Button-1>", lambda e, t=tf: self._on_tf_click(t))
            btn.bind("<Enter>", lambda e, b=btn: b.config(fg=C["text_primary"]))
            btn.bind("<Leave>", lambda e, b=btn: self._tf_leave(b))
            self._tf_buttons[tf] = btn

        self._set_tf_active("1M")

        # Canvas area
        self._canvas_frame = tk.Frame(self, bg=C["chart_bg"])
        self._canvas_frame.pack(fill="both", expand=True, padx=0, pady=0)

        self._placeholder = tk.Label(
            self._canvas_frame,
            text="Select a stock to view chart",
            bg=C["chart_bg"], fg=C["text_muted"],
            font=(C["font_family"], 13),
        )
        self._placeholder.pack(expand=True)

        self._canvas_widget = None
        self._fig = None

        # Loading spinner label
        self._loading_label = tk.Label(
            self._canvas_frame, text="Loading chart...",
            bg=C["chart_bg"], fg=C["text_muted"],
            font=(C["font_family"], 12),
        )

    def _tf_leave(self, btn):
        C = self._C
        if btn.cget("text") != self._timeframe:
            btn.config(fg=C["text_secondary"])

    def _set_tf_active(self, tf: str):
        C = self._C
        for t, btn in self._tf_buttons.items():
            if t == tf:
                btn.config(fg=C["accent_blue"],
                           relief="flat",
                           bg=C["bg_selected"] if t == tf else C["bg_card"])
            else:
                btn.config(fg=C["text_secondary"], bg=C["bg_card"])

    def _on_tf_click(self, tf: str):
        self._timeframe = tf
        self._set_tf_active(tf)
        if self._ticker:
            self.load_chart(self._ticker, tf)

    def set_quote(self, quote: dict):
        """Update header with live quote data."""
        C = self._C
        if not quote:
            return
        name = quote.get("name", quote.get("ticker", ""))
        price = quote.get("price", 0)
        change = quote.get("change", 0)
        pct = quote.get("pct_change", 0)
        color = C["bull"] if change >= 0 else C["bear"]
        sign = "+" if change >= 0 else ""

        self._ticker_label.config(
            text=f"{quote['ticker']}  {name[:30]}"
        )
        self._price_label.config(text=f"${price:,.4f}", fg=color)
        self._change_label.config(
            text=f"  {sign}{change:+.4f}  ({sign}{pct:.2f}%)",
            fg=color,
        )

    def load_chart(self, ticker: str, timeframe: str = None):
        if not ticker:
            return
        self._ticker = ticker.upper()
        if timeframe:
            self._timeframe = timeframe
            self._set_tf_active(timeframe)

        if self._loading:
            return
        self._loading = True
        self._show_loading()
        thread = threading.Thread(target=self._fetch_and_draw, daemon=True)
        thread.start()

    def _show_loading(self):
        if self._canvas_widget:
            self._canvas_widget.get_tk_widget().pack_forget()
        self._placeholder.pack_forget()
        self._loading_label.pack(expand=True)

    def _fetch_and_draw(self):
        try:
            df = get_chart_data_for_timeframe(self._ticker, self._timeframe)
            self.after(0, lambda: self._draw_chart(df))
        except Exception as ex:
            self.after(0, lambda: self._show_error(str(ex)))
        finally:
            self._loading = False

    def _show_error(self, msg: str):
        self._loading_label.pack_forget()
        self._placeholder.config(text=f"Chart error: {msg}")
        self._placeholder.pack(expand=True)

    def _draw_chart(self, df):
        C = self._C
        self._loading_label.pack_forget()

        if df is None or df.empty:
            self._placeholder.config(text="No chart data available")
            self._placeholder.pack(expand=True)
            return

        if self._placeholder.winfo_ismapped():
            self._placeholder.pack_forget()

        # Destroy old canvas
        if self._canvas_widget:
            try:
                self._canvas_widget.get_tk_widget().destroy()
            except Exception:
                pass
            self._canvas_widget = None
        if self._fig:
            plt.close(self._fig)
            self._fig = None

        bg = C["chart_bg"]
        grid_col = C["chart_grid"]
        bull_col = C["bull"]
        bear_col = C["bear"]
        text_col = C["text_secondary"]

        fig = Figure(figsize=(8, 5), dpi=100, facecolor=bg)
        self._fig = fig

        # Two subplots: price (70%) + volume (30%)
        gs = gridspec.GridSpec(2, 1, figure=fig, height_ratios=[7, 2], hspace=0.04)
        ax_price = fig.add_subplot(gs[0])
        ax_vol = fig.add_subplot(gs[1], sharex=ax_price)

        for ax in [ax_price, ax_vol]:
            ax.set_facecolor(bg)
            ax.tick_params(colors=text_col, labelsize=7)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color(grid_col)
            ax.spines["bottom"].set_color(grid_col)
            ax.yaxis.grid(True, color=grid_col, linewidth=0.5, linestyle="--", alpha=0.6)
            ax.xaxis.grid(False)
            ax.set_axisbelow(True)

        # Plot candlesticks
        opens  = df["Open"].values
        highs  = df["High"].values
        lows   = df["Low"].values
        closes = df["Close"].values
        volumes = df["Volume"].values
        dates = np.arange(len(df))

        w = 0.5  # candle body width
        for i in range(len(df)):
            o, h, l, c = opens[i], highs[i], lows[i], closes[i]
            color = bull_col if c >= o else bear_col
            # Wick
            ax_price.plot([i, i], [l, h], color=color, linewidth=0.8, alpha=0.85)
            # Body
            body_h = abs(c - o) or (h - l) * 0.01
            body_y = min(o, c)
            rect = mpatches.FancyBboxPatch(
                (i - w / 2, body_y), w, body_h,
                boxstyle="square,pad=0",
                linewidth=0,
                facecolor=color,
                alpha=0.92,
            )
            ax_price.add_patch(rect)

        # Volume bars
        vol_colors = [bull_col if closes[i] >= opens[i] else bear_col for i in range(len(df))]
        ax_vol.bar(dates, volumes, color=vol_colors, alpha=0.5, width=0.8)

        # X-axis labels
        n = len(df)
        step = max(1, n // 6)
        tick_positions = list(range(0, n, step))
        if self._timeframe in ("1D", "5D"):
            tick_labels = [df.index[i].strftime("%H:%M") for i in tick_positions]
        elif self._timeframe in ("1M", "3M"):
            tick_labels = [df.index[i].strftime("%b %d") for i in tick_positions]
        else:
            tick_labels = [df.index[i].strftime("%b '%y") for i in tick_positions]

        ax_vol.set_xticks(tick_positions)
        ax_vol.set_xticklabels(tick_labels, rotation=0, ha="center")
        plt.setp(ax_price.get_xticklabels(), visible=False)

        ax_price.set_xlim(-0.8, n - 0.2)
        ax_price.yaxis.tick_right()
        ax_vol.yaxis.tick_right()
        ax_vol.set_ylabel("Vol", color=text_col, fontsize=7, labelpad=2)
        ax_vol.yaxis.set_label_position("right")

        # Format volume Y axis
        def fmt_vol(x, pos):
            if x >= 1e9: return f"{x/1e9:.1f}B"
            if x >= 1e6: return f"{x/1e6:.1f}M"
            if x >= 1e3: return f"{x/1e3:.0f}K"
            return str(int(x))

        import matplotlib.ticker as mticker
        ax_vol.yaxis.set_major_formatter(mticker.FuncFormatter(fmt_vol))
        ax_vol.yaxis.set_major_locator(mticker.MaxNLocator(3))

        # Add last price line
        last_close = closes[-1]
        ax_price.axhline(last_close, color=C["text_accent"], linewidth=0.7,
                         linestyle="--", alpha=0.7)

        fig.tight_layout(pad=0.5)

        canvas = FigureCanvasTkAgg(fig, master=self._canvas_frame)
        canvas.draw()
        widget = canvas.get_tk_widget()
        widget.config(bg=bg, highlightthickness=0)
        widget.pack(fill="both", expand=True)
        self._canvas_widget = canvas

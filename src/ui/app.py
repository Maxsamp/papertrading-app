"""
Main application window — topbar, sidebar, page navigation.
"""

import tkinter as tk
from tkinter import ttk
import threading
from src.utils.theme import Theme
from src.utils.market_data import get_multiple_quotes
from src.models.portfolio import Portfolio
from src.models.trade import TradeHistory, Watchlist
from src.ui.widgets import SeparatorH


class AppWindow(tk.Tk):
    def __init__(self, username: str = "Trader"):
        super().__init__()

        self.username = username
        self.portfolio = Portfolio()
        self.trade_history = TradeHistory()
        self.watchlist = Watchlist()

        C = Theme.colors()

        self.title("Apex Trader — Paper Trading Platform")
        self.configure(bg=C["bg_primary"])
        self.minsize(1100, 680)

        # Maximize on start
        try:
            self.state("zoomed")
        except Exception:
            try:
                self.attributes("-zoomed", True)
            except Exception:
                self.geometry("1280x800")

        self._pages = {}
        self._current_page = None
        self._sidebar_items = {}
        self._current_ticker = None

        self._build_ui()
        self._show_page_internal("Dashboard")
        self.after(500, self._start_price_updater)

    def _build_ui(self):
        C = Theme.colors()

        # Top bar
        topbar = tk.Frame(self, bg=C["sidebar_bg"], height=48)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        # Logo
        tk.Label(
            topbar, text="◈  APEX TRADER",
            bg=C["sidebar_bg"], fg=C["accent_blue"],
            font=(C["font_family"], 13, "bold"),
        ).pack(side="left", padx=20)

        SeparatorH(topbar).pack(side="left", fill="y", pady=8, padx=8)

        # Account stats in topbar
        self._tb_value = self._topbar_stat(topbar, "ACCOUNT VALUE", "$100,000.00")
        self._tb_cash = self._topbar_stat(topbar, "BUYING POWER", "$100,000.00")
        self._tb_pnl = self._topbar_stat(topbar, "TOTAL P&L", "$0.00")
        self._tb_return = self._topbar_stat(topbar, "RETURN", "0.00%")

        # User info on right
        tk.Label(
            topbar, text=f"  {self.username}  ",
            bg=C["accent_blue"], fg="white",
            font=(C["font_family"], 9, "bold"),
        ).pack(side="right", padx=16, pady=12)

        tk.Label(
            topbar, text="PAPER",
            bg=C["bg_selected"], fg=C["accent_blue"],
            font=(C["font_family"], 7, "bold"),
            padx=6, pady=4,
        ).pack(side="right", pady=12)

        # Market status indicator
        self._market_status = tk.Label(
            topbar, text="● LIVE",
            bg=C["sidebar_bg"], fg=C["bull"],
            font=(C["font_family"], 8, "bold"),
        )
        self._market_status.pack(side="right", padx=16)

        # Bottom separator
        SeparatorH(self, bg=C["border"]).pack(fill="x")

        # Body: sidebar + content
        body = tk.Frame(self, bg=C["bg_primary"])
        body.pack(fill="both", expand=True)

        # Sidebar
        sidebar = tk.Frame(body, bg=C["sidebar_bg"], width=195)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        self._build_sidebar(sidebar)

        # Sidebar border
        tk.Frame(body, bg=C["border"], width=1).pack(side="left", fill="y")

        # Content area
        self._content = tk.Frame(body, bg=C["bg_primary"])
        self._content.pack(side="left", fill="both", expand=True)

        # Build pages
        self._build_pages()

    def _topbar_stat(self, parent, label: str, value: str):
        C = Theme.colors()
        frame = tk.Frame(parent, bg=C["sidebar_bg"], padx=12)
        frame.pack(side="left")
        tk.Label(frame, text=label, bg=C["sidebar_bg"], fg=C["text_muted"],
                 font=(C["font_family"], 7, "bold")).pack(anchor="w")
        lbl = tk.Label(frame, text=value, bg=C["sidebar_bg"], fg=C["text_primary"],
                       font=(C["font_family"], 11, "bold"))
        lbl.pack(anchor="w")
        return lbl

    def _build_sidebar(self, sidebar):
        C = Theme.colors()

        # Padding top
        tk.Frame(sidebar, bg=C["sidebar_bg"], height=12).pack()

        nav_items = [
            ("Dashboard",  "▦"),
            ("Markets",    "◉"),
            ("Watchlist",  "★"),
            ("Trade",      "⚡"),
            ("Portfolio",  "◎"),
            ("History",    "≡"),
            ("Settings",   "⚙"),
        ]

        from src.ui.widgets import SidebarItem
        for name, icon in nav_items:
            item = SidebarItem(
                sidebar, icon=icon, text=name,
                command=lambda n=name: self.show_page(n),
                active=(name == "Dashboard"),
            )
            item.pack(fill="x")
            self._sidebar_items[name] = item

        # Footer
        tk.Frame(sidebar, bg=C["sidebar_bg"]).pack(fill="y", expand=True)
        SeparatorH(sidebar).pack(fill="x")

        footer = tk.Frame(sidebar, bg=C["sidebar_bg"], pady=10, padx=12)
        footer.pack(fill="x")
        tk.Label(footer, text="Paper Trading Only",
                 bg=C["sidebar_bg"], fg=C["text_muted"],
                 font=(C["font_family"], 7)).pack()
        tk.Label(footer, text="No real money involved",
                 bg=C["sidebar_bg"], fg=C["text_muted"],
                 font=(C["font_family"], 7)).pack()

    def _build_pages(self):
        from src.ui.dashboard import DashboardPage
        from src.ui.markets import MarketsPage
        from src.ui.watchlist_page import WatchlistPage
        from src.ui.trade import TradePage
        from src.ui.portfolio_page import PortfolioPage
        from src.ui.history_page import HistoryPage
        from src.ui.settings_page import SettingsPage

        pages = {
            "Dashboard": DashboardPage,
            "Markets":   MarketsPage,
            "Watchlist": WatchlistPage,
            "Trade":     TradePage,
            "Portfolio": PortfolioPage,
            "History":   HistoryPage,
            "Settings":  SettingsPage,
        }

        for name, cls in pages.items():
            page = cls(self._content, self)
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._pages[name] = page

    def show_page(self, name: str):
        self._show_page_internal(name)

    def _show_page_internal(self, name: str):
        # Deactivate all sidebar items
        for n, item in self._sidebar_items.items():
            item.set_active(n == name)

        # Raise selected page
        if name in self._pages:
            self._pages[name].lift()
            self._current_page = name

            # Notify page
            page = self._pages[name]
            if hasattr(page, "on_show"):
                page.on_show()

    def navigate_to_ticker(self, ticker: str):
        """Set the active ticker and switch to Markets page."""
        self._current_ticker = ticker.upper()

        markets_page = self._pages.get("Markets")
        if markets_page:
            markets_page.load_ticker(self._current_ticker)

        trade_page = self._pages.get("Trade")
        if trade_page:
            trade_page.load_ticker(self._current_ticker)

        self.show_page("Markets")

    def update_topbar(self):
        """Refresh topbar account values."""
        C = Theme.colors()
        portfolio = self.portfolio

        # Collect current prices from quotes if available
        prices = self._get_cached_prices()

        total = portfolio.total_value(prices)
        cash = portfolio.cash
        pnl = portfolio.total_pnl(prices)
        pct = portfolio.total_pnl_pct(prices)

        sign = "+" if pnl >= 0 else ""
        color = C["bull"] if pnl >= 0 else C["bear"]

        self._tb_value.config(text=f"${total:,.2f}")
        self._tb_cash.config(text=f"${cash:,.2f}")
        self._tb_pnl.config(text=f"{sign}${abs(pnl):,.2f}", fg=color)
        self._tb_return.config(text=f"{sign}{pct:.2f}%", fg=color)

    def _get_cached_prices(self) -> dict:
        """Get prices from portfolio avg_cost as fallback."""
        prices = {}
        for ticker, h in self.portfolio.holdings.items():
            prices[ticker] = h.avg_cost
        return prices

    def _start_price_updater(self):
        """Periodically update topbar prices."""
        tickers = list(self.portfolio.holdings.keys())
        if tickers:
            threading.Thread(target=self._fetch_prices_bg, args=(tickers,), daemon=True).start()
        self.after(60_000, self._start_price_updater)  # refresh every minute

    def _fetch_prices_bg(self, tickers: list):
        quotes = get_multiple_quotes(tickers)
        prices = {t: q["price"] for t, q in quotes.items() if q}
        self.after(0, lambda: self._apply_prices(prices))

    def _apply_prices(self, prices: dict):
        # Update topbar with real prices
        C = Theme.colors()
        portfolio = self.portfolio
        total = portfolio.total_value(prices)
        cash = portfolio.cash
        pnl = portfolio.total_pnl(prices)
        pct = portfolio.total_pnl_pct(prices)
        sign = "+" if pnl >= 0 else ""
        color = C["bull"] if pnl >= 0 else C["bear"]
        self._tb_value.config(text=f"${total:,.2f}")
        self._tb_cash.config(text=f"${cash:,.2f}")
        self._tb_pnl.config(text=f"{sign}${abs(pnl):,.2f}", fg=color)
        self._tb_return.config(text=f"{sign}{pct:.2f}%", fg=color)

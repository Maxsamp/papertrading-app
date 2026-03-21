# Apex Trader — Paper Trading Simulator

A professional-looking desktop paper trading simulator built with Python and Tkinter.
Inspired by TradingView, Webull, and Robinhood desktop — dark UI, real market data, candlestick charts.

---

## Features

- **Splash screen & login** — polished welcome screen
- **Dark trading-platform UI** — custom themed Tkinter widgets
- **Real market data** — live quotes via yfinance
- **Candlestick charts** — embedded mplfinance charts with volume bars
- **Timeframes** — 1D, 5D, 1M, 3M, 6M, 1Y
- **Paper trading** — buy/sell with fake $100,000
- **Portfolio tracking** — holdings, P&L, allocation pie chart
- **Watchlist** — add/remove tickers, live prices
- **Trade history** — persisted to JSON
- **Settings** — reset account, change balance, toggle theme

---

## Project Structure

```
papertrading-app/
├── main.py                  # Entry point
├── requirements.txt
├── README.md
├── data/                    # Auto-created: portfolio.json, history.json, watchlist.json
├── models/
│   ├── portfolio.py         # Portfolio logic (buy/sell/P&L)
│   └── trade.py             # Trade records and Watchlist
├── ui/
│   ├── app.py               # Main app window, navigation
│   ├── login.py             # Splash + login screen
│   ├── dashboard.py         # Dashboard with movers
│   ├── markets.py           # Stock search + quote detail
│   ├── trade.py             # Order entry panel
│   ├── portfolio_page.py    # Holdings table + pie chart
│   ├── watchlist_page.py    # Watchlist management
│   ├── history_page.py      # Trade history log
│   ├── settings_page.py     # Settings and reset
│   ├── chart.py             # Candlestick chart component
│   └── widgets.py           # Shared UI components
└── utils/
    ├── theme.py             # Color palette and theme config
    └── market_data.py       # yfinance data fetching + caching
```

---

## Installation

### 1. Prerequisites

- Python 3.10 or newer
- pip

### 2. Clone / Download

```bash
git clone <repo-url>
cd papertrading-app
```

### 3. Create Virtual Environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the App

```bash
python main.py
```

---

## Running in VS Code

1. Open the `papertrading-app` folder in VS Code
2. Select the Python interpreter from your virtual environment
   - Press `Ctrl+Shift+P` → `Python: Select Interpreter`
   - Choose the `venv` interpreter
3. Open `main.py`
4. Press `F5` or click **Run Python File** (▶ button top right)

Or use the integrated terminal:
```
python main.py
```

---

## Notes

- **Paper trading only** — no real money, no brokerage connection
- Requires internet access for live market data (yfinance)
- Data is cached for 15 seconds to avoid rate limits
- Portfolio and trade history saved in `data/` folder as JSON
- Charts may take a few seconds to load on first view

---

## Disclaimer

This is a simulation tool for educational purposes only.
No real trades are executed. Market data is provided by Yahoo Finance.

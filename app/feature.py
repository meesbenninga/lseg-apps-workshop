"""Your feature.

Edit this function to build your feature.
Use only the Python standard library and databricks-sdk - no new packages.

get_feature(ws, job_id) must return a dict:
    {
        "title": str,
        "description": str,
        "columns": [str, ...],
        "rows": [[...], ...],                                # one list per row, same order as columns
        "chart": None or [{"label": str, "value": float}, ...],  # optional bar chart
    }

ws     = a databricks.sdk WorkspaceClient, signed in as the app's service principal
job_id = the training job wired to this app (None in layer 1)
"""
import random
from datetime import date

TICKERS = [
    ("ACME", "Acme Corp"),
    ("BLUE", "Bluewater Energy"),
    ("CRWN", "Crown Financial"),
    ("DLTA", "Delta Logistics"),
    ("EMRL", "Emerald Health"),
    ("FRGE", "Forge Industrials"),
    ("GLXY", "Galaxy Media"),
    ("HRZN", "Horizon Telecom"),
    ("IONQ", "Ion Quantum"),
    ("JADE", "Jade Retail"),
]


def get_feature(ws, job_id) -> dict:
    # Synthetic data: 10 stocks with a random price and daily return (no real market data)
    stocks = []
    for ticker, name in TICKERS:
        prev_close = round(random.uniform(20, 500), 2)
        ret_pct = round(random.gauss(0, 2), 2)  # daily return in %, mean 0, sd 2
        close = round(prev_close * (1 + ret_pct / 100), 2)
        stocks.append((ticker, name, prev_close, close, ret_pct))

    stocks.sort(key=lambda s: s[4], reverse=True)  # best return first

    rows = [[t, n, pc, c, r] for t, n, pc, c, r in stocks]
    chart = [{"label": t, "value": r} for t, _, _, _, r in stocks[:5]]

    return {
        "title": "Synthetic stocks: daily returns",
        "description": f"10 synthetic stocks with random daily returns for {date.today().isoformat()}. "
        "Chart shows the top 5 by return (%). Refresh to generate new values.",
        "columns": ["Ticker", "Name", "Prev close", "Close", "Return (%)"],
        "rows": rows,
        "chart": chart,
    }

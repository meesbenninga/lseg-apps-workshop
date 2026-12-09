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

# 10 synthetic tickers with a made-up starting price
STOCKS = [
    ("ALPH", "Alpha Holdings", 102.50),
    ("BRVO", "Bravo Industries", 48.20),
    ("CHRL", "Charlie Energy", 75.10),
    ("DLTA", "Delta Financial", 210.00),
    ("ECHO", "Echo Media", 33.75),
    ("FXTR", "Foxtrot Mining", 15.40),
    ("GOLF", "Golf Retail", 64.90),
    ("HTLX", "Hotel Logistics", 89.30),
    ("INDG", "India Pharma", 142.60),
    ("JULT", "Juliett Tech", 318.00),
]


def get_feature(ws, job_id) -> dict:
    # Synthetic data only: ws and job_id are not used here.
    rows = []
    for ticker, name, prev_close in STOCKS:
        ret_pct = round(random.gauss(0, 2), 2)  # daily return in %, mean 0, std dev 2%
        close = round(prev_close * (1 + ret_pct / 100), 2)
        rows.append([ticker, name, prev_close, close, ret_pct])

    rows.sort(key=lambda r: r[4], reverse=True)  # best performers first
    chart = [{"label": r[0], "value": r[4]} for r in rows[:5]]

    return {
        "title": "Synthetic stocks: daily returns",
        "description": f"10 made-up stocks with a random daily return for {date.today().isoformat()}. "
        "Chart shows the top 5 by return (%). Refresh to regenerate.",
        "columns": ["Ticker", "Name", "Prev close", "Close", "Return (%)"],
        "rows": rows,
        "chart": chart,
    }

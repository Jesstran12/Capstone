"""Forward return estimates for the equity funds, so VTI and VXUS are treated alike (fix for the asymmetry).

Building block, the same one a DCF's terminal year uses: expected return = dividend yield + long-run nominal
growth of the dividends. The yield is derived from data, not typed in: the trailing 12-month total return
(Project 2's adjusted closes) divided by the price return (Nasdaq's unadjusted closes, data/market/etf_close_*.json),
both to 30 Sep 2026. Growth is a judgment; the default is the desk's terminal growth (3%), the same long-run rate
every US stock's DCF ends on.
"""
import csv
import json
import os

import stock_valuation as sv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository root (this file is in src/)
PRICES = os.path.join(ROOT, "investment", "prices.csv")
AS_OF, YEAR_AGO = "2026-09-30", "2025-09-30"
ADJ_ROWS = ("2026-09-01", "2025-09-01")      # Project 2's monthly rows hold each month's last adjusted close


def _close(closes, day):
    return closes[max(d for d in closes if d <= day)]


def dividend_yield(fund):
    """Trailing 12-month dividend yield (decimal) and its sources."""
    rows = {r["date"]: r for r in csv.DictReader(open(PRICES))}
    total = float(rows[ADJ_ROWS[0]][fund]) / float(rows[ADJ_ROWS[1]][fund])
    raw = json.load(open(os.path.join(ROOT, "data", "market", f"etf_close_{fund}.json")))
    price = _close(raw["closes"], AS_OF) / _close(raw["closes"], YEAR_AGO)
    return {"fund": fund, "yield": total / price - 1, "total_return": total - 1, "price_return": price - 1,
            "source": f"Project 2 adjusted closes ({ADJ_ROWS[1]} to {ADJ_ROWS[0]}) and {raw['source'].split('?')[0]}"}


def forward_return(fund, growth=None):
    """Expected return, percent a year: dividend yield + growth."""
    g = sv.TERMINAL_GROWTH if growth is None else growth
    return (dividend_yield(fund)["yield"] + g) * 100

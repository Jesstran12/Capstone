"""Checks of the hand-copied and fetched inputs against a second, independent source (docs/evidence/data-cards.md)."""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_MONTHS = {"2024-12", "2025-03", "2025-06", "2025-09", "2025-12", "2026-03", "2026-06", "2026-09"}


def _yahoo():
    with open(os.path.join(ROOT, "investment", "prices.csv")) as f:
        return list(csv.DictReader(f))


def _nasdaq_month_end(ticker):
    with open(os.path.join(ROOT, "data", "market", f"etf_close_{ticker}.json")) as f:
        closes = json.load(f)["closes"]
    out = {}
    for d in sorted(closes):
        out[d[:7]] = closes[d]           # last trading day of each month wins
    return out


def test_hand_copied_etf_prices_match_nasdaq():
    """prices.csv was copied from Yahoo by hand. Nasdaq's closes were fetched by code. On 2026-09-30 the two
    must agree exactly (no distribution since), and month-to-month returns must agree to 0.05 points except in
    the quarterly distribution months, where Yahoo's Adj Close is higher by about the distribution."""
    rows = _yahoo()
    for t in ("VTI", "VXUS"):
        nas = _nasdaq_month_end(t)
        sept = next(r for r in rows if r["date"] == "2026-09-01")
        assert float(sept[t]) == nas["2026-09"]
        checked = 0
        for a, b in zip(rows, rows[1:]):
            ma, mb = a["date"][:7], b["date"][:7]
            if mb > "2026-09" or ma not in nas or mb not in nas:
                continue
            gap = (float(b[t]) / float(a[t]) - 1 - (nas[mb] / nas[ma] - 1)) * 100
            if mb in DIST_MONTHS:
                assert 0 < gap < 2.0, (t, mb, gap)
            else:
                assert abs(gap) < 0.05, (t, mb, gap)
            checked += 1
        assert checked == 24


def test_nvda_xbrl_facts_match_project1_hand_entry():
    """The desk reads NVIDIA's FY2026 10-K from SEC XBRL by code; Project 1 typed the same lines from the 10-K
    by hand ($ millions, corporate/nvda_proforma.py and corporate/engine.py). They must agree."""
    with open(os.path.join(ROOT, "data", "desk", "facts", "NVDA.json")) as f:
        fy = next(y for y in json.load(f)["years"] if y["end"] == "2026-01-25")
    hand = {"revenue": 215938.0, "operating_income": 130387.0, "net_income": 120067.0, "da": 2843.0, "capex": 6042.0}
    for k, v in hand.items():
        assert fy[k] / 1e6 == v, (k, fy[k], v)

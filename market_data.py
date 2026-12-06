"""Morning Book, data layer: rates from FRED, filing lists from SEC EDGAR, VTI holdings from Vanguard.

SKELETON (2026-12-05). Every function below states its contract and raises NotImplementedError until it is
built; the acceptance tests are in tests/test_morning_book.py (skipped until then). Plan:
docs/morning-book-plan.md.

Rules, the same as desk_data.py:
  * code fetches every number; no model ever supplies a yield, a date or an item code
  * fetch once, cache under data/market/ (committed), so the app and tests run offline
  * nothing published or filed after the as-of date is returned
  * standard library only

Refresh: SEC_USER_AGENT="Name email" python market_data.py
Education, not investment advice.
"""
import os

import desk_data as dd

ROOT = os.path.dirname(os.path.abspath(__file__))
MARKET = os.path.join(ROOT, "data", "market")
AS_OF = dd.AS_OF                      # "2026-09-30", the system's as-of boundary
PUBLICATION_LAG_DAYS = 1              # FRED daily series: the value for day t is known on day t + 1 (as in P2)

FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
FRED_SERIES = {
    "DTB3": "3-month Treasury bill, secondary market rate (%)",
    "DGS10": "10-year Treasury constant maturity (%)",
    "T10Y2Y": "10-year minus 2-year Treasury (pp)",
    "BAMLC0A0CM": "ICE BofA US Corporate (investment grade) option-adjusted spread (pp)",
}

# 8-K item codes the Morning Book flags. The code reads them from EDGAR's `items` field; the AI never does.
WATCH_ITEMS = {
    "1.05": "Material cybersecurity incident",
    "2.02": "Results of operations (earnings release)",
    "2.06": "Material impairment",
    "4.02": "Non-reliance on previously issued financial statements",
    "5.02": "Departure or appointment of directors or officers",
}
FORMS = ("8-K", "10-Q", "10-K")

VTI_HOLDINGS_FILE = os.path.join(MARKET, "vti_holdings_2026-09-30.csv")   # saved by hand from Vanguard, with link


# ---------------------------------------------------------------- FRED
def fetch_fred(series, refresh=False):
    """[(date 'YYYY-MM-DD', value float)] for one FRED series, from data/market/fred_<series>.csv.

    refresh=True downloads FRED_CSV and rewrites the cache; FRED's '.' (no value) rows are dropped.
    Raises KeyError for a series not in FRED_SERIES.
    """
    raise NotImplementedError("market_data.fetch_fred: skeleton")


def value_known_at(series, as_of=AS_OF, lag_days=PUBLICATION_LAG_DAYS):
    """(observation date, value) of the latest observation published on or before as_of.

    An observation dated d counts as published on d + lag_days. Must agree with
    integration.dgs10_known_at for DGS10 at 2026-09-30 (5.26%, observed 2026-09-29).
    """
    raise NotImplementedError("market_data.value_known_at: skeleton")


# ---------------------------------------------------------------- SEC EDGAR
def fetch_submissions(ticker, refresh=False):
    """EDGAR submissions JSON for one ticker (dd.SEC_SUBMISSIONS), cached in data/market/sec_<ticker>.json.

    Needs SEC_USER_AGENT only when refresh=True; reuse dd._sec_headers() and dd's CIK lookup.
    """
    raise NotImplementedError("market_data.fetch_submissions: skeleton")


def filings_between(ticker, start, end=AS_OF, forms=FORMS):
    """Filings with start < filingDate <= end, newest first, as dicts:
    {ticker, form, filed, accession, items: ['5.02', '9.01'], watched: ['5.02'], url}.

    `items` is split from EDGAR's comma-separated field; `watched` keeps those in WATCH_ITEMS.
    Never returns a filing dated after `end`.
    """
    raise NotImplementedError("market_data.filings_between: skeleton")


def filing_text(filing, chars=20000):
    """Plain text of a filing's primary document (reuse dd._text), cached in data/market/text/."""
    raise NotImplementedError("market_data.filing_text: skeleton")


# ---------------------------------------------------------------- Vanguard
def vti_holdings(path=VTI_HOLDINGS_FILE):
    """{ticker: weight as a decimal} from the committed Vanguard holdings file. Weights must sum to about 1."""
    raise NotImplementedError("market_data.vti_holdings: skeleton")


def nvda_weight_in_vti(path=VTI_HOLDINGS_FILE):
    """NVDA's weight in VTI from the holdings file. Replaces the JUDGMENT integration.NVDA_IN_VTI = 0.065
    (repair R2). The decision memo's first reversal trigger fires below about 1%."""
    raise NotImplementedError("market_data.nvda_weight_in_vti: skeleton")


def main():
    """Refresh every cache: the FRED series, then submissions for dd.POOL."""
    raise NotImplementedError("market_data.main: skeleton")


if __name__ == "__main__":
    main()

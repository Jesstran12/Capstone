"""Morning Book: one screen that answers "is anything wrong today, what is close to wrong, what changed?"

SKELETON (2026-12-05). Contracts are below; each raises NotImplementedError until built. Acceptance tests:
tests/test_morning_book.py (skipped until then). Plan: docs/morning-book-plan.md.

Code computes every number on the page. The two AI pieces (what an 8-K says, the morning note) live in
ai_filings.py and pass a guard before they are shown.

    build(as_of, prev_as_of)  -> the whole page as one dict; app.py only lays it out
Education, not investment advice.
"""
import integration as ig      # noqa: F401  NVDA hand-off, base estimates, rate test
import client_mandate as cm   # noqa: F401  Project 2: RULES, measure, check
import process as pr          # noqa: F401  Project 2: estimate, judge, constrained_portfolio, trailing_12m
import market_data as md      # noqa: F401  FRED, EDGAR, Vanguard (cached)

AS_OF = md.AS_OF
NEAR_SHARE = 0.25             # a trigger is "near" when the distance left is within 25% of its threshold (judgment)
CALENDAR_FILE = "data/market/calendar.csv"   # date, event, source link; entered by hand
CALENDAR_DAYS = 10            # trading days ahead shown on the page
HOLDINGS = ("BIL", "VXUS", "VTI", "IEF", "LQD")
FILING_TICKERS = ("NVDA", "AAPL", "MSFT", "GOOGL", "AMZN", "META")   # NVDA plus the desk's largest VTI weights

STATUS = ("fired", "near", "clear", "not known")


# ---------------------------------------------------------------- panels
def mandate_headroom(weights, est, rules=None):
    """One row per rule M1-M7: {rule, text, measured, limit, room, passed}.

    room is how far the measure can move before the rule fails, in the rule's own units, positive = room left
    (M5: return - objective; M6: limit - loss_95; M7: worst_12m + limit; M3: reserve - minimum; M4: cap - equity).
    Known answer: Project 2's 65/0/0/20/15 has M5 room 6.54 - 6.50 = 0.04 pp.
    """
    raise NotImplementedError("morning_book.mandate_headroom: skeleton")


def bill_yield_breakeven(weights, est, rules=None):
    """The BIL return (percent a year) at which M5 just holds, with every other estimate unchanged:
    (objective - sum of the other funds' weight x return) / BIL weight. None if BIL's weight is 0.

    Compare with md.value_known_at('DTB3'): BIL's estimate in Project 2 is its past return, not today's yield,
    and the page must say which one it shows.
    """
    raise NotImplementedError("morning_book.bill_yield_breakeven: skeleton")


def rates_panel(as_of=AS_OF, prev_as_of=None):
    """{series: {label, observed, value, change}} for md.FRED_SERIES, values known at as_of.
    change is versus the value known at prev_as_of (None if prev_as_of is None)."""
    raise NotImplementedError("morning_book.rates_panel: skeleton")


def trigger_board(as_of=AS_OF, book=None):
    """One row per reversal trigger in docs/decision-memo.md section 5:
    {trigger, now, threshold, distance, status in STATUS, reverses_to, source}.

    Computed by code from the modules that own each number: NVDA weight in VTI (md.nvda_weight_in_vti, or the
    judgment until R2), desk look-through VTI estimate, NVDA price vs P1 base value, AI-read release figures
    (status "not known" until a guarded extraction exists), trailing 12-month return (pr.trailing_12m),
    risk-free gap (ig.shared_rate_test).
    """
    raise NotImplementedError("morning_book.trigger_board: skeleton")


def new_filings(as_of=AS_OF, since=None, tickers=FILING_TICKERS):
    """Filings for `tickers` with since < filed <= as_of (md.filings_between), watched items first.
    since defaults to 7 calendar days before as_of."""
    raise NotImplementedError("morning_book.new_filings: skeleton")


def calendar(as_of=AS_OF, days=CALENDAR_DAYS, path=CALENDAR_FILE):
    """Events from the committed calendar file dated after as_of, within `days` trading days."""
    raise NotImplementedError("morning_book.calendar: skeleton")


# ---------------------------------------------------------------- the page
def build(as_of=AS_OF, prev_as_of=None, weights=None):
    """The whole Morning Book as one dict:
    {as_of, prev_as_of, weights, verdict, headroom, bill_breakeven, rates, triggers, filings, calendar}.

    weights default to the system's current recommendation (the base-case look-through result).
    Uses only data published or filed on or before as_of. Runs offline on the committed caches.
    """
    raise NotImplementedError("morning_book.build: skeleton")


def what_changed(prev, book):
    """Differences between two build() results: rates that moved, rules whose room shrank, triggers whose
    status changed or whose distance shrank, filings that are new, weights or verdict that changed."""
    raise NotImplementedError("morning_book.what_changed: skeleton")


def main():
    """Print the Morning Book for AS_OF (text version of the app tab)."""
    raise NotImplementedError("morning_book.main: skeleton")


if __name__ == "__main__":
    main()

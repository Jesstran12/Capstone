"""Track record of the system: replay Project 2's search and mandate at every month-end, then score it.

SKELETON (2026-12-05). Evidence for Question 2 of the decision (approve / revise / defer / reject the
system). Plan: docs/morning-book-plan.md. Acceptance tests: tests/test_morning_book.py.

For each month-end m from START to END:
  1. rows = Project 2 prices up to and including m (nothing later; same rule as P2's asof.py)
  2. est = pr.estimate(rows); w = pr.constrained_portfolio(est); verdict = pr.judge(w, est)["verdict"]
  3. hold w for the next 12 months (fewer at the end of the sample, flagged) and record pr.realized(...)

Scope: the replay tests the investment component only. Project 1 and the desk cannot be replayed point-in-time
without each month's filings; the memo says so.
Education, not investment advice.
"""
import integration as ig      # noqa: F401  puts project2-portfolio on the import path
import process as pr          # noqa: E402  Project 2 engine, unchanged

START = "2023-11"             # first month with 24 months of returns behind it (P2 prices start 2021-11)
END = pr.LAST_COMPLETE_MONTH  # "2026-09"
HOLD_MONTHS = 12
MIN_HISTORY = 24


def months(start=START, end=END):
    """Month labels 'YYYY-MM' from start to end inclusive."""
    raise NotImplementedError("track_record.months: skeleton")


def run_month(month, rows_all=None):
    """{month, weights (percent), verdict, return_est, volatility, next_12m: pr.realized(...) or None,
    months_held, breached_loss_limit (next 12-month return below -10%)}. Uses no price after `month`
    to choose the weights."""
    raise NotImplementedError("track_record.run_month: skeleton")


def replay(start=START, end=END):
    """[run_month(m) for m in months(start, end)]"""
    raise NotImplementedError("track_record.replay: skeleton")


def summarize(runs):
    """{months, share_pass, breaches, mean_one_way_turnover (pr.one_way_turnover between consecutive months),
    largest_move} for the memo's track-record table."""
    raise NotImplementedError("track_record.summarize: skeleton")


def main():
    raise NotImplementedError("track_record.main: skeleton")


if __name__ == "__main__":
    main()

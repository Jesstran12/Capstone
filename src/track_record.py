"""Track record of the system: replay Project 2's search and mandate at every month-end, then score it.

Built 2026-12-05. Evidence for Question 2 of the decision (approve / revise / defer / reject the
system). Plan: docs/build-notes/morning-book-plan.md. Acceptance tests: tests/test_morning_book.py.

For each month-end m from START to END:
  1. rows = Project 2 prices up to and including m (nothing later; same rule as P2's asof.py)
  2. est = pr.estimate(rows); w = pr.constrained_portfolio(est); verdict = pr.judge(w, est)["verdict"]
  3. hold w for the next 12 months (fewer at the end of the sample, flagged) and record pr.realized(...)

Scope: the replay tests the investment component only. Project 1 and the desk cannot be replayed point-in-time
without each month's filings; the memo says so.
Education, not investment advice.
"""
import integration as ig      # noqa: F401  puts investment on the import path
import process as pr          # noqa: E402  Project 2 engine, unchanged

START = "2023-11"             # first month with 24 months of returns behind it (P2 prices start 2021-11)
END = pr.LAST_COMPLETE_MONTH  # "2026-09"
HOLD_MONTHS = 12
MIN_HISTORY = 24


def months(start=START, end=END):
    """Month labels 'YYYY-MM' from start to end inclusive."""
    y, m = map(int, start.split("-"))
    out = []
    while f"{y:04d}-{m:02d}" <= end:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _rows_all():
    rows, _ = pr.complete_rows(pr.validate_rows(pr.read_rows(ig.PRICES_FILE)))
    return rows


def run_month(month, rows_all=None):
    """{month, weights (percent), verdict, return_est, volatility, next_12m: pr.realized(...) or None,
    months_held, breached_loss_limit (next 12-month return below -10%)}. Uses no price after `month`
    to choose the weights."""
    rows_all = rows_all or _rows_all()
    past = [rows_all[0]] + [r for r in rows_all[1:] if r[0][:7] <= month]
    if len(past) - 2 < MIN_HISTORY:
        raise ValueError(f"{month}: fewer than {MIN_HISTORY} monthly returns before it")
    est = pr.estimate(past)
    w = pr.constrained_portfolio(est)
    j = pr.judge(w, est) if w is not None else None
    labels, monthly = pr.monthly_returns(rows_all)
    after = [r for lab, r in zip(labels, monthly) if lab > month][:HOLD_MONTHS]
    nxt = pr.realized(w, after) if (w is not None and len(after) >= 2) else None
    full = nxt is not None and len(after) == HOLD_MONTHS
    return {"month": month, "weights": None if w is None else [round(x * 100) for x in w],
            "verdict": j["verdict"] if j else "no mix passes",
            "return_est": j["measures"]["return"] if j else None,
            "volatility": j["measures"]["volatility"] if j else None,
            "next_12m": nxt, "months_held": len(after) if w is not None else 0, "full_year": full,
            "breached_loss_limit": (nxt["total_return"] < -pr.cm.RULES["loss_limit"]) if nxt else None}


def replay(start=START, end=END):
    """[run_month(m) for m in months(start, end)]"""
    rows = _rows_all()
    return [run_month(m, rows) for m in months(start, end)]


def summarize(runs):
    """{months, share_pass, breaches, mean_one_way_turnover (pr.one_way_turnover between consecutive months),
    largest_move} for the memo's track-record table."""
    passing = [r for r in runs if r["verdict"] == "PASS"]
    held = [r for r in runs if r["weights"] is not None]
    turns = [pr.one_way_turnover([x / 100 for x in a["weights"]], [x / 100 for x in b["weights"]])
             for a, b in zip(held, held[1:])]
    return {"months": len(runs), "share_pass": len(passing) / len(runs) if runs else None,
            "breaches": sum(1 for r in runs if r["breached_loss_limit"]),
            "scored_full_years": sum(1 for r in runs if r["full_year"]),
            "mean_one_way_turnover": sum(turns) / len(turns) if turns else None,
            "largest_move": max(turns) if turns else None,
            "worst_next_12m": min((r["next_12m"]["total_return"] for r in runs if r["full_year"]), default=None)}


def main():
    runs = replay()
    print("month    weights (BIL/IEF/LQD/VTI/VXUS)  verdict  est    next 12m (held)")
    for r in runs:
        n = r["next_12m"]
        nx = f"{n['total_return']:+6.2f}% ({r['months_held']})" if n else "-"
        w = " / ".join(str(x) for x in r["weights"]) if r["weights"] else "-"
        est = f"{r['return_est']:5.2f}" if r["return_est"] is not None else "  -  "
        print(f"{r['month']}  {w:<30}  {r['verdict']:<7}  {est}  {nx}")
    s = summarize(runs)
    print(f"\n{s['months']} months; PASS mix found in {s['share_pass']:.0%}; loss-limit breaches {s['breaches']} "
          f"({s['scored_full_years']} months with a full 12-month hold); mean one-way turnover "
          f"{s['mean_one_way_turnover']:.1f}%, largest {s['largest_move']:.1f}%; worst 12-month hold "
          f"{s['worst_next_12m']:+.2f}%")
    print("Scope: Project 2's search and mandate only. Education, not investment advice.")


if __name__ == "__main__":
    main()

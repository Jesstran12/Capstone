"""What a portfolio manager needs next to a verdict: how likely the verdict is to hold, and the trades.

pass_probability: Project 2's bootstrap (resample the 58 months with replacement, same seed), but the mix is
fixed and judged, not re-searched. Funds whose estimate is forward-looking (VTI from the look-through, and
VXUS when valued forward) keep that estimate; the rest are re-estimated from each resample. Risk measures
are recomputed from each resample; M7 uses the real history, as in Project 2.
trade_ticket: dollar trades from one mix to another, one-way turnover and cost at Project 2's 0.10%.
"""
import random

import integration as ig
import process as pr

FUNDS = ["BIL", "IEF", "LQD", "VTI", "VXUS"]


def pass_probability(mix_pct, fixed=None, runs=pr.BOOTSTRAP_RUNS, seed=pr.BOOTSTRAP_SEED):
    """Share of resampled histories in which the mix passes M5 and all seven rules. fixed: {fund: return %}."""
    est = ig.base_estimates()
    rng = random.Random(seed)
    monthly, tickers = est["monthly"], est["tickers"]
    m5 = allp = n = 0
    returns_m5 = []
    for _ in range(runs):
        sample = [monthly[rng.randrange(len(monthly))] for _ in monthly]
        try:
            e = pr.estimate_from_monthly(tickers, sample)
        except ZeroDivisionError:
            continue
        e = {**e, "monthly": monthly}
        r = list(e["returns"])
        for f, v in (fixed or {}).items():
            r[tickers.index(f)] = v
        e = pr.with_returns(e, r)
        j = pr.judge([w / 100 for w in mix_pct], e)
        n += 1
        ok = {c[0]: c[3] for c in j["checks"]}
        m5 += ok["M5"]
        allp += all(ok.values())
        returns_m5.append(j["measures"]["return"])
    returns_m5.sort()
    return {"runs": n, "p_m5": m5 / n, "p_all": allp / n,
            "return_p05": returns_m5[int(0.05 * n)], "return_p95": returns_m5[min(n - 1, int(0.95 * n))]}


def trade_ticket(old_pct, new_pct, reserve, cost_pct=pr.TRADE_COST):
    rows = []
    for f, a, b in zip(FUNDS, old_pct, new_pct):
        d = (b - a) / 100 * reserve
        rows.append({"Fund": f, "From %": a, "To %": b, "Trade $": round(d, 2),
                     "Action": "buy" if d > 0 else "sell" if d < 0 else "hold"})
    turnover = sum(max(0, b - a) for a, b in zip(old_pct, new_pct))
    traded = sum(abs(r["Trade $"]) for r in rows)
    return {"rows": rows, "turnover_pct": turnover, "traded": traded, "cost": traded * cost_pct / 100}

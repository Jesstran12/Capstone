"""What-if engine: rerun the desk and the mandate search under an investor's own assumptions.

Market-wide: risk-free shift, equity risk premium, terminal growth, RONIC, years for price to converge.
Per stock: a growth shift (every forecast year) and a margin shift, in percentage points.
Every stock in the basket, NVDA included, goes through the same desk engine here, so a change moves every
stock the same way; the baseline is computed the same way, so "base vs scenario" compares like with like.
Nothing is written; the committed decision is unchanged.
"""
import threading
from contextlib import contextmanager

import integration as ig
import process as pr
import stock_valuation as sv

DEFAULTS = {"rf_shift_bp": 0, "erp": sv.ERP, "terminal_growth": sv.TERMINAL_GROWTH, "ronic": sv.RONIC,
            "horizon": ig.HORIZON_YEARS}
_LOCK = threading.Lock()


@contextmanager
def _assumptions(erp, terminal_growth, ronic, cases=None):
    """The desk engine reads these module constants; set them for one run, then restore."""
    old = sv.ERP, sv.TERMINAL_GROWTH, sv.RONIC, sv.CASES
    sv.ERP, sv.TERMINAL_GROWTH, sv.RONIC = erp, terminal_growth, ronic
    if cases is not None:
        sv.CASES = cases
    try:
        yield
    finally:
        sv.ERP, sv.TERMINAL_GROWTH, sv.RONIC, sv.CASES = old


def run(ai=None, rf_shift_bp=0, erp=sv.ERP, terminal_growth=sv.TERMINAL_GROWTH, ronic=sv.RONIC,
        horizon=ig.HORIZON_YEARS, stock_shifts=None, tickers=None):
    """The desk, its look-through per case and the estimate set the mandate search used, under the assumptions.
    stock_shifts: {ticker: (growth_pp, margin_pp)}."""
    est = ig.base_estimates()
    rf_date, rf_val = sv.risk_free()
    rf = (rf_date, rf_val + rf_shift_bp / 10000)
    tickers = tickers or sv.dd.desk_tickers()
    base_cases = sv.CASES
    rows = []
    with _LOCK:
        for t in tickers:
            g, m = (stock_shifts or {}).get(t, (0.0, 0.0))
            cases = None
            if g or m:
                cases = {n: {**c, "growth": c["growth"] + g / 100, "margin": c["margin"] + m / 100}
                         for n, c in base_cases.items()}
            with _assumptions(erp, terminal_growth, ronic, cases):
                rows.append(sv.evaluate(t, est, (ai or {}).get(t), rf, horizon))
    w = sv.vti_weights(rows)
    for r in rows:
        r["vti_weight"] = w.get(r["ticker"])
    rows.sort(key=lambda r: -(r.get("market_cap") or 0))
    lt = {c: sv.look_through(rows, c, use_p1_for_nvda=False, est=est) for c in ("Low", "Base", "High")}
    return rows, lt


def estimates_with_vti(vti_return):
    """Project 2's estimate set with VTI's expected return replaced (for judging any mix the investor builds)."""
    est = ig.base_estimates()
    returns = list(est["returns"])
    returns[est["tickers"].index("VTI")] = vti_return
    return pr.with_returns(est, returns)


def judge_mix(weights_pct, vti_return):
    """Every mandate rule for a mix the investor sets, with VTI valued as in the scenario."""
    return pr.judge([w / 100 for w in weights_pct], estimates_with_vti(vti_return))

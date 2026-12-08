"""Stock desk, valuation layer: Project 1's method generalised to every stock in the desk.

Project 1 built a full three-statement model for one company. Twenty-odd companies cannot each get
one, so this engine keeps P1's valuation logic on SEC XBRL lines alone:

  FCFF_t = revenue_t x (operating margin x (1 - tax) - SBC rate) - (revenue_t - revenue_t-1) / sales-to-capital
  terminal cash flow = NOPAT_6 x (1 - g / RONIC)
  five explicit years, Gordon terminal value, WACC from CAPM, bridge EV + cash + securities - debt,
  diluted shares, low / base / high cases, a reverse DCF on the growth path, and the implied return
  ke + (value / price)^(1/H) - 1 that integration.py hands to the portfolio.

Differences from P1, on purpose: SBC is a cash cost here (P1 adds it back; P1's toggle shows the
cash-cost alternative), and the risk-free rate is the DGS10 value P2 holds for the September close,
so the desk does not repeat the shared-input failure found in integration.shared_rate_test().

Drivers come from `drivers` (code defaults from history) unless an admissible AI proposal is passed
in (ai_desk.py). Standard library only. Education, not investment advice.
"""
import json
import math
import os
import statistics

import desk_data as dd
import integration as ig
import market_data as md  # noqa: E402  repair R2: VTI holdings

DESK = dd.DESK
ERP = 0.0442                   # course convention (Week 5), the same ERP Project 1 uses
TERMINAL_GROWTH = 0.03
FINAL_YEAR_GROWTH = 0.04       # the default path fades linearly to this by year 5
KD_SPREAD = 0.01               # pre-tax cost of debt = rf + 1 pp (judgment; debt weights are small)
S2C_BOUNDS = (0.5, 5.0)        # sales-to-capital: revenue added per dollar of net capital spending
RONIC = 0.20                   # return on new invested capital after year 5 (judgment): terminal reinvestment = g / RONIC
GROWTH_BOUNDS = (-0.20, 0.60)  # any single year's growth, default or AI
MARGIN_BAND = 0.05             # AI margins must sit within the 5-year range +/- 5 pp
CASES = {"Low": dict(growth=-0.05, margin=-0.03, ke=0.01),
         "Base": dict(growth=0.0, margin=0.0, ke=0.0),
         "High": dict(growth=0.05, margin=0.015, ke=-0.01)}


# ---------------------------------------------------------------- inputs
def load(ticker):
    with open(os.path.join(DESK, "facts", f"{ticker}.json")) as f:
        facts = json.load(f)
    with open(os.path.join(DESK, "prices", f"{ticker}.json")) as f:
        prices = json.load(f)["closes"]
    return facts, prices


def risk_free():
    """(date, decimal): the DGS10 value already published at the September close (P2's rule)."""
    date, y = ig.dgs10_known_at()
    return date, y / 100


def month_end_closes(closes):
    out = {}
    for d, c in sorted(closes.items()):
        out[d[:7]] = c
    return out


def monthly_returns(closes, months):
    me = month_end_closes(closes)
    out = []
    for m in months:
        prev = ig.sr._shift(m, 1)
        out.append(me[m] / me[prev] - 1 if m in me and prev in me else None)
    return out


def beta(closes, est):
    """OLS beta of monthly returns on VTI's (P2's prices.csv) over P2's months, raw and Blume-adjusted."""
    vti = [row[est["tickers"].index("VTI")] for row in est["monthly"]]
    stock = monthly_returns(closes, est["months"])
    pairs = [(s, v) for s, v in zip(stock, vti) if s is not None]
    if len(pairs) < 36:
        return None
    s, v = zip(*pairs)
    ms, mv = statistics.mean(s), statistics.mean(v)
    b = sum((a - ms) * (c - mv) for a, c in zip(s, v)) / sum((c - mv) ** 2 for c in v)
    return {"raw": b, "blume": 0.67 * b + 0.33, "months": len(pairs)}


def historical_return(closes, months):
    """Mean monthly return x 12, percent: P2's convention on P2's months."""
    r = [x for x in monthly_returns(closes, months) if x is not None]
    return sum(r) / len(r) * 12 * 100


# ---------------------------------------------------------------- the default drivers (code, from history)
def _ratio(row, num, den="revenue"):
    return row[num] / row[den] if row.get(num) is not None and row.get(den) else None


def ebit(row):
    """Operating income, or pretax income + interest expense when the filer reports no operating line."""
    if row.get("operating_income") is not None:
        return row["operating_income"], "OperatingIncomeLoss"
    if row.get("pretax_income") is not None:
        return row["pretax_income"] + (row.get("interest_expense") or 0), "pretax income + interest expense (no operating line filed)"
    return None, "not found"


def history(facts):
    ys = facts["years"]
    rev = [y["revenue"] for y in ys]
    margins = [ebit(y)[0] / y["revenue"] for y in ys if ebit(y)[0] is not None and y.get("revenue")]
    recent = ys[-4:]
    net_capex = sum(max(0.0, (y.get("capex") or 0) - (y.get("da") or 0)) for y in recent[1:])
    added = recent[-1]["revenue"] - recent[0]["revenue"]
    s2c_raw = added / net_capex if net_capex > 0 else None
    sbc = [_ratio(y, "sbc") for y in ys[-3:] if _ratio(y, "sbc") is not None]
    last = ys[-1]
    tax = (last["income_tax"] / last["pretax_income"]) if last.get("income_tax") is not None and last.get("pretax_income") else None
    n = min(3, len(rev) - 1)
    cagr = (rev[-1] / rev[-1 - n]) ** (1 / n) - 1 if n > 0 and rev[-1 - n] > 0 else None
    return {"fiscal_years": [y["end"] for y in ys], "revenue": rev, "margins": margins,
            "margin_last": margins[-1] if margins else None, "margin_range": (min(margins), max(margins)) if margins else None,
            "ebit_basis": ebit(last)[1],
            "s2c_raw": s2c_raw, "s2c": min(max(s2c_raw if s2c_raw and s2c_raw > 0 else S2C_BOUNDS[1], S2C_BOUNDS[0]), S2C_BOUNDS[1]),
            "sbc": statistics.mean(sbc) if sbc else 0.0,
            "tax": min(max(tax, 0.10), 0.25) if tax is not None else 0.21, "tax_reported": tax, "cagr3": cagr}


def default_drivers(h):
    g1 = min(max(h["cagr3"] if h["cagr3"] is not None else FINAL_YEAR_GROWTH, GROWTH_BOUNDS[0]), GROWTH_BOUNDS[1])
    path = [g1 + (FINAL_YEAR_GROWTH - g1) * t / 4 for t in range(5)]
    return {"growth": path, "margin": h["margin_last"], "source": "code default: 3-year revenue CAGR fading to 4% by year 5; last fiscal year's operating margin"}


def check_drivers(d, h):
    """Problems with a driver set (used on AI proposals before they can replace the default)."""
    p = []
    g = d.get("growth")
    if not (isinstance(g, list) and len(g) == 5 and all(isinstance(x, (int, float)) for x in g)):
        return ["growth must be five numbers"]
    for i, x in enumerate(g):
        if not GROWTH_BOUNDS[0] <= x <= GROWTH_BOUNDS[1]:
            p.append(f"growth year {i + 1} = {x:.1%} outside {GROWTH_BOUNDS[0]:.0%} to {GROWTH_BOUNDS[1]:.0%}")
    m = d.get("margin")
    lo, hi = h["margin_range"]
    if not isinstance(m, (int, float)) or not lo - MARGIN_BAND <= m <= hi + MARGIN_BAND:
        p.append(f"margin {m!r} outside the filed 5-year range {lo:.1%} to {hi:.1%} +/- {MARGIN_BAND:.0%}")
    return p


# ---------------------------------------------------------------- one valuation
def value(facts, price, drivers, h, b, rf, shift=None):
    shift = shift or CASES["Base"]
    last = facts["years"][-1]
    ke = rf + b["blume"] * ERP + shift["ke"]
    shares = facts["shares"]["shares"]
    debt = last.get("debt_total")
    if debt is None:
        debt = (last.get("debt_current") or 0) + (last.get("debt_noncurrent") or 0)
    mcap = price * shares
    wd = debt / (mcap + debt)
    wacc = (1 - wd) * ke + wd * (rf + KD_SPREAD) * (1 - h["tax"])
    margin = drivers["margin"] + shift["margin"]
    rev, fcffs = last["revenue"], []
    for g in drivers["growth"]:
        new = rev * (1 + g + shift["growth"])
        reinvest = max(0.0, new - rev) / h["s2c"]          # capital needed to add the revenue
        fcffs.append(new * (margin * (1 - h["tax"]) - h["sbc"]) - reinvest)
        rev = new
    terminal_nopat = rev * (1 + TERMINAL_GROWTH) * (margin * (1 - h["tax"]) - h["sbc"])
    terminal_cf = terminal_nopat * (1 - TERMINAL_GROWTH / RONIC)
    if TERMINAL_GROWTH >= wacc or terminal_cf <= 0:
        return {"per_share": None, "wacc": wacc, "ke": ke, "fcffs": fcffs,
                "refused": "terminal growth at or above WACC" if TERMINAL_GROWTH >= wacc else "terminal cash flow not positive"}
    pv = sum(f / (1 + wacc) ** (t + 1) for t, f in enumerate(fcffs))
    tv = terminal_cf / (wacc - TERMINAL_GROWTH)
    pv_tv = tv / (1 + wacc) ** 5
    ev = pv + pv_tv
    cash = (last.get("cash") or 0) + (last.get("securities") or 0)
    equity = ev + cash - debt
    return {"per_share": equity / shares, "wacc": wacc, "ke": ke, "ev": ev, "equity": equity, "cash": cash, "debt": debt,
            "terminal_share": pv_tv / ev, "fcffs": fcffs, "margin": margin, "refused": None,
            "bridge_ok": abs(ev + cash - debt - equity) < 1e-6}


FIN_CASES = {"Low": dict(roe=-0.02, ke=0.01), "Base": dict(roe=0.0, ke=0.0), "High": dict(roe=0.015, ke=-0.01)}


def value_financial(facts, price, b, rf, shift=None, roe=None):
    """Excess-return model for a bank (Damodaran): equity = book value + PV of (ROE - cost of equity) x book
    value. Book grows at the terminal rate; ROE = average of the last three years (net income / equity), held
    for five years and after. Book value includes preferred equity (small for the banks covered)."""
    shift = shift or FIN_CASES["Base"]
    ys = [y for y in facts["years"] if y.get("net_income") is not None and y.get("equity")]
    roe = (sum(y["net_income"] / y["equity"] for y in ys[-3:]) / len(ys[-3:]) if roe is None else roe) + shift["roe"]
    ke = rf + b["blume"] * ERP + shift["ke"]
    g, bv = TERMINAL_GROWTH, ys[-1]["equity"]
    if g >= ke:
        return {"per_share": None, "ke": ke, "refused": "terminal growth at or above the cost of equity", "roe": roe}
    pv, book = 0.0, bv
    for t in range(1, 6):
        pv += (roe - ke) * book / (1 + ke) ** t
        book *= 1 + g
    tv = (roe - ke) * book / (ke - g) / (1 + ke) ** 5
    equity = bv + pv + tv
    return {"per_share": equity / facts["shares"]["shares"], "ke": ke, "wacc": ke, "roe": roe, "book": bv,
            "excess_pv": pv + tv, "refused": None if equity > 0 else "equity value not positive"}


def evaluate_financial(out, facts, closes, est, rf_val, horizon):
    price = out["price"]
    b = beta(closes, est)
    if b is None:
        return {**out, "reason": "36 months of prices not available"}
    cases = {}
    for name, shift in FIN_CASES.items():
        v = value_financial(facts, price, b, rf_val, shift)
        cases[name] = {**v, "implied_return": None if not v["per_share"] or v["per_share"] <= 0
                       else ig.implied_return(v["per_share"], price, v["ke"], horizon) * 100}
    base = cases["Base"]
    # ROE the price needs (reverse model), by bisection
    lo, hi = -0.10, 0.60
    f = lambda r: (value_financial(facts, price, b, rf_val, None, r)["per_share"] or -1e18) - price   # noqa: E731
    need = None
    if f(lo) * f(hi) < 0:
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(lo) * f(mid) > 0 else (lo, mid)
        need = (lo + hi) / 2
    h = {"margins": [], "s2c": None, "sbc": 0.0, "tax": 0.0, "margin_last": None}
    return {**out, "covered": base["per_share"] is not None and base["per_share"] > 0, "reason": base["refused"],
            "model": "excess return (bank)", "history": h, "beta": b, "cases": cases, "ai_problems": None,
            "drivers": {"source": f"excess-return model: ROE {base['roe']:.1%} (3-year average) vs cost of equity "
                                  f"{base['ke']:.1%}", "growth": [TERMINAL_GROWTH] * 5, "margin": base["roe"]},
            "reverse_growth_shift": None, "roe_needed": need,
            "upside": None if not base["per_share"] else base["per_share"] / price - 1}


def reverse_growth(facts, price, drivers, h, b, rf, lo=-0.30, hi=0.60):
    """Growth shift (added to every year) at which value = price; None if not reachable in [lo, hi]."""
    def f(s):
        v = value(facts, price, drivers, h, b, rf, {"growth": s, "margin": 0.0, "ke": 0.0})["per_share"]
        return None if v is None else v - price
    flo, fhi = f(lo), f(hi)
    if flo is None or fhi is None or flo * fhi > 0:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        fm = f(mid)
        if fm is None or flo * fm > 0:
            lo, flo = mid, fm if fm is not None else flo
        else:
            hi = mid
    return (lo + hi) / 2


def evaluate(ticker, est=None, ai_drivers=None, rf=None, horizon=ig.HORIZON_YEARS, price_at=None):
    """Everything the desk shows for one stock. `ai_drivers`: an admissible AI proposal, or None.
    price_at: (date, price) to value the stock at another date's price (the AI analyst's as-of date)."""
    est = est or ig.base_estimates()
    rf_date, rf_val = rf or risk_free()
    facts, closes = load(ticker)
    price_date = max(closes)
    price = closes[price_date]
    if price_at:
        price_date, price = price_at
    out = {"ticker": ticker, "company": facts["company"], "price": price, "price_date": price_date,
           "rf": rf_val, "rf_date": rf_date, "covered": False}
    if dd.is_financial(ticker, facts):
        if not facts.get("shares"):
            return {**out, "reason": "bank: no total share count in XBRL"}
        out["shares"] = facts["shares"]
        out["market_cap"] = price * facts["shares"]["shares"]
        out["hist_return"] = historical_return(closes, est["months"])
        return evaluate_financial(out, facts, closes, est, rf_val, horizon)
    if not facts.get("shares"):
        return {**out, "reason": "no total share count in XBRL (multi-class shares reported only by class)"}
    out["shares"] = facts["shares"]
    out["market_cap"] = price * facts["shares"]["shares"]
    out["hist_return"] = historical_return(closes, est["months"])
    h = history(facts)
    b = beta(closes, est)
    if h["margin_last"] is None or b is None:
        return {**out, "history": h, "reason": "operating margin or 36 months of prices not available"}
    base_drivers = default_drivers(h)
    ai_problems = None
    if ai_drivers is not None:
        ai_problems = check_drivers(ai_drivers, h)
        if not ai_problems:
            base_drivers = {**ai_drivers, "source": "AI proposal, admitted by the guard"}
    cases = {}
    for name, shift in CASES.items():
        v = value(facts, price, base_drivers, h, b, rf_val, shift)
        cases[name] = {**v, "implied_return": None if v["per_share"] is None or v["per_share"] <= 0
                       else ig.implied_return(v["per_share"], price, v["ke"], horizon) * 100}
    base = cases["Base"]
    return {**out, "covered": base["per_share"] is not None, "reason": base["refused"],
            "history": h, "beta": b, "drivers": base_drivers, "ai_problems": ai_problems, "cases": cases,
            "reverse_growth_shift": reverse_growth(facts, price, base_drivers, h, b, rf_val),
            "upside": None if base["per_share"] is None else base["per_share"] / price - 1}


# ---------------------------------------------------------------- the desk
def vti_weights(results, nvda_weight=None):
    """Each stock's weight in VTI.

    nvda_weight=None (the decision): from VTI's N-PORT holdings filed on or before the as-of date (repair R2),
    Alphabet's two classes summed because the desk values all of Alphabet's shares; any stock the file lacks,
    and every stock while the file is not committed, falls back to market caps scaled to NVDA's weight.
    nvda_weight given (the app's sensitivity slider): market caps scaled so NVDA carries that weight."""
    if nvda_weight is None:
        try:
            h = md.vti_holdings()
        except FileNotFoundError:
            h = None
        if h is not None:
            h = {**h, "GOOGL": h.get("GOOGL", 0.0) + h.get("GOOG", 0.0)}
            scaled = _cap_weights(results, h["NVDA"])
            out = {}
            for r in results:
                if r.get("market_cap"):
                    w = h.get(r["ticker"])
                    if w is None:
                        w = md.weight_by_name(r["company"])
                    out[r["ticker"]] = scaled[r["ticker"]] if w is None else w
            return out
        nvda_weight = ig.NVDA_IN_VTI
    return _cap_weights(results, nvda_weight)


def _cap_weights(results, nvda_weight):
    """Market caps scaled so NVDA carries `nvda_weight` (float adjustment ignored)."""
    nv = next((r for r in results if r["ticker"] == "NVDA" and r.get("market_cap")), None)
    if nv is None:
        raise ValueError("NVDA must be in the desk to anchor the weights")
    total = nv["market_cap"] / nvda_weight
    return {r["ticker"]: r["market_cap"] / total for r in results if r.get("market_cap")}


def desk(tickers=None, ai=None, est=None):
    """Evaluate every stock. `ai`: {ticker: admissible driver proposal}."""
    est = est or ig.base_estimates()
    rf = risk_free()
    tickers = tickers or dd.desk_tickers()
    results = [evaluate(t, est, (ai or {}).get(t), rf) for t in tickers]
    w = vti_weights(results)
    for r in results:
        r["vti_weight"] = w.get(r["ticker"])
    return sorted(results, key=lambda r: -(r.get("market_cap") or 0))


def main(ai=None):
    rows = desk(ai=ai)
    print("rev g = growth shift (pp, every year) the price needs; n/r = not reachable within +60 pp")
    print(f"{'':6}{'mcap bn':>9}{'VTI w':>7}{'price':>9}{'value':>9}{'low':>8}{'high':>8}{'beta':>6}{'ke':>6}{'hist %':>8}{'impl %':>8}{'rev g':>7}")
    for r in rows:
        if not r["covered"]:
            print(f"{r['ticker']:6} not covered: {r.get('reason')}")
            continue
        c = r["cases"]
        print(f"{r['ticker']:6}{r['market_cap'] / 1e9:9.0f}{r['vti_weight'] * 100:7.2f}{r['price']:9.2f}{c['Base']['per_share']:9.2f}"
              f"{(c['Low']['per_share'] or float('nan')):8.2f}{(c['High']['per_share'] or float('nan')):8.2f}{r['beta']['blume']:6.2f}"
              f"{c['Base']['ke'] * 100:6.1f}{r['hist_return']:8.1f}{c['Base']['implied_return']:8.1f}"              + (f"{r['reverse_growth_shift'] * 100:+7.1f}" if r['reverse_growth_shift'] is not None else "    n/r"))


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- the hand-off to the portfolio
def look_through(results, case="Base", use_p1_for_nvda=True, est=None, include_financials=False):
    """VTI's estimate with every covered stock's history swapped for its implied return, then the
    mandate search. NVDA uses Project 1's full model unless `use_p1_for_nvda` is False."""
    import process as pr
    est = est or ig.base_estimates()
    p1 = {c["case"]: c for c in ig.nvda_handoff()["cases"]} if use_p1_for_nvda else {}
    swaps, covered_w = [], 0.0
    for r in results:
        if not r.get("covered") or r.get("vti_weight") is None:
            continue
        if r.get("model") and not include_financials:      # banks: valued and shown, not yet in the decision
            continue
        impl = p1[case]["implied_return"] if r["ticker"] == "NVDA" and p1 else r["cases"][case]["implied_return"]
        if impl is None:
            continue
        swaps.append({"ticker": r["ticker"], "weight": r["vti_weight"], "hist": r["hist_return"], "implied": impl,
                      "contribution": r["vti_weight"] * (impl - r["hist_return"])})
        covered_w += r["vti_weight"]
    i = est["tickers"].index("VTI")
    returns = list(est["returns"])
    returns[i] += sum(s["contribution"] for s in swaps)
    e = pr.with_returns(est, returns)
    w = pr.constrained_portfolio(e)
    judged = pr.judge(w, e) if w is not None else None
    return {"case": case, "covered_weight": covered_w, "swaps": swaps, "vti_hist": est["returns"][i], "vti_new": returns[i],
            "weights": None if w is None else [round(x * 100) for x in w],
            "verdict": judged["verdict"] if judged else "no mix passes",
            "return": judged["measures"]["return"] if judged else None,
            "volatility": judged["measures"]["volatility"] if judged else None}

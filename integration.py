"""Capstone integration layer: the corporate component (Project 1, NVDA valuation) hands a
material input to the investment component (Project 2, Riverbend mandate).

    corporate side   project1-nvda/analysis.py  -> NVDA value per share, low / base / high, cost of equity
    hand-off         nvda_handoff()              -> implied NVDA return over the horizon, by case
    investment side  vti_with_nvda_view()        -> VTI return estimate with its NVDA slice replaced
                     run_integrated()            -> constrained search + mandate verdict under each case
    cross-component  contradiction_test()        -> P1 says "do not initiate"; P2 holds NVDA through VTI
                     shared_rate_test()          -> P1's risk-free rate vs the DGS10 value P2 holds

Every number is computed by the two projects' own engines; this file only connects them.
Standard library only. Education, not investment advice.
Run: python3 integration.py
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.join(ROOT, "project1-nvda")
P2 = os.path.join(ROOT, "project2-portfolio")
# Project 2 first: both folders hold a lab file named portfolio.py, and only Project 2's engine imports it.
for path in (P1, P2):
    if path not in sys.path:
        sys.path.insert(0, path)

import analysis as p1          # noqa: E402  Project 1: run_analysis()
import engine as p1e           # noqa: E402
import client_mandate as cm    # noqa: E402  Project 2
import process as pr           # noqa: E402
import signal_rule as sr       # noqa: E402

# ---------------------------------------------------------------- editable inputs (the hand-off)
HORIZON_YEARS = 5              # P1's holding period is three to five years; the gap is assumed to close by the end
NVDA_IN_VTI_JUDGMENT = 0.065   # the labelled judgment, used only until VTI's holdings file is committed
NVDA_PRICES = os.path.join(P1, "src", "beta_prices", "NVDA_2021-09-24_2026-09-24_nasdaq_historical_raw.json")
PRICES_FILE = os.path.join(P2, "prices.csv")
DGS10_FILE = os.path.join(P2, "data", "dgs10.csv")
RATE_TOLERANCE = 0.0025        # 25 bp: the most the two components' risk-free rates may differ
ALIGN_RISK_FREE = True         # the capstone values NVDA at the DGS10 rate P2 holds, not P1's 5.00% convention
ALIGN_TERMINAL = True          # repair R1: NVDA's terminal reinvestment = g / RONIC, the desk's rule, not P1's FY2031
                               # reinvestment (an implied 118% return on retained cash). P1's engine is not edited.
TERMINAL_RONIC = 0.20          # must equal stock_valuation.RONIC (tests check); return on new capital after FY2031
# ---------------------------------------------------------------- end of inputs

import market_data as md       # noqa: E402  repair R2: VTI's holdings from Vanguard's N-PORT


def _nvda_in_vti():
    """NVDA's weight in VTI from the latest N-PORT filed on or before the as-of date (period 2026-06-30), or the
    labelled judgment while that file is not committed. Never the September report: it was filed after the as-of."""
    try:
        return md.nvda_weight_in_vti(), "VTI N-PORT, period {period}, filed {filed}".format(**md.holdings_source())
    except FileNotFoundError:
        return NVDA_IN_VTI_JUDGMENT, f"judgment ({md.DECISION_PERIOD} holdings file not yet fetched)"


NVDA_IN_VTI, NVDA_IN_VTI_SOURCE = _nvda_in_vti()


# ---------------------------------------------------------------- corporate side
def corporate(full=True):
    """Project 1's analysis at its base inputs (the cases need the full run)."""
    return p1.run_analysis(full=full)


def implied_return(value, price, cost_of_equity, horizon=HORIZON_YEARS):
    """Annual return (decimal) to a holder who earns the cost of equity on value while the price
    converges to value over `horizon` years: ke + (value / price)^(1/H) - 1."""
    return cost_of_equity + (value / price) ** (1 / horizon) - 1


def rate_gap():
    """DGS10 known at the September close minus P1's risk-free convention (decimal)."""
    return dgs10_known_at()[1] / 100 - p1e.MARKET["rf"]


def terminal_value_per_share(v, ronic=None):
    """Per-share value of one P1 valuation `v` with its terminal cash flow rebuilt; nothing else changes.

    ronic=None: P1's own rule, FCFF_FY2031 x (1 + g), which reproduces v["per_share"] (a test checks).
    ronic given (repair R1): NOPAT_FY2031 x (1 + g) x (1 - g / ronic) + SBC add-back_FY2031 x (1 + g), the desk's
    reinvestment rule with P1's own NOPAT, SBC treatment, WACC, g, discounting and bridge.
    """
    d, last = v["dcf"], v["fcff_rows"][-1]
    g, wacc = v["assumptions"]["terminal_growth"], v["wacc"]["wacc"]
    if ronic is None:
        terminal_cf = last["fcff"] * (1 + g)
    else:
        terminal_cf = last["nopat"] * (1 + g) * (1 - g / ronic) + last["sbc_addback"] * (1 + g)
    pv_terminal = terminal_cf / (wacc - g) * d["discount_factors"][-1]
    ev = d["pv_explicit"] + pv_terminal
    equity = ev + d["cash"] + d["other_assets"] - d["debt"]
    return {"per_share": equity / d["shares"], "terminal_share": pv_terminal / ev, "terminal_cf": terminal_cf}


def nvda_handoff(res=None, aligned=ALIGN_RISK_FREE, terminal=ALIGN_TERMINAL):
    """The material input: NVDA's value and implied annual return under each P1 case.

    aligned=True (the capstone): every case's cost of equity moves by the gap between P1's 5.00% and the
    DGS10 rate P2 holds (CAPM at a fixed ERP: ke moves one-for-one with rf), each case a full P1 rerun with
    its checks. aligned=False: P1's rate as submitted.
    terminal=True (repair R1): the terminal value uses reinvestment g / TERMINAL_RONIC, as the desk does for
    every other stock; terminal=False: P1's own terminal. aligned=False, terminal=False is P1 exactly as
    submitted. P1's engine and its own record are unchanged; "p1_value" keeps P1's own terminal for comparison.
    """
    res = res or corporate()
    price = res["price"]
    gap = rate_gap() if aligned else 0.0
    out = []
    for c in p1e.CASES:
        inputs = {**c["inputs"]}
        ke = {**p1e.BASE_INPUTS, **inputs}["cost_of_equity"] + gap
        inputs["cost_of_equity"] = ke
        v = p1e.valuation(inputs)
        r1 = terminal_value_per_share(v, TERMINAL_RONIC if terminal else None)
        value = r1["per_share"] if terminal else v["per_share"]
        out.append({"case": c["name"].split(" ")[0], "value": value, "p1_value": v["per_share"], "price": price,
                    "cost_of_equity": ke * 100, "implied_return": implied_return(value, price, ke) * 100,
                    "terminal_share": r1["terminal_share"], "p1_terminal_share": v["dcf"]["terminal_share"],
                    "valid": v["valid"]})
    action, _ = p1._committee_action(price, *(c["value"] for c in out))
    return {"price": price, "as_of": res["decision"]["valuation_date"], "action": action,
            "horizon_years": HORIZON_YEARS, "cases": out, "rate_aligned": aligned, "rate_gap_bp": gap * 1e4,
            "terminal_aligned": terminal, "terminal_ronic": TERMINAL_RONIC if terminal else None,
            "risk_free": (p1e.MARKET["rf"] + gap) * 100}


# ---------------------------------------------------------------- NVDA history on Project 2's window
def nvda_month_end_closes(path=NVDA_PRICES):
    """{YYYY-MM: (date, close)} from the cached Nasdaq file (split-adjusted closes)."""
    with open(path) as f:
        rows = json.load(f)["data"]["tradesTable"]["rows"]
    out = {}
    for r in sorted(rows, key=lambda r: dt.datetime.strptime(r["date"], "%m/%d/%Y")):
        day = dt.datetime.strptime(r["date"], "%m/%d/%Y").date()
        out[day.strftime("%Y-%m")] = (day.isoformat(), float(r["close"].strip("$").replace(",", "")))
    return out


def nvda_historical_return(months):
    """NVDA's return estimate on the same months and convention as Project 2 (mean monthly x 12, %).
    `months` are P2's return labels (YYYY-MM). Returns (estimate %, note on the last close used)."""
    closes = nvda_month_end_closes()
    rets = []
    for m in months:
        prev = sr._shift(m, 1)
        if m not in closes or prev not in closes:
            raise ValueError(f"no NVDA close for {m} or {prev}")
        rets.append(closes[m][1] / closes[prev][1] - 1)
    return sum(rets) / len(rets) * 12 * 100, closes[months[-1]][0]


# ---------------------------------------------------------------- investment side
def base_estimates():
    rows_all = pr.validate_rows(pr.read_rows(PRICES_FILE))
    rows, _ = pr.complete_rows(rows_all)
    return pr.estimate(rows)


def vti_with_nvda_view(est, nvda_return, nvda_hist, weight=NVDA_IN_VTI):
    """VTI's estimate with the NVDA slice swapped from its history to the DCF view (both in %)."""
    i = est["tickers"].index("VTI")
    returns = list(est["returns"])
    returns[i] = returns[i] + weight * (nvda_return - nvda_hist)
    return pr.with_returns(est, returns)


def look_through(weights_pct, tickers, weight=NVDA_IN_VTI):
    """Percent of the reserve held in NVDA through VTI."""
    return weights_pct[tickers.index("VTI")] * weight


def run_integrated(handoff=None, est=None, weight=NVDA_IN_VTI):
    """The constrained search and the mandate verdict, once on history and once per P1 case."""
    handoff = handoff or nvda_handoff()
    est = est or base_estimates()
    hist, last_close = nvda_historical_return(est["months"])
    vti = est["tickers"].index("VTI")
    rows = []
    for label, nvda_ret in [("History only (Project 2 as submitted)", hist)] + \
            [(f"P1 {c['case']} case", c["implied_return"]) for c in handoff["cases"]]:
        e = vti_with_nvda_view(est, nvda_ret, hist, weight)
        w = pr.constrained_portfolio(e)
        judged = pr.judge(w, e) if w is not None else None
        rows.append({"run": label, "nvda_return": nvda_ret, "vti_return": e["returns"][vti],
                     "weights": None if w is None else [round(x * 100) for x in w],
                     "verdict": judged["verdict"] if judged else "no mix passes",
                     "return": judged["measures"]["return"] if judged else None,
                     "volatility": judged["measures"]["volatility"] if judged else None,
                     "nvda_look_through": None if w is None else look_through([x * 100 for x in w], est["tickers"], weight)})
    return {"nvda_hist_return": hist, "nvda_last_close": last_close, "nvda_in_vti": weight * 100,
            "vti_hist_return": est["returns"][vti], "runs": rows}


# ---------------------------------------------------------------- cross-component tests
def contradiction_test(handoff=None, integrated=None):
    """P1 says do not initiate NVDA; P2's portfolio holds it through VTI. Does the mandate verdict
    survive the P1 low case as a return estimate, and as an instant price shock to the low-case value?"""
    handoff = handoff or nvda_handoff()
    integrated = integrated or run_integrated(handoff)
    base = integrated["runs"][0]
    low = next(c for c in handoff["cases"] if c["case"] == "Low")
    shock = low["value"] / handoff["price"] - 1                     # NVDA falls to the P1 low-case value
    held = base["nvda_look_through"] or 0.0
    low_run = next(r for r in integrated["runs"] if r["run"] == "P1 Low case")
    return {
        "p1_action": handoff["action"],
        "p2_nvda_look_through_pct": held,
        "contradiction": held > 0 and "not initiate" in handoff["action"].lower(),
        "low_case_shock_pct": shock * 100,
        "portfolio_loss_from_shock_pct": held * shock,               # percent of the reserve
        "loss_limit_pct": cm.RULES["loss_limit"],
        "verdict_under_low_case": low_run["verdict"],
        "weights_under_low_case": low_run["weights"],
        "survives": low_run["verdict"] == "PASS",
    }


def dgs10_known_at(month="2026-09", path=DGS10_FILE):
    """(date, yield %) of the DGS10 value already published at the close of `month` (P2's rule)."""
    return sr.known_at_month_end(sr.read_dgs10(path))[month]


def shared_rate_test(tolerance=RATE_TOLERANCE, aligned=ALIGN_RISK_FREE):
    """Shared input: the risk-free rate. P1 as submitted prices NVDA at a course-convention 5.00%; P2 and
    the desk hold the published DGS10. The test fails if the rate the integrated system uses for NVDA
    differs from DGS10 by more than the tolerance. It also reports the as-submitted gap and its effect."""
    p1_rf = p1e.MARKET["rf"]
    date, y = dgs10_known_at()
    gap = y / 100 - p1_rf
    used = p1_rf + (gap if aligned else 0.0)
    base = p1e.valuation({})
    moved = p1e.valuation({"cost_of_equity": p1e.BASE_INPUTS["cost_of_equity"] + gap})
    return {"p1_rf": p1_rf * 100, "dgs10_date": date, "dgs10": y, "gap_bp": gap * 1e4,
            "system_rf": used * 100, "system_gap_bp": (y / 100 - used) * 1e4,
            "fails": abs(y / 100 - used) > tolerance, "fails_as_submitted": abs(gap) > tolerance,
            "value_at_p1_rf": base["per_share"], "value_at_dgs10": moved["per_share"],
            "action_changes": (moved["per_share"] or 0) >= p1e.MARKET["price"]}


def main():
    h = nvda_handoff()
    print(f"Corporate side: NVDA ${h['price']:.2f} as of {h['as_of']} -> {h['action']} "
          f"(P1 cases rerun at the DGS10 risk-free rate {h['risk_free']:.2f}%, +{h['rate_gap_bp']:.0f} bp on every cost of equity)")
    if h["terminal_aligned"]:
        print(f"  (terminal reinvestment g / RONIC at RONIC {h['terminal_ronic']:.2f}, as on the desk: repair R1)")
    for c in h["cases"]:
        print(f"  {c['case']:<5} value ${c['value']:7.2f}  ke {c['cost_of_equity']:.1f}%  implied return {c['implied_return']:+.2f}% a year"
              f"  [P1 terminal ${c['p1_value']:.2f}; terminal share {c['p1_terminal_share'] * 100:.1f}% -> {c['terminal_share'] * 100:.1f}%]")
    it = run_integrated(h)
    print(f"\nNVDA history on P2's window: {it['nvda_hist_return']:.2f}% a year (last close {it['nvda_last_close']}); "
          f"NVDA in VTI {it['nvda_in_vti']:.2f}% ({NVDA_IN_VTI_SOURCE}); VTI history {it['vti_hist_return']:.2f}%")
    for r in it["runs"]:
        w = "no mix passes" if r["weights"] is None else " / ".join(map(str, r["weights"]))
        print(f"  {r['run']:<40} VTI {r['vti_return']:5.2f}%  {w:<22} {r['verdict']}"
              + ("" if r["nvda_look_through"] is None else f"  NVDA look-through {r['nvda_look_through']:.2f}%"))
    c = contradiction_test(h, it)
    print(f"\nContradiction: {c['contradiction']} | look-through {c['p2_nvda_look_through_pct']:.2f}% | "
          f"low-case shock {c['low_case_shock_pct']:.1f}% costs the reserve {c['portfolio_loss_from_shock_pct']:.2f}% | "
          f"verdict under low case {c['verdict_under_low_case']}")
    s = shared_rate_test()
    print(f"Shared rate: system uses {s['system_rf']:.2f}% for NVDA vs DGS10 {s['dgs10']:.2f}% ({s['dgs10_date']}) -> "
          f"{'FAIL' if s['fails'] else 'pass'}. P1 as submitted used {s['p1_rf']:.2f}% (gap {s['gap_bp']:.0f} bp, "
          f"{'FAIL' if s['fails_as_submitted'] else 'pass'}); aligning moves its base value ${s['value_at_p1_rf']:.2f} -> ${s['value_at_dgs10']:.2f}")

    import ai_desk as ad            # the stock desk (imports this module, so loaded here)
    import stock_valuation as sv
    admitted = ad.admitted_drivers([t for t in sv.dd.POOL if os.path.exists(os.path.join(sv.DESK, "facts", f"{t}.json"))], live=False)
    print(f"\nStock desk: VTI's largest holdings, AI drivers admitted for {len(admitted)} (cached or live runs only)")
    sv.main(ai=admitted)
    rows = sv.desk(ai=admitted)
    for case in ("Low", "Base", "High"):
        x = sv.look_through(rows, case)
        print(f"  Look-through {case:<4}: {x['covered_weight'] * 100:.1f}% of VTI valued; VTI {x['vti_hist']:.2f}% -> {x['vti_new']:.2f}%; "
              f"{' / '.join(map(str, x['weights'])) if x['weights'] else 'no mix passes'} {x['verdict']}")


if __name__ == "__main__":
    main()

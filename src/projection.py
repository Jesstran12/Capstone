"""Five-year projection of a portfolio: low / base / high, gross and net of costs, and the reserve after payouts.

Return and risk come from the same estimate sets the decision uses (ai_analyst.estimates):
  forward   VTI from the desk's look-through, VXUS dividend yield + growth, stocks at their implied return,
            BIL / IEF / LQD on their history (the decision's basis)
  history   every holding on its own past return over Project 2's 58 months (the basis Project 2 used)
Cases: with mu = ln(1 + r) and sigma the portfolio volatility, the base path is (1 + r)^t and the low / high paths
are exp(mu t -/+ 1.645 sigma sqrt(t)), the 5th and 95th percentile of a lognormal outcome.
Costs: each fund's expense ratio (approximate published figures, editable) plus yearly rebalancing at Project 2's
0.10% trading cost on the turnover the weights needed historically (process.rebalance_turnover).
The reserve pays its 4% spending rate at each year end; the objective path compounds at 6.5% less the same payout.
Not modelled: taxes (the reserve is tax-exempt), dividends paid out rather than reinvested, any trading beyond
yearly rebalancing. A projection is a planning aid, not a forecast. Education, not investment advice.
"""
import math

import ai_analyst as aa
import client_mandate as cm
import integration as ig
import process as pr

YEARS = 5
Z = 1.645
# approximate published expense ratios, percent a year (verify on each fund's page before relying on them)
EXPENSE = {"BIL": 0.1356, "IEF": 0.15, "LQD": 0.14, "VTI": 0.03, "VXUS": 0.05}


def estimates_for(weights, basis):
    """Estimate set covering every holding in `weights` ({ticker: percent})."""
    stocks = [t for t in weights if t not in aa.FUNDS]
    vals = {t: aa.stock(t)["result"] for t in stocks}
    if basis == "forward":
        return aa.estimates({t: vals[t]["cases"]["Base"]["implied_return"] for t in stocks}, vxus_forward=True)
    base = ig.base_estimates()
    e = aa.estimates({t: vals[t]["hist_return"] for t in stocks}, vxus_forward=False)
    returns = list(base["returns"]) + [vals[t]["hist_return"] for t in stocks]      # VTI back on its history too
    return pr.with_returns(e, returns)


def annual_costs(weights, est, expense=None, trade_cost=pr.TRADE_COST):
    expense = EXPENSE if expense is None else expense
    w = [weights.get(t, 0) / 100 for t in est["tickers"]]
    fees = sum(x * expense.get(t, 0.0) for x, t in zip(w, est["tickers"]))
    turns = pr.rebalance_turnover(w, est["monthly"], every=12)
    rebal = (sum(turns) / len(turns) if turns else 0.0) * trade_cost / 100
    return {"expenses": fees, "rebalancing": rebal, "total": fees + rebal}


def project(weights, basis="forward", years=YEARS, reserve=5_000_000, payout=cm.SPENDING_RATE, expense=None):
    est = estimates_for(weights, basis)
    w = [weights.get(t, 0) / 100 for t in est["tickers"]]
    r = pr.p.expected_return(w, est["returns"]) / 100
    sigma = pr.p.volatility(w, est["cov"]) / 100
    costs = annual_costs(weights, est, expense)
    net = r - costs["total"] / 100
    rows = []
    for label, rate in (("gross", r), ("net", net)):
        mu = math.log(1 + rate)
        for t in range(0, years + 1):
            for case, z in (("Low", -Z), ("Base", 0.0), ("High", Z)):
                growth = (1 + rate) ** t if z == 0 else math.exp(mu * t + z * sigma * math.sqrt(t))
                rows.append({"year": t, "case": case, "costs": label, "cumulative_return": (growth - 1) * 100})
    # reserve in dollars, net of costs, paying the spending rate at each year end (base and band)
    path = []
    for case, z in (("Low", -Z), ("Base", 0.0), ("High", Z)):
        for t in range(0, years + 1):
            growth = (1 + net) ** t if z == 0 else math.exp(math.log(1 + net) * t + z * sigma * math.sqrt(t))
            path.append({"year": t, "case": case, "value": reserve * growth * (1 - payout / 100) ** t})
    goal, v = [], reserve
    for t in range(0, years + 1):
        if t:
            v = v * (1 + cm.RULES["objective"] / 100) * (1 - payout / 100)
        goal.append({"year": t, "case": "Objective (6.5%)", "value": v})
    per = []
    for t_, ret in zip(est["tickers"], est["returns"]):
        if weights.get(t_, 0):
            for t in range(0, years + 1):
                per.append({"holding": t_, "year": t, "cumulative_return": ((1 + ret / 100) ** t - 1) * 100,
                            "expected_return": ret})
    return {"basis": basis, "weights": weights, "expected_return": r * 100, "volatility": sigma * 100,
            "costs": costs, "net_return": net * 100, "rows": rows, "reserve_path": path, "objective_path": goal,
            "per_holding": per, "reserve": reserve, "payout": payout}

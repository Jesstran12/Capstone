"""Evaluate any US stock with the desk's pipeline, without editing code: fetch, value, AI, look-through.

    python src/new_stock.py MU              fetch (if not cached) and value; show the what-if look-through
    python src/new_stock.py MU --ai         also run its AI calls (drivers, three memos, brief), guarded and cached
    python src/new_stock.py MU --add        add it to the desk (data/desk/added.json); the decision then includes it
    python src/new_stock.py MU --remove     take it off the desk again

The same mechanism as the 25 stocks in desk_data.POOL:
  1. data: SEC XBRL facts from 10-Ks filed on or before the as-of date, the latest 10-K's MD&A, Nasdaq prices to
     the as-of date (desk_data); the SIC code is stored so banks and insurers are flagged, as JPM and BAC are
  2. value: stock_valuation.evaluate (FCFF DCF, low/base/high, reverse DCF, implied return)
  3. AI (optional): ai_desk.propose_drivers, investor_memo, committee_brief, with the same guards and cache
  4. VTI weight: VTI's N-PORT holdings (the decision's file), matched by company name
  5. what-if: the base-case look-through with the stock added, against the committed desk

Fetching needs internet and SEC_USER_AGENT; the AI step needs GENAI_API_KEY. A stock is a what-if until it is
added; adding changes the system's numbers, so commit data/desk/added.json and its data on purpose.
Education, not investment advice.
"""
import datetime as dt
import json
import os
import sys

import ai_desk as ad
import desk_data as dd
import market_data as md
import stock_valuation as sv


def cached(ticker):
    return all(os.path.exists(os.path.join(dd.DESK, sub, f"{ticker}.{ext}"))
               for sub, ext in (("facts", "json"), ("prices", "json")))


def fetch(ticker):
    """Fetch facts, MD&A and prices as of dd.AS_OF; returns a list of problems (empty when the data is usable)."""
    ticker = ticker.upper()
    if ticker in dd.SUCCESSORS:
        cik, later, name = dd.SUCCESSORS[ticker]
    else:
        ciks = {r["ticker"].upper(): (r["cik_str"], r["title"]) for r in dd._get(dd.SEC_TICKERS, dd._sec_headers()).values()}
        if ticker not in ciks:
            return [f"{ticker}: not in SEC's ticker list (not a US-listed SEC registrant)"]
        (cik, name), later = ciks[ticker], None
    for sub in ("facts", "prices", "mdna"):
        os.makedirs(os.path.join(dd.DESK, sub), exist_ok=True)
    problems = []
    facts = dd.fetch_facts(ticker, cik, name, shares_cik=later)
    sub = dd._get(dd.SEC_SUBMISSIONS.format(cik=cik), dd._sec_headers())
    facts["sic"] = sub.get("sic") or None
    facts["sic_description"] = sub.get("sicDescription")
    dd._write(os.path.join(dd.DESK, "facts", f"{ticker}.json"), facts)
    if not facts["years"]:
        problems.append("no 10-K financial data filed on or before the as-of date")
    if not facts.get("shares"):
        problems.append("no weighted-average share count filed within a year of the as-of date")
    try:
        if not dd.fetch_mdna(ticker, cik, facts.get("latest_10k_accn")):
            problems.append("no 10-K text found for the MD&A (AI drivers cannot run)")
    except Exception as err:          # the MD&A only feeds the AI step; valuation can go on without it
        problems.append(f"MD&A not fetched: {err}")
    try:
        p = dd.fetch_prices(ticker)
        if not p["closes"]:
            problems.append("no prices on or before the as-of date")
    except Exception as err:
        problems.append(f"prices not fetched: {err}")
    return problems


def run_ai(ticker, live=True):
    """The stock's AI calls through the same guards and cache: drivers, three memos (brief runs after valuing)."""
    out = {"drivers": ad.propose_drivers(ticker, live)}
    out["memos"] = {p: ad.investor_memo(ticker, p, live) for p in ad.PERSONAS}
    return out


def evaluate_new(ticker, ai=False, live=None, refetch=False):
    """The whole pipeline for one ticker. Returns {ticker, problems, result, ai, what_if, on_desk}."""
    ticker = ticker.upper().strip()
    problems = fetch(ticker) if (refetch or not cached(ticker)) else []
    if not cached(ticker):
        return {"ticker": ticker, "problems": problems or ["data could not be fetched"], "result": None}
    ai_out = run_ai(ticker, live) if ai and os.path.exists(os.path.join(dd.DESK, "mdna", f"{ticker}.txt")) else None
    on_desk = ticker in dd.desk_tickers()
    base = ig_est()
    tickers = dd.desk_tickers() + ([] if on_desk else [ticker])
    admitted = ad.admitted_drivers(tickers, live=False)
    rows = sv.desk(tickers, ai=admitted, est=base)
    res = next(r for r in rows if r["ticker"] == ticker)
    if ai and res["covered"]:
        ai_out = {**(ai_out or {}), "brief": ad.committee_brief(res, live)}
    with_it = sv.look_through(rows, "Base", est=base)
    without = sv.look_through([r for r in rows if r["ticker"] != ticker], "Base", est=base) if not on_desk else None
    return {"ticker": ticker, "problems": problems, "result": res, "ai": ai_out, "on_desk": on_desk,
            "drivers": "AI (admitted)" if ticker in admitted else "code default",
            "what_if": {"with": with_it, "without": without}}


def ig_est():
    import integration as ig
    return ig.base_estimates()


def add(ticker, note="added from new_stock.py"):
    ticker = ticker.upper()
    rows = [a for a in dd.added() if a["ticker"] != ticker]
    if ticker not in dd.POOL:
        rows.append({"ticker": ticker, "added": dt.date.today().isoformat(), "note": note})
    dd._write(dd.ADDED_FILE, rows)
    return rows


def remove(ticker):
    rows = [a for a in dd.added() if a["ticker"] != ticker.upper()]
    dd._write(dd.ADDED_FILE, rows)
    return rows


def report(r):
    t = r["ticker"]
    if r["result"] is None:
        print(f"{t}: not evaluated: {'; '.join(r['problems'])}")
        return
    res = r["result"]
    for p in r["problems"]:
        print(f"  note: {p}")
    print(f"{res['company']} ({t}), price ${res['price']:.2f} on {res['price_date']}")
    if not res["covered"]:
        print(f"  not valued: {res.get('reason')}")
        return
    c = res["cases"]
    fmt = lambda v: "n/a" if v is None else f"${v:,.2f}"   # noqa: E731
    print(f"  value low / base / high: {fmt(c['Low']['per_share'])} / {fmt(c['Base']['per_share'])} / {fmt(c['High']['per_share'])}"
          f"   drivers: {r['drivers']}")
    ir = c["Base"]["implied_return"]
    print(f"  implied return {'n/a' if ir is None else f'{ir:+.1f}%'} a year (history {res['hist_return']:.1f}%); "
          f"weight in VTI {res['vti_weight'] * 100:.2f}%")
    w, wo = r["what_if"]["with"], r["what_if"]["without"]
    if wo:
        print(f"  what-if: VTI estimate {wo['vti_new']:.2f}% -> {w['vti_new']:.2f}% with {t}; portfolio "
              f"{' / '.join(map(str, wo['weights']))} -> {' / '.join(map(str, w['weights']))} {w['verdict']}")
    else:
        print(f"  on the desk: VTI estimate {w['vti_new']:.2f}%; portfolio {' / '.join(map(str, w['weights']))} {w['verdict']}")
    if r.get("ai"):
        print(f"  AI: drivers {r['ai']['drivers']['status']}; memos "
              f"{', '.join(m['status'] for m in r['ai']['memos'].values())}; brief {r['ai'].get('brief', {}).get('status')}")


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    t, flags = argv[0].upper(), set(argv[1:])
    if "--remove" in flags:
        print(f"{t} removed; desk: {', '.join(dd.desk_tickers())}")
        remove(t)
        return
    r = evaluate_new(t, ai="--ai" in flags, live=True if "--ai" in flags else None)
    report(r)
    if "--add" in flags and r["result"] is not None:
        add(t)
        print(f"{t} added to the desk (data/desk/added.json); commit it with data/desk/*/{t}.* to make it part of the record")


if __name__ == "__main__":
    import ai_triggers  # noqa: F401  loads .env (GENAI_API_KEY, SEC_USER_AGENT)
    main(sys.argv[1:])

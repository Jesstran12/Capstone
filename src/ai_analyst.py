"""AI analyst: suggests stocks worth a look, pulls each one's latest earnings release itself, and compares the
current portfolio with one that holds the stock. The user decides; only the "add" step changes the portfolio.

Division of labour, as everywhere in the system:
  code   ranks the candidates, fetches the release from SEC EDGAR, values the stock (the desk's engine), runs the
         mandate search with the stock as a holding, keeps the current portfolio in data/portfolio/current.json
  AI     (Purdue GenAI Studio, cached like every other call) writes the one-line reason for each suggestion,
         extracts the release's headline figures, and explains the comparison in plain English
  guard  every number the AI writes must appear in the text it was given; every quote must be verbatim

Holding a stock directly is new to the mandate, so two rules of thumb are added and stated: a stock counts as
equity under M4, and no single stock may exceed MAX_STOCK of the reserve.
Education, not investment advice.
"""
import datetime as dt
import itertools
import json
import os
import re

import ai_desk as ad
import ai_triggers as at
import desk_data as dd
import integration as ig
import market_data as md
import process as pr
import client_mandate as cm
import stock_valuation as sv

FUNDS = ["BIL", "IEF", "LQD", "VTI", "VXUS"]
RESERVE_FUNDS, EQUITY_FUNDS = {"BIL", "IEF"}, {"VTI", "VXUS"}
CHAT_TIMEOUT = int(os.environ.get("GENAI_CHAT_TIMEOUT", "45"))   # seconds to wait in the chat before showing the code results alone
MAX_STOCK = 10          # percent of the reserve in any one stock (judgment: diversification; not in Project 2's mandate)
MIN_CONSIDERED = 5      # a stock the user is considering is held at least at this weight in the "with" mix
STEP = 5
PORTFOLIO_FILE = os.path.join(dd.ROOT, "data", "portfolio", "current.json")
DEFAULT = {"weights": {"BIL": 65, "IEF": 0, "LQD": 0, "VTI": 20, "VXUS": 15},
           "label": "Project 2's weights, held (decision: defer)", "history": []}


# ---------------------------------------------------------------- the current portfolio
def current():
    if os.path.exists(PORTFOLIO_FILE):
        with open(PORTFOLIO_FILE) as f:
            return json.load(f)
    return json.loads(json.dumps(DEFAULT))


def adopt(weights, note):
    """Make `weights` ({ticker: percent}) the current portfolio; the previous one is kept in the history."""
    if abs(sum(weights.values()) - 100) > 1e-6:
        raise ValueError("weights must add to 100")
    cur = current()
    hist = cur.get("history", []) + [{"weights": cur["weights"], "label": cur.get("label"),
                                      "replaced": dt.datetime.now().isoformat(timespec="seconds")}]
    new = {"weights": {k: v for k, v in weights.items() if v}, "label": note, "history": hist}
    os.makedirs(os.path.dirname(PORTFOLIO_FILE), exist_ok=True)
    with open(PORTFOLIO_FILE, "w") as f:
        json.dump(new, f, indent=1)
    return new


def undo():
    cur = current()
    if not cur.get("history"):
        return cur
    prev = cur["history"][-1]
    new = {"weights": prev["weights"], "label": prev.get("label"), "history": cur["history"][:-1]}
    with open(PORTFOLIO_FILE, "w") as f:
        json.dump(new, f, indent=1)
    return new


def reset():
    if os.path.exists(PORTFOLIO_FILE):
        os.remove(PORTFOLIO_FILE)
    return current()


# ---------------------------------------------------------------- one stock: value and monthly history
def stock(ticker):
    """The desk's valuation of a stock (desk or any cached/fetchable ticker) and its monthly returns."""
    ticker = ticker.upper()
    import new_stock as ns
    if not ns.cached(ticker):
        problems = ns.fetch(ticker)
        if problems and not ns.cached(ticker):
            return {"ticker": ticker, "problems": problems, "result": None}
    admitted = ad.admitted_drivers([ticker], live=False)        # the same AI drivers the desk uses, when admitted
    r = sv.evaluate(ticker, ai_drivers=admitted.get(ticker))
    return {"ticker": ticker, "problems": [], "result": r}


def monthly_returns(ticker, months):
    """Decimal monthly returns for each label in `months` ('YYYY-MM'), from the stock's daily closes."""
    _, closes = sv.load(ticker)
    ends = {}
    for d, c in sorted(closes.items()):
        ends[d[:7]] = c
    out = []
    for m in months:
        y, mo = int(m[:4]), int(m[5:7])
        prev = f"{y - (mo == 1)}-{12 if mo == 1 else mo - 1:02d}"
        if m not in ends or prev not in ends:
            raise ValueError(f"{ticker}: no price for {prev if prev not in ends else m}")
        out.append(ends[m] / ends[prev] - 1)
    return out


# ---------------------------------------------------------------- the mandate with stocks as holdings
def estimates(stock_returns, vxus_forward=True):
    """Project 2's five funds plus stocks. Funds: VTI from the desk's base look-through; VXUS forward (dividend
    yield + growth) or on its history; the rest on history. Stocks: their base implied return. Risk from the
    common 58 months. stock_returns: {ticker: implied return %}."""
    import fund_forward as ff
    base = ig.base_estimates()
    tickers = FUNDS + list(stock_returns)
    monthly = [list(row) for row in base["monthly"]]
    for t in stock_returns:
        for row, x in zip(monthly, monthly_returns(t, base["months"])):
            row.append(x)
    e = pr.estimate_from_monthly(tickers, monthly)
    e["months"] = base["months"]
    rows = sv.desk(ai=ad.admitted_drivers(dd.desk_tickers(), live=False))
    returns = list(base["returns"]) + [stock_returns[t] for t in stock_returns]
    returns[3] = sv.look_through(rows, "Base")["vti_new"]
    if vxus_forward:
        returns[4] = ff.forward_return("VXUS")
    return pr.with_returns(e, returns)


def measure(weights_pct, est):
    w = [x / 100 for x in weights_pct]
    t = est["tickers"]
    ret = pr.p.expected_return(w, est["returns"])
    vol = pr.p.volatility(w, est["cov"])
    m = {"return": ret, "volatility": vol, "loss_95": cm.loss_estimate_95(ret, vol),
         "worst_12m": cm.worst_12_month_return(w, est["monthly"]),
         "reserve": sum(x for x, k in zip(weights_pct, t) if k in RESERVE_FUNDS),
         "equity": sum(x for x, k in zip(weights_pct, t) if k in EQUITY_FUNDS or k not in FUNDS),
         "largest_stock": max([x for x, k in zip(weights_pct, t) if k not in FUNDS] or [0])}
    r = cm.RULES
    m["checks"] = [("M3", f"Reserve (BIL + IEF) >= {r['reserve_min']:.0f}%", m["reserve"], m["reserve"] >= r["reserve_min"] - 1e-9),
                   ("M4", f"Equity (VTI + VXUS + stocks) <= {r['equity_max']:.0f}%", m["equity"], m["equity"] <= r["equity_max"] + 1e-9),
                   ("M5", f"Return estimate >= {r['objective']:.1f}%", ret, ret >= r["objective"] - 1e-9),
                   ("M6", f"One-year 95% loss estimate <= {r['loss_limit']:.0f}%", m["loss_95"], m["loss_95"] <= r["loss_limit"] + 1e-9),
                   ("M7", f"Worst 12 months >= -{r['loss_limit']:.0f}%", m["worst_12m"], m["worst_12m"] >= -r["loss_limit"] - 1e-9),
                   ("S1", f"No single stock above {MAX_STOCK}%", m["largest_stock"], m["largest_stock"] <= MAX_STOCK + 1e-9)]
    m["passes"] = all(c[3] for c in m["checks"])
    return m


def _mixes(n_funds, n_stocks, lo=MIN_CONSIDERED, hi=MAX_STOCK, step=STEP):
    stock_levels = range(lo, hi + 1, step)
    for s in itertools.product(stock_levels, repeat=n_stocks):
        left = 100 - sum(s)
        if left < 0:
            continue
        k = left // step
        for cut in itertools.combinations(range(k + n_funds - 1), n_funds - 1):
            parts, prev = [], -1
            for c in cut + (k + n_funds - 1,):
                parts.append((c - prev - 1) * step)
                prev = c
            yield parts + list(s)


def best_mix(est, n_stocks):
    """Lowest-risk mix holding every considered stock (MIN_CONSIDERED to MAX_STOCK each) that passes every rule;
    if none passes, the highest-return mix that passes every rule except M5 (to show how close it gets)."""
    best, fallback = None, None
    for w in _mixes(len(FUNDS), n_stocks):
        wd = [x / 100 for x in w]
        ret = pr.p.expected_return(wd, est["returns"])
        res = sum(x for x, k in zip(w, est["tickers"]) if k in RESERVE_FUNDS)
        eq = sum(x for x, k in zip(w, est["tickers"]) if k in EQUITY_FUNDS or k not in FUNDS)
        if res < cm.RULES["reserve_min"] or eq > cm.RULES["equity_max"]:
            continue
        vol = pr.p.volatility(wd, est["cov"])
        if cm.loss_estimate_95(ret, vol) > cm.RULES["loss_limit"]:
            continue
        if ret >= cm.RULES["objective"] - 1e-9:
            if best is None or vol < best[0]:
                if cm.worst_12_month_return(wd, est["monthly"]) >= -cm.RULES["loss_limit"]:
                    best = (vol, w)
        elif fallback is None or ret > fallback[0]:
            if cm.worst_12_month_return(wd, est["monthly"]) >= -cm.RULES["loss_limit"]:
                fallback = (ret, w)
    if best:
        return {"weights": best[1], "passes": True}
    return {"weights": fallback[1] if fallback else None, "passes": False}


def compare(tickers, vxus_forward=True):
    """Current portfolio vs the best mix holding the considered stocks, under the same estimates."""
    tickers = [t.upper() for t in tickers]
    vals = {t: stock(t) for t in tickers}
    bad = {t: v["problems"] or [v["result"].get("reason") or "not valued"] for t, v in vals.items()
           if not v["result"] or not v["result"].get("covered") or v["result"]["cases"]["Base"]["implied_return"] is None}
    if bad:
        return {"tickers": tickers, "problems": bad}
    cur = current()
    held = [t for t in cur["weights"] if t not in FUNDS and t not in tickers]   # stocks already in the portfolio
    implied = {t: vals[t]["result"]["cases"]["Base"]["implied_return"] for t in held + tickers}
    est = estimates(implied, vxus_forward)
    cur_w = [cur["weights"].get(t, 0) for t in est["tickers"]]
    now = measure(cur_w, est)
    # held stocks keep their current weight; the search places the funds and the considered stocks
    if held:
        est_s = estimates({t: implied[t] for t in tickers}, vxus_forward)
        fixed = sum(cur["weights"][t] for t in held)
        cand = best_mix(est_s, len(tickers))
        w = cand["weights"]
        if w:
            scale = (100 - fixed) / 100
            w = [round(x * scale / STEP) * STEP for x in w[:len(FUNDS)]] + [cur["weights"][t] for t in held] + w[len(FUNDS):]
            w[0] += 100 - sum(w)
        cand = {"weights": w, "passes": bool(w) and measure(w, est)["passes"]}
    else:
        cand = best_mix(est, len(tickers))
    new = measure(cand["weights"], est) if cand["weights"] else None
    return {"tickers": tickers, "problems": {}, "est_tickers": est["tickers"], "implied": implied,
            "values": {t: vals[t]["result"] for t in tickers}, "current": {"weights": cur_w, **now},
            "candidate": None if not new else {"weights": cand["weights"], **new}, "vxus_forward": vxus_forward}


# ---------------------------------------------------------------- earnings release, pulled by the system
EARN_FIELDS = {
    "period": "the fiscal quarter or period the release reports, as written",
    "revenue": "total revenue for the period, as written (with its unit)",
    "revenue_prior_year": "total revenue for the same period a year earlier, as written",
    "net_income": "GAAP net income for the period, as written",
    "diluted_eps": "GAAP diluted earnings per share for the period, as written",
    "outlook": "the company's outlook or guidance for the next period, one sentence as written, or null",
}
EARN_CHARS = 6000    # the headline figures sit at the top of a release; a shorter prompt keeps the call fast
EARN_SYSTEM = ("You read a company's earnings press release. Use only the text given. Copy every figure exactly as "
               "written, with its unit. If a figure is not stated, use null. Never calculate. Answer with one JSON "
               "object and nothing else.")


def earnings_release(ticker, by=None, refresh=None):
    """The latest 8-K Item 2.02 (results of operations) filed on or before `by`, and its EX-99.1 press release
    text (cached in data/market/text/<accession>-ex99.txt). Fetches from EDGAR when SEC_USER_AGENT is set."""
    ticker = ticker.upper()
    by = by or dt.date.today().isoformat()
    refresh = bool(os.environ.get("SEC_USER_AGENT")) if refresh is None else refresh
    try:
        md.fetch_submissions(ticker, refresh=refresh)
    except FileNotFoundError:
        return {"ticker": ticker, "problem": "no cached SEC filing list; set your SEC contact to fetch it"}
    fs = [f for f in md.filings_between(ticker, "2000-01-01", end=by, forms=("8-K",)) if "2.02" in f["items"]]
    if not fs:
        return {"ticker": ticker, "problem": f"no earnings 8-K (Item 2.02) filed by {by}"}
    f = fs[0]
    path = os.path.join(md.MARKET, "text", f"{f['accession']}-ex99.txt")
    if not os.path.exists(path):
        if not refresh:
            return {"ticker": ticker, "filing": f, "problem": "release text not cached; set your SEC contact to fetch it"}
        base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{f['accession'].replace('-', '')}/"
        idx = dd._get(base + f"{f['accession']}-index.html", dd._sec_headers(), raw=True).decode("utf-8", "replace")
        doc = None
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", idx, re.S):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            if len(cells) >= 4 and re.sub("<[^>]+>", "", cells[3]).strip().upper().startswith("EX-99"):
                m = re.search(r'href="([^"]+)"', cells[2])
                if m:
                    doc = "https://www.sec.gov" + m.group(1)
                    break
        if not doc:
            return {"ticker": ticker, "filing": f, "problem": "no EX-99 press release in the filing"}
        text = dd._text(dd._get(doc, dd._sec_headers(), raw=True))[:30000]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        f = {**f, "release_url": doc}
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    return {"ticker": ticker, "filing": f, "text": text, "problem": None}


def read_earnings(rel, live=None):
    """AI extraction of the release's headline figures; guard: each value and its quote appear in the text."""
    keys = "\n".join(f'- "{k}": {d}; also "{k}_quote": the exact sentence it came from' for k, d in EARN_FIELDS.items())
    prompt = f"Return a JSON object with these keys:\n{keys}\n\nRELEASE TEXT:\n<<<\n{rel['text'][:EARN_CHARS]}\n>>>"
    try:
        r = ad.ask("earn", EARN_SYSTEM, prompt, live=live, timeout=CHAT_TIMEOUT)
    except Exception as err:          # GenAI Studio down or slow: say so, never crash the chat
        return {"status": f"AI service unavailable ({ad.short_reason(err)})", "facts": None, "problems": []}
    if r.get("raw") is None:
        return {"status": r["status"], "facts": None, "problems": []}
    try:
        facts = at.parse(r["raw"])
    except Exception as err:
        return {"status": "refused", "facts": None, "problems": [f"unparseable: {err}"], "raw": r["raw"]}
    flat = ad._quote_form(rel["text"][:EARN_CHARS])
    problems = []
    for k in EARN_FIELDS:
        v, q = facts.get(k), facts.get(f"{k}_quote")
        if v in (None, "", "null"):
            continue
        if not q or ad._quote_form(str(q)) not in flat:
            problems.append(f"{k}: quote not found verbatim in the release")
        elif ad.unsupported_numbers(str(v), str(q)):
            problems.append(f"{k}: value {v} not in its quote")
    return {"status": "admitted" if not problems else "refused", "facts": facts, "problems": problems,
            "raw": r["raw"], "cached": r.get("cached")}


# ---------------------------------------------------------------- suggestions and explanations
LIVE_PRICES = os.path.join(dd.DESK, "prices_live")   # closes after the committed date; the decision's files stay as they are


def closes_to(ticker, as_of):
    """Daily closes on or before `as_of`: the committed file plus any later closes fetched by refresh_prices."""
    _, closes = sv.load(ticker)
    path = os.path.join(LIVE_PRICES, f"{ticker}.json")
    if os.path.exists(path):
        with open(path) as f:
            closes = {**closes, **json.load(f)["closes"]}
    return {d: c for d, c in closes.items() if d <= as_of}


def refresh_prices(tickers, end):
    """Fetch Nasdaq daily closes after the committed date up to `end` into data/desk/prices_live/."""
    import urllib.parse
    done, failed = [], []
    for t in tickers:
        try:
            _, committed = sv.load(t)
            start = max(committed)
            url = dd.NASDAQ.format(t=t, start=start, end=end)
            rows = dd._get(url, dd.BROWSER)["data"]["tradesTable"]["rows"]
            closes = {}
            for r in rows:
                d = dt.datetime.strptime(r["date"], "%m/%d/%Y").date().isoformat()
                if start < d <= end:
                    closes[d] = float(r["close"].strip("$").replace(",", ""))
            dd._write(os.path.join(LIVE_PRICES, f"{t}.json"),
                      {"ticker": t, "source": url, "retrieved": dt.date.today().isoformat(),
                       "note": "Nasdaq daily close after the committed date", "closes": dict(sorted(closes.items()))})
            done.append(t)
        except Exception as err:
            failed.append(f"{t}: {ad.short_reason(err)}")
    return done, failed


def pool_tickers():
    import new_stock as ns
    return list(dd.desk_tickers()) + [t for t in ("MU",) if ns.cached(t) and t not in dd.desk_tickers()]


def recent_earnings(ticker, as_of, days=45):
    """The latest earnings 8-K (Item 2.02) filed in the `days` before `as_of`, from the cached filing list."""
    start = (dt.date.fromisoformat(as_of) - dt.timedelta(days=days)).isoformat()
    try:
        fs = [f for f in md.filings_between(ticker, start, end=as_of, forms=("8-K",)) if "2.02" in f["items"]]
    except Exception:
        return None
    return fs[0]["filed"] if fs else None


def short_name(company):
    """'Exxon Mobil Corp (CIK 34088), predecessor of ...' -> 'Exxon Mobil Corp'."""
    return company.split(" (")[0].strip()


def candidates(n=5, as_of=None):
    """Code ranks the stocks not already held by forward implied return at the price on the as-of date (latest
    close on or before it), and tags any earnings release filed in the 45 days before it. Returns facts the AI
    may quote."""
    as_of = as_of or dd.AS_OF
    admitted = ad.admitted_drivers(dd.desk_tickers(), live=False)
    est = ig.base_estimates()
    held = current()["weights"]
    pool = []
    for t in pool_tickers():
        if t in held:
            continue
        closes = closes_to(t, as_of)
        if not closes:
            continue
        d = max(closes)
        r = sv.evaluate(t, est=est, ai_drivers=admitted.get(t), price_at=(d, closes[d]))
        if r.get("covered") and r["cases"]["Base"]["implied_return"] is not None:
            pool.append(r)
    pool.sort(key=lambda r: -r["cases"]["Base"]["implied_return"])
    out = []
    for r in pool[:n]:
        c = r["cases"]["Base"]
        name = short_name(r["company"])
        filed = recent_earnings(r["ticker"], as_of)
        facts = (f"{name} ({r['ticker']}): price {r['price']:.2f} on {r['price_date']}; base value {c['per_share']:.2f}; "
                 f"implied return {c['implied_return']:.1f}% a year; past return {r['hist_return']:.1f}% a year"
                 + (f"; earnings release filed {filed}" if filed else ""))
        out.append({"ticker": r["ticker"], "company": name, "price_date": r["price_date"], "earnings_filed": filed,
                    "implied": c["implied_return"], "facts": facts})
    return out


def suggestion_reason(c, live=None):
    system = ("You are an equity analyst's assistant. In one sentence of at most 30 words, say why this stock may be "
              "worth a closer look. Use only numbers from FACTS, exactly as written. No buy or sell advice.")
    try:
        r = ad.ask("suggest", system, f"FACTS:\n{c['facts']}", live=live)
    except Exception as err:
        return {"text": None, "status": f"AI service unavailable ({ad.short_reason(err)})", "problems": []}
    if r.get("raw") is None:
        return {"text": None, "status": r["status"]}
    bad = ad.unsupported_numbers(r["raw"], c["facts"])
    return {"text": None if bad else r["raw"].strip(), "status": "refused" if bad else "admitted",
            "problems": [f"numbers not in the facts: {', '.join(bad)}"] if bad else []}


def comparison_facts(cmp):
    t = cmp["est_tickers"]
    fmt = lambda w: " / ".join(f"{k} {x}" for k, x in zip(t, w) if x)   # noqa: E731
    a, b = cmp["current"], cmp["candidate"]
    lines = [f"Current portfolio: {fmt(a['weights'])}; return {a['return']:.2f}%; volatility {a['volatility']:.2f}%; "
             f"passes every rule: {'yes' if a['passes'] else 'no'}"]
    if b:
        lines.append(f"With {', '.join(cmp['tickers'])}: {fmt(b['weights'])}; return {b['return']:.2f}%; volatility "
                     f"{b['volatility']:.2f}%; passes every rule: {'yes' if b['passes'] else 'no'}")
    for k, v in cmp["implied"].items():
        lines.append(f"{k} implied return {v:.1f}% a year")
    lines.append(f"Return objective {cm.RULES['objective']:.1f}%")
    return "\n".join(lines)


def explain(cmp, live=None):
    facts = comparison_facts(cmp)
    system = ("You explain a portfolio comparison to an investment committee in plain English, at most 80 words. Use "
              "only numbers from FACTS, exactly as written. No arithmetic. Do not recommend buying or selling; say "
              "what the comparison shows and that the decision is the committee's.")
    try:
        r = ad.ask("compare", system, f"FACTS:\n{facts}", live=live, timeout=CHAT_TIMEOUT)
    except Exception as err:          # GenAI Studio down or slow: say so, never crash the chat
        return {"text": None, "status": f"AI service unavailable ({ad.short_reason(err)})", "facts": facts, "problems": []}
    if r.get("raw") is None:
        return {"text": None, "status": r["status"], "facts": facts}
    bad = ad.unsupported_numbers(r["raw"], facts)
    return {"text": None if bad else r["raw"].strip(), "status": "refused" if bad else "admitted", "facts": facts,
            "problems": [f"numbers not in the facts: {', '.join(bad)}"] if bad else []}


_KNOWN = None


def known_tickers():
    """Every ticker the system can resolve: the desk, cached what-ifs, and SEC's list when a contact is set."""
    global _KNOWN
    if _KNOWN is None:
        import new_stock as ns
        known = set(dd.desk_tickers()) | {f[:-5] for f in os.listdir(os.path.join(dd.DESK, "facts")) if f.endswith(".json")}
        if os.environ.get("SEC_USER_AGENT"):
            try:
                known |= {r["ticker"].upper() for r in dd._get(dd.SEC_TICKERS, dd._sec_headers()).values()}
            except Exception:
                pass
        _KNOWN = known
    return _KNOWN


def parse_tickers(message):
    """Tickers in a chat message (code, not AI): words that are real tickers. Common English words that are also
    tickers (e.g. CAN, ALL, NOW) count only when typed in capitals."""
    common = {"A", "I", "AI", "AN", "AND", "ARE", "ALL", "ANY", "CAN", "FOR", "HAS", "HOW", "IT", "IS", "ME", "MY",
              "NOW", "OR", "ON", "ONE", "SEE", "SO", "THE", "TO", "UP", "WAS", "WHAT", "WHO", "YOU", "ADD", "BUY",
              "SELL", "GOOD", "BEST", "NEW", "OUT", "BIG", "OPEN", "PLAY", "FUN", "LOVE", "CASH", "REAL", "TRUE", "VS"}
    known = known_tickers()
    out = []
    for w in re.findall(r"\b[A-Za-z]{1,5}\b", message):
        t = w.upper()
        if t in FUNDS or t not in known or (t in common and w != t):
            continue
        if t not in out:
            out.append(t)
    return out

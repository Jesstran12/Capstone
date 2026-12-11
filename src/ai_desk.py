"""Stock desk, AI layer: four generative-AI tasks, one client, one cache, one rule.

The rule: the model reads and writes; code computes and decides. Every output passes a guard
before the system uses it, and a refused output leaves the code default in place.

  propose_drivers(ticker)   reads the 10-K MD&A, proposes the five-year growth path and operating
                            margin. LOAD-BEARING: an admitted proposal replaces the history-only
                            default in stock_valuation.evaluate(), so it moves values, implied
                            returns and the VTI estimate the mandate search uses.
                            Guard: bounds (stock_valuation.check_drivers), every quote verbatim in the
                            MD&A, every number in the rationale present in the MD&A or the facts table.
  investor_memo(ticker, p)  Buffett / Burry / Cathie Wood memo (Labs 18-19 skills). Code computes the
                            checks and the decision; the model writes prose. Guard: the decision word
                            must match code's, and every number must be one code printed.
  committee_brief(result)   a plain-English paragraph on one stock. Guard: every number printed by code.
  ai_triggers.extract_trigger_facts   earnings-release triggers (built earlier).

Client: Purdue GenAI Studio through ai_triggers.call_genai. Cache: data/ai_cache/<sha256>.json holds the
prompt, model, raw output and timestamp of every live call, so runs are reproducible offline and every
call is auditable. With no key and no cache entry a task returns "not run" and the code default stands.
Education, not investment advice.
"""
import datetime as dt
import hashlib
import json
import os
import re

import ai_triggers as at
import desk_data as dd
import stock_valuation as sv

CACHE = os.path.join(dd.ROOT, "data", "ai_cache")
NUMBER = re.compile(r"(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])-?\d+(?:\.\d+)?")


# ---------------------------------------------------------------- client and cache
def _key(system, prompt, model):
    return hashlib.sha256(json.dumps([system, prompt, model]).encode()).hexdigest()[:24]


_DOWN = {"until": 0.0, "why": ""}     # after a failed call, skip live calls for a while instead of waiting again
DOWN_FOR = 600                        # seconds


def short_reason(err):
    """A readable reason for a failed AI call, never cut off mid-word (shown on screen)."""
    s = str(err)
    low = s.lower()
    if "skipped" in low:
        return "GenAI Studio did not answer a moment ago; showing the code's results"
    if "timed out" in low or "timeout" in low:
        return "GenAI Studio timed out"
    if "504" in s or "gateway" in low:
        return "GenAI Studio gateway timeout (504)"
    if "401" in s or "403" in s:
        return "GenAI Studio refused the API key"
    if "GENAI_API_KEY" in s:
        return "no GenAI Studio API key set"
    return s if len(s) <= 80 else s[:77].rsplit(" ", 1)[0] + "..."


def service_down():
    """Reason the AI service was marked down, or None."""
    import time
    return _DOWN["why"] if time.time() < _DOWN["until"] else None


def reset_down():
    """Clear the skip window so the next request calls GenAI Studio again (the app's retry button)."""
    _DOWN.update(until=0.0, why="")


def ask(task, system, prompt, model=None, live=None, timeout=None):
    """Cached chat call. Returns {"raw", "cached", "model", "key"} or {"raw": None, "status": reason}."""
    model = model or at.GENAI_MODEL
    k = _key(system, prompt, model)
    path = os.path.join(CACHE, f"{task}-{k}.json")
    if os.path.exists(path):
        with open(path) as f:
            rec = json.load(f)
        return {**rec, "cached": True}
    live = bool(os.environ.get("GENAI_API_KEY")) if live is None else live
    if not live:
        return {"raw": None, "status": "not run: no GENAI_API_KEY and no cached output", "key": k}
    import time
    if service_down():
        raise RuntimeError(f"skipped: GenAI Studio did not answer a moment ago ({_DOWN['why']})")
    try:
        raw = _call(system, prompt, model, timeout)
    except Exception as err:
        _DOWN.update(until=time.time() + DOWN_FOR, why=str(err)[:60])
        raise
    rec = {"task": task, "model": model, "system": system, "prompt": prompt, "raw": raw, "key": k,
           "called": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "route": "Purdue GenAI Studio API"}
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "w") as f:
        json.dump(rec, f, indent=1)
    return {**rec, "cached": False}


def _call(system, prompt, model, timeout=None):
    """One live call (system prompt passed through)."""
    import urllib.request
    body = json.dumps({"model": model, "temperature": 0, "stream": False,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(at.GENAI_URL, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {os.environ['GENAI_API_KEY']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout or int(os.environ.get("GENAI_TIMEOUT", "600"))) as resp:
        return json.load(resp)["choices"][0]["message"]["content"]


def store_manual(task, system, prompt, pasted, model="manual protocol"):
    """Manual protocol: save a pasted model answer in the cache so the same guard reads it."""
    k = _key(system, prompt, model)
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, f"{task}-{k}.json"), "w") as f:
        json.dump({"task": task, "model": model, "system": system, "prompt": prompt, "raw": pasted, "key": k,
                   "called": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "route": "manual protocol"}, f, indent=1)


# ---------------------------------------------------------------- number guard (generalised from Lab 18's buffett_app.flag)
def numbers(text):
    """Every number in the text, commas dropped, sign ignored (as in Lab 18's checker: "-147,782" printed
    and "negative 147,782" written are the same figure)."""
    return {abs(float(m.group().replace(",", ""))) for m in NUMBER.finditer(text)}


def unsupported_numbers(text, allowed_text, ignore=(1, 2, 3, 4, 5)):
    """Numbers in `text` that do not appear in `allowed_text` (small counts like 'year 3' ignored)."""
    allowed = numbers(allowed_text) | {float(x) for x in ignore}
    return sorted({m.group() for m in NUMBER.finditer(text) if abs(float(m.group().replace(",", ""))) not in allowed})


def _flat(s):
    return re.sub(r"\s+", " ", s).strip()


_NOISE = str.maketrans({"\u2122": None, "\u00ae": None, "\u00a9": None, "\u2022": None, "\u25cf": None, "\u00b7": None,
                        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u00a0": " "})


def _quote_form(s):
    """Text as compared for quotes: trademark signs, bullets, curly quotes and dash styles carry no meaning
    and are normalised; words, numbers, ellipses and order are not, so an edited or spliced quote still fails."""
    return _flat(s.translate(_NOISE))


# ---------------------------------------------------------------- task 1: drivers from the MD&A (load-bearing)
DRIVER_SYSTEM = ("You are an equity analyst. From the company's own MD&A and its filed figures, propose a "
                 "five-year revenue growth path and a steady-state operating margin. Use only the text and table "
                 "given. Support each judgment with a verbatim quote from the MD&A. Answer with one JSON object only.")


def mdna(ticker):
    with open(os.path.join(dd.DESK, "mdna", f"{ticker}.txt"), encoding="utf-8") as f:
        return f.read()


def facts_table(h):
    lines = ["Fiscal year | Revenue (USD millions) | Operating margin %"]
    for end, rev, m in zip(h["fiscal_years"], h["revenue"], h["margins"]):
        lines.append(f"{end} | {rev / 1e6:,.0f} | {m * 100:.1f}")
    return "\n".join(lines)


def driver_prompt(ticker, h, text):
    return (f"Company: {ticker}\nFiled figures (SEC XBRL, 10-K):\n{facts_table(h)}\n\n"
            "Return JSON with keys:\n"
            '- "growth": a JSON array of exactly five numbers, revenue growth for each of the next five fiscal years '
            'in order, as decimals (0.12 = 12%), for example [0.20, 0.15, 0.10, 0.07, 0.05]\n'
            '- "margin": one decimal, the operating margin you expect by year five (0.30 = 30%)\n'
            '- "rationale": at most 80 words; any number you write must appear in the table or the MD&A\n'
            '- "quotes": two to four verbatim sentences from the MD&A that support the path\n\n'
            f"MD&A EXCERPT:\n<<<\n{text}\n>>>")


def guard_drivers(p, h, text, table):
    problems = sv.check_drivers(p, h)
    quotes = p.get("quotes")
    if not isinstance(quotes, list) or not 1 <= len(quotes) <= 6:
        problems.append("quotes: need one to six verbatim quotes")
    else:
        flat = _quote_form(text)
        # a quote may stop before its sentence does: one trailing . ; , or : is ignored. Nothing else is.
        problems += [f"quote not in the MD&A: {q[:60]!r}" for q in quotes
                     if not isinstance(q, str) or _quote_form(q).rstrip(".;,:") not in flat]
    rat = p.get("rationale", "")
    if not isinstance(rat, str) or not rat:
        problems.append("rationale missing")
    else:
        bad = unsupported_numbers(rat, text + "\n" + table)
        if bad:
            problems.append(f"rationale numbers not in the sources: {', '.join(bad)}")
    return problems


def propose_drivers(ticker, live=None):
    facts, _ = sv.load(ticker)
    h = sv.history(facts)
    text = mdna(ticker)
    table = facts_table(h)
    prompt = driver_prompt(ticker, h, text)
    r = ask("drivers", DRIVER_SYSTEM, prompt, live=live)
    base = {"ticker": ticker, "task": "drivers", "prompt": prompt, "system": DRIVER_SYSTEM}
    if r.get("raw") is None:
        return {**base, "status": r["status"], "admissible": False, "proposal": None, "problems": []}
    try:
        p = at.parse(r["raw"])
    except (ValueError, json.JSONDecodeError) as err:
        return {**base, **r, "status": "refused", "admissible": False, "proposal": None, "problems": [f"unparseable: {err}"]}
    problems = guard_drivers(p, h, text, table)
    return {**base, **r, "status": "admitted" if not problems else "refused", "admissible": not problems,
            "proposal": p, "problems": problems}


def admitted_drivers(tickers, live=None):
    """{ticker: proposal} for every admissible proposal (what stock_valuation.desk(ai=...) takes)."""
    out = {}
    for t in tickers:
        try:
            r = propose_drivers(t, live)
        except FileNotFoundError:
            continue
        if r["admissible"]:
            out[t] = {"growth": r["proposal"]["growth"], "margin": r["proposal"]["margin"]}
    return out


# ---------------------------------------------------------------- task 2: investor-panel memos
def persona_checks(ticker):
    """The Labs 18-19 checks, recomputed from the desk's facts. Returns (printed facts, checks, decision)."""
    facts, _ = sv.load(ticker)
    ys = facts["years"]
    rows, printed = [], []
    for y in ys:
        roe = y["net_income"] / y["equity"] * 100 if y.get("net_income") is not None and y.get("equity") else None
        oe = (y["ocf"] - y["capex"]) / 1e6 if y.get("ocf") is not None and y.get("capex") is not None else None
        rows.append(dict(end=y["end"], roe=roe, oe=oe,
                         ni=y["net_income"] / 1e6 if y.get("net_income") is not None else None,
                         ocf=y["ocf"] / 1e6 if y.get("ocf") is not None else None,
                         lev=y["liabilities"] / y["equity"] if y.get("liabilities") is not None and y.get("equity") else None,
                         rev=y["revenue"] / 1e6, rd=y["rnd"] / y["revenue"] * 100 if y.get("rnd") is not None else None))
    for r in rows:
        printed.append(f"{r['end']}: revenue {r['rev']:,.0f}; net income {_s(r['ni'], ',.0f')}; operating cash flow "
                       f"{_s(r['ocf'], ',.0f')}; owner earnings {_s(r['oe'], ',.0f')}; ROE {_s(r['roe'], '.1f')}%; "
                       f"liabilities/equity {_s(r['lev'], '.2f')}; R&D/revenue {_s(r['rd'], '.2f')}%")
    n = len(rows) - 1
    cagr = ((rows[-1]["rev"] / rows[0]["rev"]) ** (1 / n) - 1) * 100 if n > 0 else None
    printed.append(f"Revenue growth a year, first year to last: {_s(cagr, '.2f')}%")

    def res(vals, test):
        return "not known" if any(v is None for v in vals) else ("pass" if test(vals) else "fail")

    checks = {
        "buffett": {"ROE of 15% or more every year": res([r["roe"] for r in rows], lambda v: all(x >= 15 for x in v)),
                    "Owner earnings positive every year": res([r["oe"] for r in rows], lambda v: all(x > 0 for x in v)),
                    "Owner earnings grew, first year to last": res([r["oe"] for r in rows], lambda v: v[-1] > v[0])},
        "burry": {"Operating cash flow at least net income every year":
                  res([r["ocf"] for r in rows] + [r["ni"] for r in rows], lambda v: all(o >= i for o, i in zip(v[:len(rows)], v[len(rows):]))),
                  "Liabilities no more than 2 times equity, latest year": res([rows[-1]["lev"]], lambda v: v[0] <= 2.0)},
        "cathie_wood": {"Revenue grew 15% or more a year, first year to last": res([cagr], lambda v: v[0] >= 15),
                        "R&D 5% or more of revenue, latest year": res([rows[-1]["rd"]], lambda v: v[0] >= 5)},
    }
    decisions = {}
    for persona, c in checks.items():
        v = list(c.values())
        if persona == "buffett":
            fails = v.count("fail")
            decisions[persona] = "Own the business" if v.count("pass") == 3 else ("Pass" if fails >= 2 else "Watch it")
        else:
            decisions[persona] = "Pass" if "fail" in v else ("Watch it" if "not known" in v else "Own it")
    return "\n".join(printed), checks, decisions


def _s(x, fmt):
    return "not found" if x is None else format(x, fmt)


PERSONAS = {"buffett": "Warren Buffett writing privately to Charlie: plain, direct, folksy; judges the business, not the price",
            "burry": "Michael Burry: skeptical, forensic, looks for earnings not backed by cash",
            "cathie_wood": "Cathie Wood: optimistic, conviction-driven, innovation platforms and five-year horizons"}


def investor_memo(ticker, persona, live=None):
    printed, checks, decisions = persona_checks(ticker)
    decision = decisions[persona]
    check_lines = "\n".join(f"- {k}: {v}" for k, v in checks[persona].items())
    system = (f"You write a 150-word investment memo in the voice of {PERSONAS[persona]}. The decision is given; "
              "do not change it. Use only numbers from the FACTS block, written exactly as printed. "
              "Do no arithmetic. Write counts in words. Say 'not found' where a value is not found.")
    prompt = (f"Company: {ticker}\nDECISION (fixed): {decision}\nCHECKS (fixed):\n{check_lines}\n\nFACTS (USD millions):\n{printed}\n\n"
              "Write the memo: first line 'Decision: <decision>', then the reasoning, then one line on what would change the decision.")
    r = ask(f"memo-{persona}", system, prompt, live=live)
    base = {"ticker": ticker, "persona": persona, "decision": decision, "checks": checks[persona], "prompt": prompt, "system": system}
    if r.get("raw") is None:
        return {**base, "status": r["status"], "admissible": False, "memo": None, "problems": []}
    memo = r["raw"].strip()
    problems = []
    first = memo.splitlines()[0] if memo else ""
    if decision.lower() not in first.lower():
        problems.append(f"decision line does not state the code's decision ({decision!r}): {first[:60]!r}")
    bad = unsupported_numbers(memo, printed + "\n" + check_lines)
    if bad:
        problems.append(f"numbers code did not print: {', '.join(bad)}")
    return {**base, **r, "memo": memo, "problems": problems, "admissible": not problems,
            "status": "admitted" if not problems else "refused"}


# ---------------------------------------------------------------- task 4: committee brief
def brief_facts(res):
    c = res["cases"]
    return "\n".join([
        f"{res['company']} ({res['ticker']}), price {res['price']:.2f} on {res['price_date']}",
        f"Value per share: low {_s(c['Low']['per_share'], '.2f')}, base {_s(c['Base']['per_share'], '.2f')}, high {_s(c['High']['per_share'], '.2f')}",
        f"Implied return a year at base: {_s(c['Base']['implied_return'], '.1f')}%; history on the portfolio window: {res['hist_return']:.1f}%",
        f"Cost of equity {c['Base']['ke'] * 100:.1f}%; beta {res['beta']['blume']:.2f}; weight in VTI {res['vti_weight'] * 100:.2f}%",
        f"Growth shift the price needs on every year: {'not reachable' if res['reverse_growth_shift'] is None else format(res['reverse_growth_shift'] * 100, '+.1f') + ' pp'}",
        f"Drivers: {res['drivers']['source']}",
    ])


def committee_brief(res, live=None):
    facts = brief_facts(res)
    system = ("You brief a non-specialist investment committee in plain English, at most 90 words. Use only numbers "
              "from FACTS, exactly as written. No arithmetic. No buy or sell advice; describe what the valuation says.")
    r = ask("brief", system, f"FACTS:\n{facts}", live=live)
    base = {"ticker": res["ticker"], "facts": facts, "system": system}
    if r.get("raw") is None:
        return {**base, "status": r["status"], "admissible": False, "brief": None, "problems": []}
    text = r["raw"].strip()
    bad = unsupported_numbers(text, facts)
    problems = [f"numbers code did not print: {', '.join(bad)}"] if bad else []
    if len(text.split()) > 130:
        problems.append("longer than the 90-word brief")
    return {**base, **r, "brief": text, "problems": problems, "admissible": not problems,
            "status": "admitted" if not problems else "refused"}


def run_all(tickers=None, live=None):
    """Every AI task for every covered stock; prints a one-line status each (used for the live batch)."""
    tickers = tickers or dd.desk_tickers()
    for t in tickers:
        d = propose_drivers(t, live)
        m = [investor_memo(t, p, live)["status"] for p in PERSONAS]
        print(f"{t:<6} drivers {d['status']:<10} memos {', '.join(m)}  {'; '.join(d['problems'])[:120]}")


if __name__ == "__main__":
    import sys
    run_all([a.upper() for a in sys.argv[1:]] or None)


GROWTH_WORDS = ("revenue", "sales", "growth", "grew", "increase", "demand", "customers", "volume")
MARGIN_WORDS = ("margin", "operating income", "profitab", "cost", "expense", "efficien")


def driver_support(proposal):
    """Which proposed drivers the model's own quotes speak to. The guard checks that quotes are verbatim and
    numbers sourced; this checks that the quotes are about the driver at all (a judgment gap the guard leaves)."""
    quotes = " ".join(proposal.get("quotes") or []).lower()
    return {"growth": any(w in quotes for w in GROWTH_WORDS), "margin": any(w in quotes for w in MARGIN_WORDS)}

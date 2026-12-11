"""Event lab: what a market event does to a company's WACC and pro-forma, then to the desk and the portfolio.

Division of labour, as everywhere in the system:
  AI     turns the user's words ("what if the Fed hikes 1%?") into a structured event; reads each company's MD&A
         for its exposure (verbatim quote); explains the result. Purdue GenAI Studio, cached, guarded.
  code   checks the event against stated limits, applies it to Project 1's NVIDIA engine (WACC components and
         the five pro-forma years, no line of the engine edited), to every desk stock (cost of equity, growth,
         margin), and to the Riverbend portfolio (VTI look-through, BIL at the new rate), then tests the mandate.
  user   sees the event as an editable assumption table and decides whether to run it as proposed.

How an event moves the inputs (stated, editable judgments; not forecasts):
  rf_bp       risk-free rate, basis points    -> cost of equity (one for one, CAPM), BIL's return (cash reprices)
  erp_pp      equity risk premium, points     -> cost of equity x the stock's beta (NVDA: Blume beta)
  cod_bp      cost of debt, basis points      -> NVDA's pre-tax cost of debt in its WACC
  growth_pp   revenue growth, points a year   -> NVDA FY2028-31 growth path; each desk stock's growth
  margin_pp   operating margin, points        -> NVDA gross margin path (points); each desk stock's margin in
                                                 proportion: every point is 5% of its own margin (-3 = -15%), so a
                                                 4%-margin retailer is not wiped out by a cut sized for NVIDIA's 73%
  opex_pp     opex / revenue, points          -> NVDA operating-expense ratio
  tax_pp      tax rate, points                -> NVDA tax rate
  fy27_pct    NVDA FY2027 revenue, percent    -> NVDA's first projected year (e.g. an export ban)
Not modelled: VXUS and the bond funds other than BIL are left at their estimates; a rate rise is not passed into
bond prices. Education, not investment advice.
"""
import contextlib
import json
import os
import re

import ai_desk as ad

import integration as ig
import scenario as scn
import stock_valuation as sv

CHAT_TIMEOUT = int(os.environ.get("GENAI_CHAT_TIMEOUT", "45"))   # seconds to wait before showing the code results alone

e = ig.p1e                                     # Project 1's engine, imported unchanged

LIMITS = {"rf_bp": (-300, 300), "erp_pp": (-2.0, 3.0), "cod_bp": (-300, 500), "growth_pp": (-15.0, 10.0),
          "margin_pp": (-10.0, 5.0), "opex_pp": (-3.0, 5.0), "tax_pp": (-5.0, 10.0), "fy27_pct": (-10.0, 10.0)}
LABELS = {"rf_bp": "Risk-free rate (bp)", "erp_pp": "Equity risk premium (pp)", "cod_bp": "Cost of debt (bp)",
          "growth_pp": "Revenue growth (pp a year)", "margin_pp": "Operating / gross margin (pp)",
          "opex_pp": "Opex / revenue (pp)", "tax_pp": "Tax rate (pp)", "fy27_pct": "NVDA FY2027 revenue (%)"}
ZERO = {k: 0.0 for k in LIMITS}
PRESETS = {
    "Fed raises rates 100bp": {"rf_bp": 100, "cod_bp": 100},
    "Fed cuts rates 100bp": {"rf_bp": -100, "cod_bp": -100},
    "Recession": {"erp_pp": 1.0, "growth_pp": -8.0, "margin_pp": -3.0, "opex_pp": 1.0, "fy27_pct": -5.0},
    "Chip export ban (China)": {"growth_pp": -4.0, "margin_pp": -1.0, "fy27_pct": -8.0},
    "Corporate tax rise": {"tax_pp": 4.0},
    "AI spending boom continues": {"growth_pp": 5.0, "margin_pp": 1.0, "fy27_pct": 5.0},
}
P2_MIX = [65, 0, 0, 20, 15]


def full(params):
    return {**ZERO, **{k: float(v) for k, v in (params or {}).items() if k in LIMITS}}


def check(params):
    """Problems with an event: unknown keys, non-numbers, values outside the stated limits."""
    probs = []
    for k, v in (params or {}).items():
        if k not in LIMITS:
            probs.append(f"unknown input '{k}'")
            continue
        try:
            v = float(v)
        except (TypeError, ValueError):
            probs.append(f"{LABELS[k]}: '{v}' is not a number")
            continue
        lo, hi = LIMITS[k]
        if not lo <= v <= hi:
            probs.append(f"{LABELS[k]}: {v:g} outside the allowed range {lo:g} to {hi:g}")
    return probs


# ---------------------------------------------------------------- NVIDIA through Project 1's engine
@contextlib.contextmanager
def _cost_of_debt(shift):
    """Feed P1's WACC a shifted cost of debt without editing the engine."""
    orig = e.bridge_for

    def patched(inputs):
        b, br = orig(inputs)
        return {**b, "cost_of_debt": b["cost_of_debt"] + shift}, br
    e.bridge_for = patched
    try:
        yield
    finally:
        e.bridge_for = orig


def _nvda_run(p, beta):
    base = {**e.BASE_INPUTS, "cost_of_equity": e.BASE_INPUTS["cost_of_equity"] + ig.rate_gap()}
    inp = dict(base)
    inp["cost_of_equity"] += p["rf_bp"] / 1e4 + beta * p["erp_pp"] / 100
    inp["growth_shift"] += p["growth_pp"] / 100
    inp["gross_margin_shift"] += p["margin_pp"] / 100
    inp["opex_shift"] += p["opex_pp"] / 100
    inp["tax_rate"] += p["tax_pp"] / 100
    inp["fy27_revenue_pct"] += p["fy27_pct"] / 100
    with _cost_of_debt(p["cod_bp"] / 1e4):
        v = e.valuation(inp)
    per_share = ig.terminal_value_per_share(v, ig.TERMINAL_RONIC)["per_share"] if v["dcf"] else None
    ke = v["assumptions"]["cost_of_equity"]
    return {"v": v, "per_share": per_share, "clamped": v["clamped"], "valid": v["valid"],
            "implied_return": None if not per_share or per_share <= 0 else ig.implied_return(per_share, v["price"], ke) * 100}


def nvda(params):
    """NVIDIA before and after the event: WACC component by component, the five pro-forma years, value."""
    p = full(params)
    beta = sv.evaluate("NVDA")["beta"]["blume"]
    a, b = _nvda_run(ZERO, beta), _nvda_run(p, beta)
    wa, wb = a["v"]["wacc"], b["v"]["wacc"]
    rf0 = (e.MARKET["rf"] + ig.rate_gap()) * 100
    wacc = [("Risk-free rate %", rf0, rf0 + p["rf_bp"] / 100),
            ("Equity risk premium x beta %", None, None) if not p["erp_pp"] else
            ("ERP change x Blume beta %", 0.0, beta * p["erp_pp"]),
            ("Cost of equity %", wa["cost_of_equity"] * 100, wb["cost_of_equity"] * 100),
            ("Cost of debt, pre-tax %", wa["cost_of_debt_pretax"] * 100, wb["cost_of_debt_pretax"] * 100),
            ("Tax rate %", a["v"]["assumptions"]["tax_rate"] * 100, b["v"]["assumptions"]["tax_rate"] * 100),
            ("Cost of debt, after tax %", wa["cost_of_debt_after_tax"] * 100, wb["cost_of_debt_after_tax"] * 100),
            ("Weight of equity %", wa["weight_equity"] * 100, wb["weight_equity"] * 100),
            ("Weight of debt %", wa["weight_debt"] * 100, wb["weight_debt"] * 100),
            ("WACC %", wa["wacc"] * 100, wb["wacc"] * 100)]
    wacc = [r for r in wacc if r[1] is not None]
    lines = []
    fy_a = {r["year"]: r for r in a["v"]["fcff_rows"]}
    for ya, yb in zip(a["v"]["years"][1:], b["v"]["years"][1:]):
        fa, fb = fy_a.get(ya["year"], {}), {r["year"]: r for r in b["v"]["fcff_rows"]}.get(yb["year"], {})
        for lab, ka, kb in (("Revenue", ya["revenue"], yb["revenue"]),
                            ("Gross margin %", ya["gross_profit"] / ya["revenue"] * 100, yb["gross_profit"] / yb["revenue"] * 100),
                            ("Operating income", ya["operating_income"], yb["operating_income"]),
                            ("Net income", ya["net_income"], yb["net_income"]),
                            ("Free cash flow to the firm", fa.get("fcff"), fb.get("fcff"))):
            lines.append({"Year": f"FY{ya['year']}" if isinstance(ya["year"], int) else str(ya["year"]),
                          "Line": lab, "Before": ka, "After": kb})
    return {"wacc": wacc, "lines": lines, "price": a["v"]["price"],
            "value": (a["per_share"], b["per_share"]), "implied": (a["implied_return"], b["implied_return"]),
            "clamped": b["clamped"], "valid": b["valid"], "beta": beta}


# ---------------------------------------------------------------- the desk and the portfolio
MARGIN_SCALE = 5.0      # desk: each margin point of the event moves a company's margin by 5% of itself


def portfolio(params, ai=None, nv=None):
    p = full(params)
    ai = ai if ai is not None else ad.admitted_drivers(sv.dd.desk_tickers(), live=False)
    rows0, lt0 = scn.run(ai=ai)
    shifts = None
    if p["growth_pp"] or p["margin_pp"]:
        shifts = {}
        for r in rows0:
            m = ((r.get("history") or {}).get("margin_last") or 0) * 100
            shifts[r["ticker"]] = (p["growth_pp"], m * p["margin_pp"] * MARGIN_SCALE / 100)
    rows1, lt1 = scn.run(ai=ai, rf_shift_bp=p["rf_bp"], erp=sv.ERP + p["erp_pp"] / 100, stock_shifts=shifts)
    base = {r["ticker"]: r for r in rows0}
    desk = []
    for r in rows1:
        r0 = base.get(r["ticker"])
        if r0 and r.get("covered") and r0.get("covered"):
            v0, v1 = r0["cases"]["Base"]["per_share"], r["cases"]["Base"]["per_share"]
            if v0 and v1:
                desk.append({"Ticker": r["ticker"], "Value before": v0, "Value after": v1,
                             "Change %": (v1 / v0 - 1) * 100, "VTI weight %": (r.get("vti_weight") or 0) * 100})
    import fund_forward as ff
    vx = ff.forward_return("VXUS")
    est = ig.base_estimates()
    bil0 = est["returns"][est["tickers"].index("BIL")]
    # VTI as the Decision tab values it: NVIDIA's slice from Project 1's engine (here: before and after the event)
    nv = nv or nvda(p)
    p1_lt = sv.look_through(rows0, "Base", use_p1_for_nvda=True)
    w_nv = next((r.get("vti_weight") or 0) for r in rows0 if r["ticker"] == "NVDA")
    nv_desk = {r["ticker"]: r for r in rows1}["NVDA"]["cases"]["Base"]["implied_return"] - \
        {r["ticker"]: r for r in rows0}["NVDA"]["cases"]["Base"]["implied_return"]
    nv_p1 = (nv["implied"][1] or 0) - (nv["implied"][0] or 0)
    vti0 = p1_lt["vti_new"]
    vti1 = vti0 + (lt1["Base"]["vti_new"] - lt0["Base"]["vti_new"]) - w_nv * nv_desk + w_nv * nv_p1
    j0 = scn.judge_mix(P2_MIX, vti0, vx)
    e1 = scn.estimates_with_vti(vti1, vx)
    r_ = list(e1["returns"]); r_[e1["tickers"].index("BIL")] = bil0 + p["rf_bp"] / 100
    j1 = scn.pr.judge([w / 100 for w in P2_MIX], scn.pr.with_returns(e1, r_))
    return {"desk": sorted(desk, key=lambda d: d["Change %"]), "vti": (vti0, vti1), "bil": (bil0, bil0 + p["rf_bp"] / 100),
            "judge": (j0, j1)}


# ---------------------------------------------------------------- AI: interpret, exposure, explain
INTERPRET_SYSTEM = (
    "You turn a question about a market event into model inputs. Answer with one JSON object and nothing else, "
    "with these keys (numbers; 0 if the event does not move it): "
    + ", ".join(f'"{k}" ({LABELS[k]}, allowed {lo:g} to {hi:g})' for k, (lo, hi) in LIMITS.items())
    + ', plus "event": a short name, and "why": one sentence on how the event moves those inputs. '
      "If the user states a size (for example 1% or 50 basis points), use exactly that size. Do not invent events "
      "that were not asked about.")


def _code_match(text):
    """Code's own reading of the question (used when the AI is unavailable): preset keywords and a stated size."""
    t = text.lower()
    size = None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(bp|basis|%|percent|pp|point)", t)
    if m:
        size = float(m.group(1)) * (1 if m.group(2) in ("bp", "basis") else 100)
    if "rate" in t or "fed" in t or "yield" in t:
        sign = -1 if any(w in t for w in ("cut", "lower", "fall", "drop", "down", "decline")) else 1
        bp = sign * (size or 100)
        return f"Rates {'+' if bp > 0 else ''}{bp:g}bp", {"rf_bp": bp, "cod_bp": bp}
    for key, words in (("Recession", ("recession", "downturn", "slowdown")),
                       ("Chip export ban (China)", ("export", "china", "ban", "tariff")),
                       ("Corporate tax rise", ("tax",)),
                       ("AI spending boom continues", ("boom", "ai spending", "demand surge"))):
        if any(w in t for w in words):
            return key, dict(PRESETS[key])
    return None, None


def interpret(text, live=None, timeout=None):
    """{event, params, why, source, status, problems}. AI first; code's keyword reading when the AI is down."""
    try:
        r = ad.ask("event", INTERPRET_SYSTEM, f"QUESTION: {text}", live=live, timeout=timeout or CHAT_TIMEOUT)
        raw = r.get("raw")
    except Exception as err:
        raw, r = None, {"status": f"AI service unavailable ({ad.short_reason(err)})"}
    if raw:
        try:
            m = re.search(r"\{.*\}", raw, re.S)
            obj = json.loads(m.group(0))
            params = {k: obj.get(k, 0) or 0 for k in LIMITS}
            probs = check(params)
            if not probs and any(float(v) for v in params.values()):
                return {"event": str(obj.get("event") or "Event")[:60], "params": full(params),
                        "why": str(obj.get("why") or "")[:300], "source": "AI (GenAI Studio), checked against the limits",
                        "status": "admitted", "problems": []}
            fallback_reason = "; ".join(probs) or "the AI moved no input"
        except Exception as err:
            fallback_reason = f"unparseable AI answer ({ad.short_reason(err)})"
    else:
        fallback_reason = r.get("status", "no AI answer")
    name, params = _code_match(text)
    if not params:
        return {"event": None, "params": None, "why": "", "source": "code", "status": "not understood",
                "problems": [fallback_reason]}
    return {"event": name, "params": full(params), "why": "Matched to a preset by code: " + fallback_reason,
            "source": "code (keyword match)", "status": "fallback", "problems": []}


def exposure(ticker, event_name, live=None, timeout=None):
    """AI reads the company's 10-K MD&A for how exposed it is to the event; guard: the quote must be verbatim."""
    path = sv.os.path.join(sv.dd.DESK, "mdna", f"{ticker}.txt")
    if not sv.os.path.exists(path):
        return {"status": "no MD&A on file"}
    text = open(path, encoding="utf-8").read()[:9000]
    system = ("You read a company's MD&A. Answer with one JSON object: {\"exposure\": \"high\" | \"medium\" | \"low\", "
              "\"quote\": the one sentence from the text that best shows the exposure, copied exactly}. Use only the text.")
    try:
        r = ad.ask("exposure", system, f"EVENT: {event_name}\n\nMD&A:\n<<<\n{text}\n>>>", live=live, timeout=timeout or CHAT_TIMEOUT)
    except Exception as err:
        return {"status": f"AI service unavailable ({ad.short_reason(err)})"}
    if not r.get("raw"):
        return {"status": r.get("status")}
    try:
        obj = json.loads(re.search(r"\{.*\}", r["raw"], re.S).group(0))
    except Exception:
        return {"status": "refused: unparseable"}
    q = str(obj.get("quote") or "")
    if not q or ad._quote_form(q) not in ad._quote_form(text):
        return {"status": "refused: quote not found verbatim in the MD&A"}
    return {"status": "admitted", "exposure": obj.get("exposure"), "quote": q}


def facts_text(name, params, nv, pf):
    p = full(params)
    lines = [f"Event: {name}"] + [f"{LABELS[k]}: {v:g}" for k, v in p.items() if v]
    lines += [f"NVIDIA {lab}: {a:.2f} before, {b:.2f} after" for lab, a, b in nv["wacc"] if lab.startswith(("WACC", "Cost of equity"))]
    if nv["value"][0] and nv["value"][1]:
        lines.append(f"NVIDIA value per share: {nv['value'][0]:.2f} before, {nv['value'][1]:.2f} after; price {nv['price']:.2f}")
    lines.append(f"VTI return estimate: {pf['vti'][0]:.2f}% before, {pf['vti'][1]:.2f}% after")
    j0, j1 = pf["judge"]
    lines.append(f"Riverbend portfolio return: {j0['measures']['return']:.2f}% before, {j1['measures']['return']:.2f}% after; "
                 f"objective 6.5%")
    if pf["desk"]:
        lo, hi = pf["desk"][0], pf["desk"][-1]
        lines.append(f"Most hurt: {lo['Ticker']} {lo['Change %']:.1f}%; least hurt or helped: {hi['Ticker']} {hi['Change %']:.1f}%")
    return "\n".join(lines)


def explain(facts, live=None, timeout=None):
    system = ("Explain to an investment committee, in at most 90 words, how this market event moves the company's "
              "cost of capital and cash flows and what that means for the portfolio. Use only numbers from FACTS, "
              "exactly as written. No arithmetic, no advice; the decision is the committee's.")
    try:
        r = ad.ask("event_explain", system, f"FACTS:\n{facts}", live=live, timeout=timeout or CHAT_TIMEOUT)
    except Exception as err:
        return {"text": None, "status": f"AI service unavailable ({ad.short_reason(err)})"}
    if not r.get("raw"):
        return {"text": None, "status": r.get("status")}
    bad = ad.unsupported_numbers(r["raw"], facts)
    return {"text": None if bad else r["raw"].strip(), "status": "refused" if bad else "admitted",
            "problems": [f"numbers not in the facts: {', '.join(bad)}"] if bad else []}

"""Capstone: Integrated Financial Analysis System. One app over both projects.

Layout only: every number comes from integration.py, which calls Project 1's engine
(project1-nvda/analysis.py, engine.py) and Project 2's engine (project2-portfolio/process.py,
client_mandate.py, signal_rule.py), and from ai_triggers.py for the AI component.
Run: streamlit run app.py
"""
import pandas as pd
import streamlit as st

import ai_desk as ad
import ai_triggers as ai
import integration as ig
import stock_valuation as sv

st.set_page_config(page_title="Capstone: NVDA valuation x Riverbend mandate", layout="wide")
st.title("Integrated financial analysis: NVDA valuation × Riverbend Reserve mandate")
st.caption("**AI use.** Built with Claude Code (Anthropic). Inside the system, Purdue GenAI Studio reads company "
           "filings and writes memos and notes; code checks everything it returns before it is used. The analysis "
           "and the decision are the student's. **Education, not investment advice.** A FIN 43900 capstone on a "
           "hypothetical client.")


@st.cache_data(show_spinner="Running Project 1's valuation (cases, reverse DCF)...")
def corporate():
    res = ig.corporate()
    return {k: res[k] for k in ("price", "per_share", "cases", "recommendation", "decision", "wacc", "valid", "checks_failed")}, ig.nvda_handoff(res)


@st.cache_data(show_spinner="Running the constrained search under each case...")
def integrated(weight, horizon):
    h = corporate()[1]
    cases = [{**c, "implied_return": ig.implied_return(c["value"], c["price"], c["cost_of_equity"] / 100, horizon) * 100}
             for c in h["cases"]]
    h = {**h, "cases": cases, "horizon_years": horizon}
    it = ig.run_integrated(h, weight=weight)
    return h, it, ig.contradiction_test(h, it), ig.shared_rate_test()


with st.sidebar:
    import os as _os
    import re as _re
    st.header("Connections")
    st.caption("Needed only for live actions: refreshing data, evaluating a new stock, live AI calls. Everything "
               "else runs offline on the committed caches. Kept for this session only, never saved.")
    _ua = _os.environ.get("SEC_USER_AGENT", "").strip()
    _name0, _, _mail0 = _ua.rpartition(" ") if "@" in _ua else ("", "", "")
    sec_name = st.text_input("Your name (SEC contact)", value=_name0)
    sec_mail = st.text_input("Your email (SEC contact)", value=_mail0,
                             help="The SEC asks every automated client to identify itself with a contact email.")
    if sec_mail and not _re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", sec_mail):
        st.warning("Enter a valid email address.")
    elif sec_name and sec_mail:
        _os.environ["SEC_USER_AGENT"] = f"{sec_name.strip()} {sec_mail.strip()}"
    key = st.text_input("Purdue GenAI Studio API key", type="password",
                        placeholder="loaded from .env" if _os.environ.get("GENAI_API_KEY") else "")
    if key:
        _os.environ["GENAI_API_KEY"] = key.strip()
    st.write(f"SEC: {'ready' if _os.environ.get('SEC_USER_AGENT') else 'not set'} · "
             f"GenAI: {'ready' if _os.environ.get('GENAI_API_KEY') else 'not set'}")
    st.divider()
    st.header("Hand-off inputs")
    weight = st.slider("NVDA weight inside VTI (%)", 0.0, 12.0, ig.NVDA_IN_VTI * 100, 0.5,
                       help=f"Source: {ig.NVDA_IN_VTI_SOURCE}. Move it to test sensitivity; at the source value the desk "
                            "uses every stock's own N-PORT weight.") / 100
    horizon = st.slider("Years for price to converge to value", 3, 10, ig.HORIZON_YEARS)
    st.caption(f"Base: {ig.NVDA_IN_VTI * 100:.2f}% ({ig.NVDA_IN_VTI_SOURCE}) and 5 years. "
               "Every number on every tab is recomputed from the two engines.")

p1, _ = corporate()
h, it, con, rate = integrated(weight, horizon)

t_mb, t_dec, t_int, t_desk, t_ai = st.tabs(
    ["Morning Book", "Decision", "Integrated analysis: NVDA → Riverbend", "Stock desk (AI-assisted)", "AI triggers"])


@st.cache_data(show_spinner="Valuing the desk...")
def desk_run(use_ai, nvda_w, _cache_version, desk_key=()):
    tickers = sv.dd.desk_tickers()
    admitted = ad.admitted_drivers(tickers, live=False) if use_ai else {}
    rows = sv.desk(ai=admitted)
    w = sv.vti_weights(rows, None if abs(nvda_w - ig.NVDA_IN_VTI) < 1e-9 else nvda_w)   # source value: N-PORT
    for r in rows:
        r["vti_weight"] = w.get(r["ticker"])
    return rows, admitted, {c: sv.look_through(rows, c) for c in ("Low", "Base", "High")}


def cache_version():
    d = __import__("os").path.join(sv.dd.ROOT, "data", "ai_cache")
    return len(__import__("os").listdir(d)) if __import__("os").path.isdir(d) else 0

@st.cache_data(show_spinner="Building the Morning Book from the committed caches...")
def morning(as_of, prev):
    import morning_book as mb
    return mb.build(as_of, prev)


with t_mb:
    import datetime as _dt
    import ai_filings as af
    import market_data as md
    import morning_book as mb
    st.subheader("Morning Book: is anything wrong today, what is close to wrong, what changed?")
    c1, c2 = st.columns(2)
    as_of = c1.date_input("As of", _dt.date(2026, 9, 30), min_value=_dt.date(2026, 9, 30)).isoformat()
    prev = c2.date_input("Compare with (previous book)", _dt.date(2026, 9, 30),
                         min_value=_dt.date(2026, 9, 30)).isoformat()
    prev = prev if prev < as_of else None
    st.caption("Runs offline on committed caches (data/market/). Only data published or filed on or before the "
               "as-of date is used. The portfolio is the system's decision as of 2026-09-30; a later date moves "
               "the rates, filings and triggers, not the weights.")
    if st.button("Refresh live data (FRED, EDGAR)"):
        try:
            md.main()
            st.cache_data.clear()
            st.success("Refreshed; caches rewritten.")
        except BaseException as err:   # SystemExit when SEC_USER_AGENT is missing
            st.warning("Not refreshed: " + ("enter your name and email under Connections in the sidebar (the SEC requires a contact)" if "SEC_USER_AGENT" in str(err) else str(err)) + "; the cached view stays.")
    book = morning(as_of, prev)
    st.markdown(f"**Portfolio** " + " / ".join(f"{t} {w:g}" for t, w in zip(book["tickers"], book["weights"]))
                + f" · **{book['verdict']}**")
    st.markdown("**Trigger board**")
    st.dataframe(pd.DataFrame([{k: t[k] for k in ("status", "trigger", "now", "reverses_to", "source")}
                               for t in book["triggers"]]), hide_index=True, width='stretch')
    a, b = st.columns(2)
    with a:
        st.markdown("**Mandate room** (positive = room left, in the rule's units)")
        st.dataframe(pd.DataFrame([{"rule": r["rule"], "text": r["text"], "measured": round(r["measured"], 2),
                                    "room": round(r["room"], 2)} for r in book["headroom"]]),
                     hide_index=True, width='stretch')
        be = book["bill_breakeven"]
        if be is not None:
            st.write(f"BIL return at which M5 just holds: **{be:.2f}%**. BIL's estimate (its past return): "
                     f"{book['bil_estimate']:.2f}%; 3-month T-bill known today: {book['rates']['DTB3']['value']:.2f}%.")
    with b:
        st.markdown("**Rates, known at the as-of date**")
        st.dataframe(pd.DataFrame([{"series": k, "value": r["value"], "change": r["change"], "observed": r["observed"],
                                    "label": r["label"]} for k, r in book["rates"].items()]),
                     hide_index=True, width='stretch')
    st.markdown(f"**Filings since {prev or '7 days before'}** (item codes read by code from EDGAR)")
    if book["filings"]:
        rows_f = []
        for f in book["filings"]:
            r = af.read_8k(f, live=False) if f["watched"] and f["form"] == "8-K" else None
            rows_f.append({"filed": f["filed"], "ticker": f["ticker"], "form": f["form"], "items": ", ".join(f["items"]),
                           "flag": ", ".join(md.WATCH_ITEMS[c] for c in f["watched"]),
                           "what it says (AI, guarded)": (r["summary"] if r and r["admitted"] else
                                                          (f"not shown: {r['reason']}" if r else "")),
                           "link": f["url"]})
        st.dataframe(pd.DataFrame(rows_f), hide_index=True, width='stretch')
    else:
        st.write("None.")
    st.markdown("**Calendar** (next 10 trading days)")
    st.write(pd.DataFrame(book["calendar"]) if book["calendar"] else "No events entered in data/market/calendar.csv.")
    if prev:
        st.markdown("**What changed since the previous book**")
        for line in mb.what_changed(morning(prev, None), book) or ["Nothing."]:
            st.write("- " + line)
    note = af.morning_note(book, live=False)
    st.markdown("**Morning note** (AI, guarded: only numbers this page printed, no buy or sell wording, and it must "
                "name every fired trigger and the rule with the least room, or it is not shown)")
    st.write(note["note"] if note["admitted"] else f"No note: {note['reason']}.")

with t_dec:
    st.subheader("Two-part recommendation (docs/decision-memo.md)")
    c1, c2, c3 = st.columns(3)
    c1.metric("NVDA price, 23 Sep 2026", f"${p1['price']:.2f}")
    c2.metric("System's NVDA value, base (low to high)", f"${h['cases'][1]['value']:.2f}",
              f"${h['cases'][0]['value']:.2f} to ${h['cases'][2]['value']:.2f}", delta_color="off")
    c3.metric("NVDA held through VTI (Project 2 as submitted)", f"{con['p2_nvda_look_through_pct']:.2f}% of the reserve")
    st.markdown("**Part 1, the action:** adopt the system's answer as a pilot, BIL 60 / IEF 0 / LQD 0 / VTI 0 / VXUS 40, "
                "from Project 2's 65 / 0 / 0 / 20 / 15. No direct NVIDIA position: "
                f"{h['action'].lower()}. It passes M5 by 0.04 points.  \n"
                "**Part 2, the system:** revise. It works from a fresh clone and its checks caught three real problems, "
                "but the guards check facts, not judgment; the earnings-release triggers are still not known; and the "
                "recommended mix passes M5 by 0.04 points.")
    st.markdown("**How the two projects combine:** Project 1's view of NVIDIA, and the desk's view of VTI's other large "
                "holdings, replace their past returns inside Project 2's search: " +
                "; ".join(f"{r['run']} → {' / '.join(map(str, r['weights'])) if r['weights'] else 'no mix'} ({r['verdict']})"
                          for r in it["runs"]))

with t_int:
    st.caption("One flow through both projects: Project 1 values NVIDIA, the value becomes an expected return, "
               "Project 2's mandate search uses it, and the checks test the two against each other.")
    st.subheader("Step 1 · Corporate (Project 1): NVIDIA's value and implied return")
    st.write(f"Checks: {'all pass' if p1['valid'] else 'FAILED: ' + ', '.join(p1['checks_failed'])} · "
             f"WACC {p1['wacc']['wacc']:.2%}")
    st.dataframe(pd.DataFrame([{"Case": c["case"], "Value $/share": round(c["value"], 2), "Cost of equity %": c["cost_of_equity"],
                                f"Implied return % a year ({horizon}y)": round(c["implied_return"], 2)} for c in h["cases"]]),
                 hide_index=True)
    st.caption("Implied return = cost of equity + (value / price)^(1/years) − 1: what a holder earns if the price "
               "converges to the case value over the horizon. This is the input handed to the investment side.")

    st.subheader("Step 2 · Investment (Project 2): the mandate search with VTI's NVIDIA slice at the Project 1 view")
    st.write(f"NVDA's own return on P2's 58-month window: **{it['nvda_hist_return']:.2f}% a year** "
             f"(last close {it['nvda_last_close']}). VTI history: {it['vti_hist_return']:.2f}%. "
             f"VTI′ = VTI + w × (NVDA view − NVDA history), w = {it['nvda_in_vti']:.1f}%.")
    st.dataframe(pd.DataFrame([{
        "Run": r["run"], "NVDA return %": round(r["nvda_return"], 2), "VTI estimate %": round(r["vti_return"], 2),
        "BIL / IEF / LQD / VTI / VXUS": " / ".join(map(str, r["weights"])) if r["weights"] else "no mix passes",
        "Return %": None if r["return"] is None else round(r["return"], 2),
        "Volatility %": None if r["volatility"] is None else round(r["volatility"], 2),
        "Verdict": r["verdict"], "NVDA look-through %": None if r["nvda_look_through"] is None else round(r["nvda_look_through"], 2),
    } for r in it["runs"]]), hide_index=True)
    st.caption("Limitation: NVDA's weight in VTI was smaller early in the window, so a constant weight overstates "
               "NVDA's historical contribution and the size of the swap.")

    st.subheader("Step 3 · Cross-component checks")
    st.markdown("**Test 1: contradiction between the components**")
    st.write(f"Project 1 says **{h['action']}**. Project 2's portfolio holds **{con['p2_nvda_look_through_pct']:.2f}%** "
             f"of the reserve in NVDA through VTI.")
    st.write(f"Contradiction: **{'YES' if con['contradiction'] else 'no'}**. If NVDA fell to the P1 low-case value "
             f"({con['low_case_shock_pct']:.1f}%), the reserve would lose **{con['portfolio_loss_from_shock_pct']:.2f}%** "
             f"against a {con['loss_limit_pct']:.0f}% loss limit. Verdict with the low case as VTI's NVDA view: "
             f"**{con['verdict_under_low_case']}** ({' / '.join(map(str, con['weights_under_low_case'] or []))}).")
    st.markdown("**Test 2: failure of a shared input (risk-free rate)**")
    st.write(f"Project 1 as submitted uses **{rate['p1_rf']:.2f}%** (course convention). Project 2's DGS10 data, as known at "
             f"the September close ({rate['dgs10_date']}), says **{rate['dgs10']:.2f}%**: a {rate['gap_bp']:.0f} bp gap, "
             f"**{'FAIL' if rate['fails_as_submitted'] else 'pass'}** at a 25 bp tolerance. Aligning moves P1's base value "
             f"${rate['value_at_p1_rf']:.2f} → ${rate['value_at_dgs10']:.2f}; the action does not change.")
    st.write(f"**Fixed:** the integrated system now reruns every P1 case at {rate['system_rf']:.2f}% (each cost of equity "
             f"+{rate['gap_bp']:.0f} bp), the same rate the desk and the portfolio use. System test: "
             f"**{'FAIL' if rate['fails'] else 'PASS'}** (gap {rate['system_gap_bp']:.0f} bp). P1's engine and its own record are unchanged.")

with t_desk:
    st.subheader("VTI's largest holdings, valued with Project 1's method; AI reads each 10-K")
    use_ai = st.toggle("Use AI-proposed drivers where the guard admitted them", value=True)
    rows, admitted, lt = desk_run(use_ai, weight, cache_version(), tuple(sv.dd.desk_tickers()))
    st.caption(f"As of {rows[0]['price_date']}. Risk-free {rows[0]['rf'] * 100:.2f}% (DGS10 known {rows[0]['rf_date']}, the same "
               f"source as the portfolio), ERP {sv.ERP:.2%}, terminal growth {sv.TERMINAL_GROWTH:.0%}, RONIC {sv.RONIC:.0%}. "
               f"VTI weights from Vanguard's N-PORT holdings (NVDA {weight:.2%}). AI drivers admitted for {len(admitted)} stocks.")
    table = []
    for r in rows:
        if not r["covered"]:
            table.append({"Ticker": r["ticker"], "Status": "not covered: " + (r.get("reason") or "")})
            continue
        c = r["cases"]
        table.append({"Ticker": r["ticker"], "VTI weight %": round(r["vti_weight"] * 100, 2), "Price": round(r["price"], 2),
                      "Low": None if c["Low"]["per_share"] is None else round(c["Low"]["per_share"], 2),
                      "Base": round(c["Base"]["per_share"], 2),
                      "High": None if c["High"]["per_share"] is None else round(c["High"]["per_share"], 2),
                      "Implied return %": None if c["Base"]["implied_return"] is None else round(c["Base"]["implied_return"], 1),
                      "History %": round(r["hist_return"], 1),
                      "Growth shift price needs (pp)": None if r["reverse_growth_shift"] is None else round(r["reverse_growth_shift"] * 100, 1),
                      "Drivers": "AI (admitted)" if r["ticker"] in admitted else "code default", "Status": "valued"})
    st.dataframe(pd.DataFrame(table), hide_index=True)
    st.markdown("**Hand-off to the portfolio:** every valued stock's history inside VTI is swapped for its implied return.")
    st.dataframe(pd.DataFrame([{"Case": c, "Share of VTI valued %": round(x["covered_weight"] * 100, 1),
                                "VTI estimate %": f"{x['vti_hist']:.2f} → {x['vti_new']:.2f}",
                                "BIL / IEF / LQD / VTI / VXUS": " / ".join(map(str, x["weights"])) if x["weights"] else "no mix passes",
                                "Verdict": x["verdict"]} for c, x in lt.items()]), hide_index=True)
    st.caption("Asymmetry: VXUS's history is still used as its estimate; its holdings are not valued.")

    with st.expander("Evaluate another stock (any US-listed SEC registrant; same pipeline as the desk)"):
        import new_stock as ns
        st.caption("Fetches 10-K facts filed by 2026-09-30, the latest 10-K's MD&A and prices to 2026-09-30 (needs internet "
                   "and your SEC contact in the sidebar), values it with the desk's engine, and shows what the look-through would do. "
                   "Optional AI calls go through the same guards (needs the GenAI key in the sidebar; each call can take a minute). "
                   "A stock is a what-if until you add it to the desk.")
        c1, c2 = st.columns([1, 2])
        new_t = c1.text_input("Ticker", max_chars=10, placeholder="e.g. MU").strip().upper()
        want_ai = c2.checkbox("Also run its AI calls (drivers, three memos, brief)")
        if st.button("Evaluate", disabled=not new_t):
            with st.spinner(f"Fetching and valuing {new_t}..."):
                try:
                    st.session_state["new_stock"] = ns.evaluate_new(new_t, ai=want_ai, live=True if want_ai else None)
                except BaseException as err:     # SystemExit when SEC_USER_AGENT is missing
                    st.session_state["new_stock"] = {"ticker": new_t, "result": None, "problems": [
                        "enter your name and email under Connections in the sidebar (the SEC requires a contact)"
                        if "SEC_USER_AGENT" in str(err) else str(err)]}
        r = st.session_state.get("new_stock")
        if r:
            if r["result"] is None:
                st.warning(f"{r['ticker']}: not evaluated: {'; '.join(r['problems'])}")
            else:
                res = r["result"]
                for p_ in r["problems"]:
                    st.caption("Note: " + p_)
                st.markdown(f"**{res['company']} ({r['ticker']})**, price ${res['price']:.2f} on {res['price_date']}")
                if not res["covered"]:
                    st.info("Not valued: " + (res.get("reason") or ""))
                else:
                    cs = res["cases"]
                    f_ = lambda v: "n/a" if v is None else f"${v:,.2f}"   # noqa: E731
                    m1, m2, m3, m4 = st.columns(4)
                    m1.write(f"Value low / base / high: {f_(cs['Low']['per_share'])} / {f_(cs['Base']['per_share'])} / {f_(cs['High']['per_share'])}")
                    ir = cs["Base"]["implied_return"]
                    m2.write(f"Implied return: {'n/a' if ir is None else f'{ir:+.1f}%'} a year (history {res['hist_return']:.1f}%)")
                    m3.write(f"Weight in VTI: {res['vti_weight'] * 100:.2f}%")
                    m4.write(f"Drivers: {r['drivers']}")
                    w, wo = r["what_if"]["with"], r["what_if"]["without"]
                    if wo:
                        st.write(f"What-if: VTI estimate {wo['vti_new']:.2f}% → {w['vti_new']:.2f}% with {r['ticker']}; portfolio "
                                 f"{' / '.join(map(str, wo['weights']))} → {' / '.join(map(str, w['weights']))}, {w['verdict']}.")
                    if r.get("ai"):
                        a_ = r["ai"]
                        st.write(f"AI: drivers {a_['drivers']['status']} "
                                 f"{'(' + '; '.join(a_['drivers'].get('problems') or []) + ')' if a_['drivers'].get('problems') else ''}; "
                                 f"memos {', '.join(m['status'] for m in a_['memos'].values())}; brief {a_.get('brief', {}).get('status')}")
                if r.get("on_desk"):
                    if r["ticker"] not in sv.dd.POOL and st.button(f"Remove {r['ticker']} from the desk"):
                        ns.remove(r["ticker"])
                        st.cache_data.clear()
                        st.success("Removed; the desk and the decision are back to the committed basket.")
                elif st.button(f"Add {r['ticker']} to the desk"):
                    ns.add(r["ticker"], note="added from the app")
                    st.cache_data.clear()
                    st.success(f"{r['ticker']} added (data/desk/added.json). The desk, look-through and Morning Book now "
                               "include it; commit the file and its data to make it part of the record.")

    covered = [r["ticker"] for r in rows if r["covered"]]
    pick = st.selectbox("Stock detail", covered)
    r = next(x for x in rows if x["ticker"] == pick)
    live_ok = bool(__import__("os").environ.get("GENAI_API_KEY"))
    if not live_ok:
        st.caption("Live AI buttons need the GenAI Studio key (sidebar, Connections).")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**{r['company']}** · drivers: {r['drivers']['source']}")
        st.write("Growth path: " + " / ".join(f"{g:.1%}" for g in r["drivers"]["growth"]) + f" · margin {r['drivers']['margin']:.1%}")
        hist_ = r["history"]
        st.write(f"Filed margins {', '.join(f'{m:.1%}' for m in hist_['margins'])} · sales-to-capital {hist_['s2c']:.2f} · "
                 f"SBC {hist_['sbc']:.1%} of revenue · tax {hist_['tax']:.1%} · beta {r['beta']['blume']:.2f} (raw {r['beta']['raw']:.2f})")
        d = ad.propose_drivers(pick, live=False)
        if st.button("Ask AI for drivers (live)", disabled=not live_ok, help=None if live_ok else "set GENAI_API_KEY"):
            d = ad.propose_drivers(pick, live=True)
            st.cache_data.clear()
        st.write(f"AI driver proposal: **{d['status']}**")
        for p in d["problems"]:
            st.warning(p)
        if d.get("proposal"):
            st.json(d["proposal"])
    with c2:
        for persona in ad.PERSONAS:
            m = ad.investor_memo(pick, persona, live=False)
            with st.expander(f"{persona.replace('_', ' ').title()}: {m['decision']} (code) · memo {m['status']}"):
                st.write(m["checks"])
                if m["memo"]:
                    st.markdown(m["memo"])
                for p in m["problems"]:
                    st.warning(p)
        if st.button("Write memos and brief (live)", disabled=not live_ok):
            for persona in ad.PERSONAS:
                ad.investor_memo(pick, persona, live=True)
            ad.committee_brief(r, live=True)
            st.rerun()
        b = ad.committee_brief(r, live=False)
        st.markdown(f"**Committee brief:** " + (b["brief"] or ("not yet written for these numbers; add the GenAI key in "
                    "the sidebar and press Write memos and brief" if not live_ok else "not yet written; press Write memos and brief")))
        for p in b["problems"]:
            st.warning(p)

with t_ai:
    st.subheader("AI component: read an earnings release, extract the trigger figures, guard the output")
    st.caption(f"Purdue GenAI Studio, model `{ai.GENAI_MODEL}`. The model extracts; code checks every number "
               "against the text and decides the triggers.")
    up = st.file_uploader("Earnings release as plain text (.txt)", type="txt")
    text = up.read().decode("utf-8", "replace") if up else st.text_area("…or paste the release text", height=150)
    mode = st.radio("Route", ["Live API call", "Manual protocol (paste the model's output)"], horizontal=True)
    pasted = st.text_area("Model output to check", height=120) if mode.startswith("Manual") else None
    if text and st.button("Run extraction"):
        try:
            r = ai.extract_trigger_facts(text) if mode.startswith("Live") else ai.run_manual(text, pasted or None)
        except Exception as err:
            st.error(f"API call failed: {err}. Switch to the manual protocol; the prompt is below.")
            r = ai.run_manual(text)
        st.write(f"Admissible: **{'YES' if r['admissible'] else 'NO'}**")
        for p in r["problems"]:
            st.warning(p)
        if r["triggers"]:
            st.dataframe(pd.DataFrame(r["triggers"]), hide_index=True)
        with st.expander("Exact prompt sent"):
            st.code(r["prompt"])
        if r.get("raw"):
            with st.expander("Raw model output"):
                st.code(r["raw"])

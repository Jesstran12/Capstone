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
st.caption("**AI use.** Built with Claude Code (Anthropic); the running system calls Purdue GenAI Studio to "
           "read earnings releases (AI triggers tab). The analysis and the decision are the student's. "
           "**Education, not investment advice.** A FIN 43900 capstone on a hypothetical client.")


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
    st.header("Hand-off inputs")
    weight = st.slider("NVDA weight inside VTI (%)", 0.0, 12.0, ig.NVDA_IN_VTI * 100, 0.5,
                       help="Judgment pending verification against Vanguard's holdings file as of 2026-09-30.") / 100
    horizon = st.slider("Years for price to converge to value", 3, 10, ig.HORIZON_YEARS)
    st.caption("Base: 6.5% and 5 years. Every number on every tab is recomputed from the two engines.")

p1, _ = corporate()
h, it, con, rate = integrated(weight, horizon)

t_dec, t_desk, t_corp, t_inv, t_cross, t_ai = st.tabs(
    ["Decision", "Stock desk (AI-assisted)", "Corporate: NVDA", "Investment: Riverbend + hand-off",
     "Cross-component tests", "AI triggers"])


@st.cache_data(show_spinner="Valuing the desk...")
def desk_run(use_ai, nvda_w, _cache_version):
    tickers = [t for t in sv.dd.POOL if __import__("os").path.exists(f"{sv.DESK}/facts/{t}.json")]
    admitted = ad.admitted_drivers(tickers, live=False) if use_ai else {}
    rows = sv.desk(ai=admitted)
    w = sv.vti_weights(rows, nvda_w)
    for r in rows:
        r["vti_weight"] = w.get(r["ticker"])
    return rows, admitted, {c: sv.look_through(rows, c) for c in ("Low", "Base", "High")}


def cache_version():
    d = __import__("os").path.join(sv.dd.ROOT, "data", "ai_cache")
    return len(__import__("os").listdir(d)) if __import__("os").path.isdir(d) else 0

with t_dec:
    st.subheader("Two-part recommendation (draft: the student writes the final call)")
    c1, c2, c3 = st.columns(3)
    c1.metric("NVDA price, 23 Sep 2026", f"${p1['price']:.2f}")
    c2.metric("DCF value, base (low to high)", f"${p1['per_share']:.0f}",
              f"${p1['cases'][0]['per_share']:.0f} to ${p1['cases'][2]['per_share']:.0f}", delta_color="off")
    c3.metric("NVDA held through VTI", f"{con['p2_nvda_look_through_pct']:.2f}% of the reserve")
    st.markdown(f"**Corporate call:** {p1['recommendation']['action']}.  \n"
                f"**Investment call (Project 2):** pilot BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15; reject the DGS10 signal.")
    st.markdown("**What the integration adds:** " +
                ("the P1 view of NVDA changes the P2 answer: " +
                 "; ".join(f"{r['run']} → {' / '.join(map(str, r['weights'])) if r['weights'] else 'no mix'} ({r['verdict']})"
                           for r in it["runs"])))
    st.info("System status for decision use, and the action with its conditions, are set in docs/decision-memo.md "
            "after the Locked Changed-Input run.")

with t_desk:
    st.subheader("VTI's largest holdings, valued with Project 1's method; AI reads each 10-K")
    use_ai = st.toggle("Use AI-proposed drivers where the guard admitted them", value=True)
    rows, admitted, lt = desk_run(use_ai, weight, cache_version())
    st.caption(f"As of {rows[0]['price_date']}. Risk-free {rows[0]['rf'] * 100:.2f}% (DGS10 known {rows[0]['rf_date']}, the same "
               f"source as the portfolio), ERP {sv.ERP:.2%}, terminal growth {sv.TERMINAL_GROWTH:.0%}, RONIC {sv.RONIC:.0%}. "
               f"VTI weights from market caps, scaled so NVDA = {weight:.1%}. AI drivers admitted for {len(admitted)} stocks.")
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

    covered = [r["ticker"] for r in rows if r["covered"]]
    pick = st.selectbox("Stock detail", covered)
    r = next(x for x in rows if x["ticker"] == pick)
    live_ok = bool(__import__("os").environ.get("GENAI_API_KEY"))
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
        st.markdown(f"**Committee brief:** {b['brief'] or b['status']}")
        for p in b["problems"]:
            st.warning(p)

with t_corp:
    st.subheader("Project 1: NVDA FCFF DCF (engine unchanged)")
    st.write(f"Checks: {'all pass' if p1['valid'] else 'FAILED: ' + ', '.join(p1['checks_failed'])} · "
             f"WACC {p1['wacc']['wacc']:.2%}")
    st.dataframe(pd.DataFrame([{"Case": c["case"], "Value $/share": round(c["value"], 2), "Cost of equity %": c["cost_of_equity"],
                                f"Implied return % a year ({horizon}y)": round(c["implied_return"], 2)} for c in h["cases"]]),
                 hide_index=True)
    st.caption("Implied return = cost of equity + (value / price)^(1/years) − 1: what a holder earns if the price "
               "converges to the case value over the horizon. This is the input handed to the investment side.")

with t_inv:
    st.subheader("Project 2: the mandate search, with VTI's NVDA slice swapped to the P1 view")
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

with t_cross:
    st.subheader("Test 1: contradiction between the components")
    st.write(f"Project 1 says **{h['action']}**. Project 2's portfolio holds **{con['p2_nvda_look_through_pct']:.2f}%** "
             f"of the reserve in NVDA through VTI.")
    st.write(f"Contradiction: **{'YES' if con['contradiction'] else 'no'}**. If NVDA fell to the P1 low-case value "
             f"({con['low_case_shock_pct']:.1f}%), the reserve would lose **{con['portfolio_loss_from_shock_pct']:.2f}%** "
             f"against a {con['loss_limit_pct']:.0f}% loss limit. Verdict with the low case as VTI's NVDA view: "
             f"**{con['verdict_under_low_case']}** ({' / '.join(map(str, con['weights_under_low_case'] or []))}).")
    st.subheader("Test 2: failure of a shared input (risk-free rate)")
    st.write(f"Project 1 as submitted uses **{rate['p1_rf']:.2f}%** (course convention). Project 2's DGS10 data, as known at "
             f"the September close ({rate['dgs10_date']}), says **{rate['dgs10']:.2f}%**: a {rate['gap_bp']:.0f} bp gap, "
             f"**{'FAIL' if rate['fails_as_submitted'] else 'pass'}** at a 25 bp tolerance. Aligning moves P1's base value "
             f"${rate['value_at_p1_rf']:.2f} → ${rate['value_at_dgs10']:.2f}; the action does not change.")
    st.write(f"**Fixed:** the integrated system now reruns every P1 case at {rate['system_rf']:.2f}% (each cost of equity "
             f"+{rate['gap_bp']:.0f} bp), the same rate the desk and the portfolio use. System test: "
             f"**{'FAIL' if rate['fails'] else 'PASS'}** (gap {rate['system_gap_bp']:.0f} bp). P1's engine and its own record are unchanged.")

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

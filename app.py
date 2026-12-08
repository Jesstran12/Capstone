"""Capstone: Integrated Financial Analysis System. One app over both projects.

Layout only: every number comes from integration.py, which calls Project 1's engine
(corporate/analysis.py, engine.py) and Project 2's engine (investment/process.py,
client_mandate.py, signal_rule.py), and from ai_triggers.py for the AI component.
Run: streamlit run app.py
"""
import os
import sys

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

import ai_desk as ad
import ai_triggers as ai
import integration as ig
import stock_valuation as sv

st.set_page_config(page_title="Capstone: NVDA valuation x Riverbend mandate", layout="wide")

st.title("Riverbend Reserve: Integrated Analysis Desk")
st.markdown("Project 1's company valuation (NVIDIA, then VTI's largest holdings) feeds Project 2's mandate "
            "search. **As of 30 Sep 2026.**")
with st.container(border=True):
    st.markdown(
        "**Start here.** The committee question: can Riverbend's $5m scholarship reserve earn its 6.5% objective "
        "(4% payout + 2.5% inflation)? **Answer: defer and ask the committee** — valued forward, no mix of the five "
        "funds reaches 6.5%.  \n"
        "**1 · Decision** the answer, its basis and the committee pack · **2 · Integrated analysis** how NVIDIA's "
        "value (Project 1) changes the mandate search (Project 2) · **3 · Stock desk** the same valuation for VTI's "
        "largest holdings, with AI-read filings · **4 · AI analyst** suggested stocks, their latest earnings, and "
        "what adding one does to the portfolio · **5 · What-if & event lab** change assumptions or ask about a "
        "market event · **6 · Projection** the reserve over 1-30 years · **7 · Morning Book** daily monitoring "
        "against the triggers.  \n"
        "One basis throughout: **forward** (what today's prices and filings imply; the decision's basis); "
        "**historical average** is shown only for comparison.")
st.info("**Point-in-time record.** Prices, filings and estimates are frozen at 30 Sep 2026 so every number can be "
        "reproduced. Moving the Morning Book's date updates rates, filings and triggers, not prices or values.", icon="📌")
st.caption("**AI use.** Built with Claude Code (Anthropic). Inside the app, Purdue GenAI Studio reads filings and "
           "proposes inputs; code checks every output and makes every decision. The analysis and the decision are mine. "
           "**Education, not investment advice:** a FIN 43900 course project on a hypothetical client.")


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


FUNDS = ["BIL", "IEF", "LQD", "VTI", "VXUS"]
FUND_NAME = {"BIL": "T-bills (BIL)", "IEF": "Treasuries 7-10y (IEF)", "LQD": "Corporate bonds (LQD)",
             "VTI": "US stocks (VTI)", "VXUS": "International stocks (VXUS)"}
COLORS = alt.Scale(domain=list(FUND_NAME.values()), range=["#4C78A8", "#72B7B2", "#54A24B", "#E45756", "#F58518"])
P2_MIX = [65, 0, 0, 20, 15]
FONT = "Source Sans Pro, sans-serif"   # Streamlit's own font, so chart labels match the page


@st.cache_data
def est_base():
    return ig.base_estimates()


@st.cache_data(show_spinner="Resampling 300 histories...")
def pass_prob(mix, fixed):
    import portfolio_tools as pt
    return pt.pass_probability(list(mix), dict(fixed))


@st.cache_data
def vxus_search(vxus, vti):
    import process as pr
    e = scn_est(vti, vxus)
    w = pr.constrained_portfolio(e)
    return None if w is None else [round(x * 100) for x in w]


def scn_est(vti, vxus):
    import scenario as scn
    return scn.estimates_with_vti(vti, vxus)


@st.cache_data(show_spinner="Solving each stock's implied risk premium...")
def implied_erps(_v):
    import scenario as scn
    a_ = ad.admitted_drivers(sv.dd.desk_tickers(), live=False)
    return {t: scn.implied_erp(t, a_) for t in sv.dd.desk_tickers()}


def cm_spend():
    import client_mandate as cm_
    return cm_.SPENDING_RATE


def judged(mix):
    import process as pr
    return pr.judge([w / 100 for w in mix], est_base())


def donut(mix, title):
    d = pd.DataFrame({"Fund": [FUND_NAME[t] for t in FUNDS], "Weight": mix})
    d = d[d.Weight > 0]
    base = alt.Chart(d, title=title).encode(theta=alt.Theta("Weight:Q", stack=True),
                                             color=alt.Color("Fund:N", scale=COLORS, legend=None),
                                             tooltip=["Fund", "Weight"])
    return (base.mark_arc(innerRadius=55, outerRadius=105) +
            base.mark_text(radius=128, fontSize=13, fontWeight=600, color="#E6E6E6", font=FONT).encode(text=alt.Text("label:N"))
            .transform_calculate(label="split(datum.Fund, ' (')[1] == null ? datum.Fund : "
                                       "replace(split(datum.Fund, '(')[1], ')', '') + ' ' + datum.Weight + '%'")
            ).properties(height=280)


def donut_any(weights, title):
    """Pie of any holdings, funds and stocks ({ticker: percent})."""
    d = pd.DataFrame([{"Holding": k, "Weight": v} for k, v in weights.items() if v])
    base = alt.Chart(d, title=title).encode(theta=alt.Theta("Weight:Q", stack=True),
                                             color=alt.Color("Holding:N", legend=None), tooltip=["Holding", "Weight"])
    return (base.mark_arc(innerRadius=50, outerRadius=95) +
            base.mark_text(radius=118, fontSize=12, fontWeight=600, color="#E6E6E6", font=FONT)
            .encode(text=alt.Text("label:N")).transform_calculate(label="datum.Holding + ' ' + datum.Weight + '%'")
            ).properties(height=250)


def crosshair(chart, data, x, y, color, fmt=",.1f", series=None):
    """Hover anywhere: a vertical line snaps to the nearest x and one popup lists every line's value there.
    `series` names the column(s) that tell the lines apart (default: the colour field)."""
    xf, yf = x.split(":")[0], y.split(":")[0]
    cols = series or [color.to_dict()["field"]]
    d = data.copy()
    d["_s"] = d[cols].astype(str).agg(" · ".join, axis=1)
    wide = d.pivot_table(index=xf, columns="_s", values=yf, aggfunc="first").reset_index()
    names = [c for c in wide.columns if c != xf]
    wide.columns = [xf] + [f"c{i}" for i in range(len(names))]
    sel = alt.selection_point(nearest=True, on="pointerover", fields=[xf], empty=False, clear="pointerout")
    tip = [alt.Tooltip(f"{x}", title=pretty(xf))] + [alt.Tooltip(f"c{i}:Q", title=n, format=fmt) for i, n in enumerate(names)]
    rule = alt.Chart(wide).mark_rule(color="#AAAAAA", strokeWidth=1).encode(
        x=alt.X(x), opacity=alt.condition(sel, alt.value(0.8), alt.value(0)), tooltip=tip).add_params(sel)
    dots = alt.Chart(data).mark_circle(size=70).encode(x=alt.X(x), y=alt.Y(y), color=color, tooltip=alt.value(None)
                                                       ).transform_filter(sel)
    return alt.layer(chart.encode(tooltip=alt.value(None)), rule, dots)


def pretty(name):
    """'cumulative_return' -> 'Cumulative return'."""
    t = str(name).replace("_", " ").strip()
    return t[:1].upper() + t[1:]


SMALL = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "per", "the", "to", "vs", "with", "into"}


def title_case(text):
    """Capitalise each main word of a heading; leave tickers, numbers and small words alone."""
    import re as _re
    out, first = [], True
    for tok in _re.split(r"(\s+)", str(text)):
        if not tok.strip():
            out.append(tok); continue
        lead = len(tok) - len(tok.lstrip("(\"'*_[`"))
        core = tok[lead:]
        if core and core[0].islower() and (first or core.lower().strip(".,:;)") not in SMALL) and "/" not in core:
            core = core[0].upper() + core[1:]
        core = "-".join(w[:1].upper() + w[1:] if i and w[:1].islower() else w for i, w in enumerate(core.split("-")))
        out.append(tok[:lead] + core)
        first = tok.rstrip().endswith(":")
    return "".join(out)


def growth_lines(mixes):
    e = est_base()
    out = []
    for name, mix in mixes.items():
        v = 100.0
        for m, r in zip(e["months"], e["monthly"]):
            v *= 1 + sum(w / 100 * x for w, x in zip(mix, r))
            out.append({"Month": m, "Mix": name, "Value of $100": round(v, 2)})
    return out


from streamlit.delta_generator import DeltaGenerator as _DG

_altair_chart = _DG.altair_chart


def _tidy(node, top=True):
    """Walk a chart spec: title-case chart titles, capitalise axis / legend / tooltip names (field names if unset)."""
    if isinstance(node, list):
        for n in node:
            _tidy(n, False)
        return
    if not isinstance(node, dict):
        return
    t = node.get("title")
    if isinstance(t, str):
        node["title"] = title_case(t)
    elif isinstance(t, dict) and isinstance(t.get("text"), str):
        t["text"] = title_case(t["text"])
    enc = node.get("encoding")
    if isinstance(enc, dict):
        for ch, e in enc.items():
            for item in (e if isinstance(e, list) else [e]):
                if isinstance(item, dict) and "field" in item:
                    if item.get("title") is None and "title" not in item:
                        item["title"] = pretty(item["field"])
                    elif isinstance(item.get("title"), str):
                        item["title"] = pretty(item["title"])
    for k, v in node.items():
        if k in ("layer", "hconcat", "vconcat", "concat", "spec"):
            _tidy(v, False)


def _upright(self, chart, *a, **k):
    """Every chart, in any column: upright x labels with vertical gridlines, tidy titles."""
    try:
        chart = chart.configure_axisX(labelAngle=0, grid=True, gridColor="#3a3a3a")
        spec = chart.to_dict()
        _tidy(spec)
        return self.vega_lite_chart(spec, width=k.get("width", "stretch"))
    except Exception:
        return _altair_chart(self, chart, *a, **k)


_DG.altair_chart = _upright
for _name in ("title", "header", "subheader"):
    def _wrap(orig):
        return lambda self, body, *a, **k: orig(self, title_case(body), *a, **k)
    setattr(_DG, _name, _wrap(getattr(_DG, _name)))
_tabs = _DG.tabs
_DG.tabs = lambda self, labels, *a, **k: _tabs(self, [title_case(l) for l in labels], *a, **k)
for _name in ("altair_chart", "title", "header", "subheader", "tabs"):     # st.<name> was bound at import: rebind
    setattr(st, _name, getattr(st._main, _name))


with st.sidebar:
    import datetime as _dt0
    AS_OF_ALL = st.date_input("As of", _dt0.date(2026, 9, 30), min_value=_dt0.date(2026, 9, 30),
                              max_value=_dt0.date.today(), key="as_of_global",
                              help="One date for the whole app: the Morning Book and the AI analyst's suggestions "
                                   "use only data on or before it. The decision itself stays as of 2026-09-30."
                              ).isoformat()
    st.markdown("[What this reuses from Projects 1 and 2](https://github.com/Jesstran12/Capstone/blob/main/docs/reused-from-projects.md)")
    import os as _os
    import re as _re
    _cx = st.expander("Connections (only for live data and AI)")
    _cx.caption("Needed only to refresh data, evaluate a new stock or make live AI calls. Everything else runs "
                "offline on the committed caches. Kept for this session only, never saved.")
    _ua = _os.environ.get("SEC_USER_AGENT", "").strip()
    _name0, _, _mail0 = _ua.rpartition(" ") if "@" in _ua else ("", "", "")
    sec_name = _cx.text_input("Your name (SEC contact)", value=_name0)
    sec_mail = _cx.text_input("Your email (SEC contact)", value=_mail0,
                             help="The SEC asks every automated client to identify itself with a contact email.")
    if sec_mail and not _re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", sec_mail):
        _cx.warning("Enter a valid email address.")
    elif sec_name and sec_mail:
        _os.environ["SEC_USER_AGENT"] = f"{sec_name.strip()} {sec_mail.strip()}"
    key = _cx.text_input("Purdue GenAI Studio API key", type="password",
                        placeholder="loaded from .env" if _os.environ.get("GENAI_API_KEY") else "")
    if key:
        _os.environ["GENAI_API_KEY"] = key.strip()
    _cx.write(f"SEC: {'ready' if _os.environ.get('SEC_USER_AGENT') else 'not set'} · "
             f"GenAI: {'ready' if _os.environ.get('GENAI_API_KEY') else 'not set'}")

p1, _ = corporate()
h, it, con, rate = integrated(ig.NVDA_IN_VTI, ig.HORIZON_YEARS)     # the committed base case
weight = ig.NVDA_IN_VTI

t_dec, t_int, t_desk, t_ai, t_lab, t_proj, t_mb = st.tabs(
    ["1 · Decision", "2 · Integrated analysis: NVDA → Riverbend", "3 · Stock desk (AI-assisted)", "4 · AI analyst",
     "5 · What-if lab & event lab", "6 · Projection", "7 · Morning Book"])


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
    as_of = AS_OF_ALL
    c1.metric("As of (set in the sidebar)", as_of)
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
    n = {s_: sum(t["status"] == s_ for t in book["triggers"]) for s_ in ("fired", "not known", "clear")}
    tight = min((r for r in book["headroom"] if r["rule"] not in ("M1", "M2")), key=lambda r: r["room"])
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Portfolio verdict", book["verdict"])
    k2.metric("Triggers fired", n["fired"])
    k3.metric("Not yet known", n["not known"], "data not in yet", delta_color="off")
    k4.metric("Least room", f"{tight['rule']}: {tight['room']:.2f}", tight["text"][:28], delta_color="off")
    k5.metric("New filings flagged", sum(bool(f["watched"]) for f in book["filings"]))
    if n["fired"]:
        for t in book["triggers"]:
            if t["status"] == "fired":
                st.error(f"**Fired:** {t['trigger']} — now: {t['now']}. Action: {t['reverses_to']}")
    st.markdown("**Portfolio** " + " / ".join(f"{t} {w:g}" for t, w in zip(book["tickers"], book["weights"])))
    st.markdown("**Trigger board** (what would change the decision, and how far each is)")
    icon = {"fired": "🔴 fired", "not known": "⚪ not known", "clear": "🟢 clear"}
    st.dataframe(pd.DataFrame([{"status": icon.get(t["status"], t["status"]), **{k: t[k] for k in
                                ("trigger", "now", "reverses_to", "source")}} for t in book["triggers"]]),
                 hide_index=True, width='stretch')
    a, b = st.columns(2)
    with a:
        st.markdown("**Mandate room** (positive = room left, in the rule's units)")
        hr = pd.DataFrame([{"Rule": f"{r['rule']} {r['text'][:30]}", "Room": round(r["room"], 2)}
                           for r in book["headroom"] if r["rule"] not in ("M1", "M2")])
        st.altair_chart(alt.Chart(hr).mark_bar().encode(
            x=alt.X("Room:Q", scale=alt.Scale(type="symlog"), title="room left (log scale)"),
            y=alt.Y("Rule:N", sort="x", title=None),
            color=alt.condition("datum.Room < 1", alt.value("#E45756"), alt.value("#54A24B")),
            tooltip=["Rule", "Room"]).properties(height=alt.Step(34)), width='stretch')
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
    st.subheader("The decision: what Riverbend should hold, and whether to trust the system")
    rec, old = judged([60, 0, 0, 0, 40]), judged(P2_MIX)
    lim = {"loss": 10.0}
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Decision", "Defer", "hold 65 / 0 / 0 / 20 / 15; ask the committee", delta_color="off")
    import fund_forward as _ff
    import process as _pr
    _best = _pr.judge([0.3, 0, 0, 0, 0.7], scn_est(-2.03, _ff.forward_return("VXUS")))["measures"]["return"]
    k2.metric("Best mix, forward estimates", f"{_best:.2f}%", "objective 6.5% (M5): no mix passes", delta_color="off")
    k3.metric("Volatility of 60/40", f"{rec['measures']['volatility']:.2f}%",
              f"{rec['measures']['volatility'] - old['measures']['volatility']:+.2f} vs Project 2", delta_color="inverse")
    k4.metric("60/40 passes M5", f"{pass_prob((60, 0, 0, 0, 40), (('VTI', -2.03),))['p_m5']:.0%}",
              "of 300 resampled histories", delta_color="off")
    k5.metric("System rating", "Defer", "until the objective is answered", delta_color="off")

    c1, c2, c3 = st.columns([1, 1, 1.3])
    c1.altair_chart(donut(P2_MIX, "Held: Project 2's weights (deferred)"), width='stretch')
    c2.altair_chart(donut([60, 0, 0, 0, 40], "System's earlier answer (not adopted)"), width='stretch')
    with c3:
        st.markdown("**What the earlier answer would have traded** (points)")
        ch = pd.DataFrame({"Fund": [FUND_NAME[t] for t in FUNDS],
                           "Change": [b - a for a, b in zip(P2_MIX, [60, 0, 0, 0, 40])]})
        st.altair_chart(alt.Chart(ch).mark_bar().encode(
            x=alt.X("Change:Q", title="new − old, points"), y=alt.Y("Fund:N", title=None, sort=FUNDS),
            color=alt.Color("Fund:N", scale=COLORS, legend=None), tooltip=["Fund", "Change"]).properties(height=alt.Step(34)),
            width='stretch')
        st.caption("Sell all of VTI (−20) and 5 points of BIL; buy 25 points of VXUS.")

    st.markdown("**Why:** valued forward, VTI's largest holdings are worth less than their prices, so VTI's "
                "estimated return drops from 12.51% to about −2%; no US-equity weight then fits the mandate with "
                "BIL at 60%.")
    a, b = st.columns([1.4, 1])
    with a:
        st.markdown("**$100 in each mix over Project 2's window** (history, not a forecast)")
        gl = pd.DataFrame(growth_lines({"Project 2 (65/0/0/20/15)": P2_MIX, "Earlier answer (60/0/0/0/40)": [60, 0, 0, 0, 40]}))
        st.altair_chart(crosshair(alt.Chart(gl).mark_line().encode(
            x=alt.X("Month:T", title=None), y=alt.Y("Value of $100:Q", scale=alt.Scale(zero=False)),
            color=alt.Color("Mix:N", legend=alt.Legend(orient="bottom", title=None))),
            gl, "Month:T", "Value of $100:Q", alt.Color("Mix:N", legend=None)).properties(height=260), width='stretch')
    with b:
        st.markdown("**Risk and return, side by side**")
        rows_ = [("Expected return %", "return"), ("Volatility %", "volatility"), ("1-yr 95% loss %", "loss_95"),
                 ("Worst 12 months %", "worst_12m")]
        st.dataframe(pd.DataFrame([{"Measure": n_, "Project 2": round(old["measures"][k], 2),
                                    "Earlier answer 60/40": round(rec["measures"][k], 2)} for n_, k in rows_]),
                     hide_index=True, width='stretch')
        st.caption("Project 2's expected return uses VTI's history (12.51%); valued forward, its mix fails M5.")

    import fund_forward as ff
    import portfolio_tools as pt
    _lt0 = desk_run(True, ig.NVDA_IN_VTI, cache_version(), tuple(sv.dd.desk_tickers()))[2]["Base"]
    vti_fwd = _lt0["vti_new"]     # the desk's base look-through (Stock desk tab)
    st.markdown("#### How sure is this? Robustness and equal treatment")
    r1, r2 = st.columns(2)
    with r1.container(border=True):
        st.markdown("**How often does the mix pass?** (300 resampled histories, Project 2's bootstrap)")
        ph = pass_prob((60, 0, 0, 0, 40), (("VTI", vti_fwd),))
        q1, q2 = st.columns(2)
        q1.metric("Passes M5 (VXUS on history)", f"{ph['p_m5']:.0%}")
        q2.metric("Expected return, 5th–95th pct", f"{ph['return_p05']:.1f}–{ph['return_p95']:.1f}%")
        st.caption("A 0.04-point margin is close to a coin flip: in about half the resampled histories the mix "
                   "misses the 6.5% objective.")
    with r2.container(border=True):
        st.markdown("**Equal treatment: value VXUS forward like VTI**")
        dy = ff.dividend_yield("VXUS")
        g = st.slider("VXUS long-run dividend growth (%)", 0.0, 8.0, 3.0, 0.25,
                      help="Judgment. 3% = the terminal growth every US stock's DCF uses.") / 100
        vx = (dy["yield"] + g) * 100
        mix_fwd = vxus_search(vx, vti_fwd)
        q1, q2 = st.columns(2)
        q1.metric("VXUS expected return", f"{vx:.2f}%", f"history {ig.base_estimates()['returns'][4]:.2f}%", delta_color="off")
        q2.metric("Mandate search result", " / ".join(map(str, mix_fwd)) if mix_fwd else "no mix passes")
        rem = st.checkbox("Also value the rest of VTI (the part the desk doesn't cover) forward the same way")
        if rem:
            dv = ff.dividend_yield("VTI")
            cov_w = _lt0["covered_weight"]
            vti_all = vti_fwd + (1 - cov_w) * ((dv["yield"] + g) * 100 - ig.base_estimates()["returns"][3])
            mix_all = vxus_search(vx, vti_all)
            st.write(f"VTI {vti_all:.2f}% (yield {dv['yield']:.2%} + growth on the uncovered {1 - cov_w:.0%}) → "
                     f"**{' / '.join(map(str, mix_all)) if mix_all else 'no mix passes'}**")
        st.caption(f"Dividend yield {dy['yield']:.2%} (trailing 12 months: total return {dy['total_return']:.2%} "
                   f"minus price return {dy['price_return']:.2%}) + growth. Any mix needs VXUS at about 8% or more.")
    with st.expander("Trade ticket: if the committee later adopts 60/40 (not recommended now)"):
        res_ = st.number_input("Reserve size ($)", 10_000, 1_000_000_000, 5_000_000, 50_000,
                               help="Riverbend's reserve is $5m (hypothetical).")
        tt = pt.trade_ticket(P2_MIX, [60, 0, 0, 0, 40], res_)
        tdf = pd.DataFrame(tt["rows"])
        st.dataframe(tdf.style.format({"Trade $": "{:,.0f}"}), hide_index=True, width='stretch')
        st.write(f"One-way turnover **{tt['turnover_pct']}%** · traded **${tt['traded']:,.0f}** · cost at "
                 f"0.10% **${tt['cost']:,.0f}**")
        st.download_button("Download trades (CSV)", tdf.to_csv(index=False), "riverbend_trades.csv", "text/csv")

    def _pack():
        rows_t = "".join(f"<tr><td>{t['status']}</td><td>{t['trigger']}</td><td>{t['now']}</td></tr>"
                         for t in morning("2026-09-30", None)["triggers"])
        meas = "".join(f"<tr><td>{n_}</td><td>{old['measures'][k]:.2f}</td><td>{rec['measures'][k]:.2f}</td></tr>"
                       for n_, k in (("Expected return %", "return"), ("Volatility %", "volatility"),
                                     ("1-yr 95% loss %", "loss_95"), ("Worst 12 months %", "worst_12m")))
        return f"""<html><head><meta charset="utf-8"><title>Riverbend committee pack</title><style>
body{{font-family:-apple-system,Helvetica,Arial;max-width:820px;margin:32px auto;color:#222}}
table{{border-collapse:collapse;width:100%;margin:8px 0 18px}}td,th{{border:1px solid #ccc;padding:5px 8px;font-size:13px}}
h1{{font-size:22px}}h2{{font-size:16px;margin-top:22px}}.n{{color:#666;font-size:12px}}</style></head><body>
<h1>Riverbend Reserve: committee pack (as of 30 Sep 2026)</h1>
<p class="n">Education, not investment advice: a FIN 43900 capstone on a hypothetical client. Generated by the app from
the committed record; the decision and its wording are the student's (docs/decision-memo.md).</p>
<h2>Recommendation</h2><p><b>Action: defer.</b> Hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15, and
answer whether the 6.5% objective is still achievable: valued forward, no mix of the five funds passes (the best
reaches 5.03%). No direct NVIDIA position. <b>System: defer.</b></p>
<h2>Risk and return</h2><table><tr><th>Measure</th><th>Held (Project 2)</th><th>Earlier answer 60/40</th></tr>{meas}</table>
<h2>Why defer</h2><p>The earlier answer, 60/40, passes M5 in {ph['p_m5']:.0%} of 300 resampled histories (VXUS on history); expected return
{ph['return_p05']:.1f}% to {ph['return_p95']:.1f}% (5th to 95th percentile). With VXUS valued forward
({vx:.2f}% at {g:.2%} growth) the search finds: {' / '.join(map(str, mix_fwd)) if mix_fwd else 'no mix passes'}.</p>
<h2>NVIDIA</h2><p>Price ${p1['price']:.2f}; system value ${h['cases'][0]['value']:.2f} / ${h['cases'][1]['value']:.2f} /
${h['cases'][2]['value']:.2f} (low / base / high). {h['action']}.</p>
<h2>Triggers</h2><table><tr><th>Status</th><th>Trigger</th><th>Now</th></tr>{rows_t}</table>
<h2>If 60/40 were adopted later: trades on ${res_:,.0f}</h2><p>One-way turnover {tt['turnover_pct']}%, traded ${tt['traded']:,.0f}, cost ${tt['cost']:,.0f}.</p>
</body></html>"""
    st.download_button("📄 Download committee pack (HTML, prints to PDF)", _pack(), "riverbend_committee_pack.html", "text/html")

    st.markdown("**Part 1, the action:** defer. Hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15, "
                "and ask the committee whether the 6.5% objective is still achievable. No direct NVIDIA position.  \n"
                "**Part 2, the system:** defer. The condition set before the test was met: after VXUS was valued "
                "forward, no mix passes M5. The system gathered the data and ran the analysis; the decision stays "
                "with the analyst and the committee. (docs/decision-memo.md)")
    with st.expander("What would bring the system back to revise"):
        st.markdown("- The committee answers the objective question (lower it, widen the menu, or accept it).\n"
                    "- The bond funds are valued forward like the equity funds.\n"
                    "- The VXUS growth assumption is sourced rather than assumed.\n"
                    "- Meanwhile: if the portfolio loses more than 10% over 12 months, stop and move to bills. "
                    "Live status of every trigger: Morning Book tab.")

with t_int:
    s1, s2 = st.columns(2)
    weight_i = s1.slider("NVDA weight inside VTI (%)", 0.0, 12.0, ig.NVDA_IN_VTI * 100, 0.5,
                         help=f"Source: {ig.NVDA_IN_VTI_SOURCE}") / 100
    horizon = s2.slider("Years for NVIDIA's price to converge to value", 3, 10, ig.HORIZON_YEARS)
    h, it, con, rate = integrated(weight_i, horizon)
    st.caption("One flow through both projects: Project 1 values NVIDIA, the value becomes an expected return, "
               "Project 2's mandate search uses it, and the checks test the two against each other.")
    st.subheader("Step 1 · Corporate (Project 1): NVIDIA's value and implied return")
    st.write(f"Checks: {'all pass' if p1['valid'] else 'FAILED: ' + ', '.join(p1['checks_failed'])} · "
             f"WACC {p1['wacc']['wacc']:.2%}")
    st.dataframe(pd.DataFrame([{"Case": c["case"], "Value $/share": round(c["value"], 2), "Cost of equity %": c["cost_of_equity"],
                                f"Implied return % a year ({horizon}y)": round(c["implied_return"], 2)} for c in h["cases"]]),
                 hide_index=True)
    vc = pd.DataFrame([{"Case": c["case"], "Value": round(c["value"], 2)} for c in h["cases"]])
    st.altair_chart((alt.Chart(vc).mark_bar(color="#4C78A8").encode(
        x=alt.X("Case:N", sort=None, title=None), y=alt.Y("Value:Q", title="$ per share"), tooltip=["Case", "Value"]) +
        alt.Chart(pd.DataFrame({"y": [p1["price"]]})).mark_rule(color="#E45756", strokeDash=[6, 3], size=2).encode(y="y:Q") +
        alt.Chart(pd.DataFrame({"y": [p1["price"]], "t": [f"price ${p1['price']:.2f}"]})).mark_text(
            align="left", dx=5, dy=-8, color="#E45756", fontSize=12, fontWeight=600, font=FONT).encode(y="y:Q", text="t:N", x=alt.value(0))
        ).properties(height=240, title="NVIDIA: DCF value by case vs price"), width='stretch')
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
    wr = pd.DataFrame([{"Run": r["run"], "Fund": FUND_NAME[t], "Weight": w}
                       for r in it["runs"] if r["weights"] for t, w in zip(FUNDS, r["weights"])])
    runs_order = list(dict.fromkeys(wr["Run"]))
    funds_order = list(FUND_NAME.values())
    base_ = alt.Chart(wr).encode(
        x=alt.X("Run:N", sort=runs_order, title=None, axis=alt.Axis(orient="top", labelFontSize=13, labelLimit=220)),
        y=alt.Y("Fund:N", sort=funds_order, title=None, axis=alt.Axis(labelFontSize=13)),
        tooltip=["Run", "Fund", alt.Tooltip("Weight:Q", title="Weight %")])
    heat = base_.mark_rect(cornerRadius=4, stroke="#1a1a1a", strokeWidth=3).encode(
        color=alt.Color("Weight:Q", scale=alt.Scale(domain=[0, 70], range=["#26272b", "#4C78A8"]), legend=None))
    nums = base_.mark_text(fontSize=18, fontWeight=700, font=FONT).encode(
        text=alt.Text("label:N"), color=alt.condition("datum.Weight >= 35", alt.value("white"), alt.value("#bdbdbd"))
    ).transform_calculate(label="datum.Weight > 0 ? datum.Weight + '%' : '–'")
    st.altair_chart((heat + nums).properties(height=alt.Step(46), title="The portfolio each NVIDIA view produces"),
                    width='stretch')
    st.caption("Read across a row: history alone keeps 20% in VTI; every Project 1 view (low, base or high) moves "
               "the reserve to 60% T-bills and 40% international stocks, the same mix in all three.")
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
    cov_ = [r for r in rows if r["covered"]]
    base_lt = lt["Base"]
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Stocks valued", f"{len(cov_)} of {len(rows)}", f"{base_lt['covered_weight'] * 100:.1f}% of VTI in the decision", delta_color="off")
    d2.metric("Worth more than price (base)", sum(r["cases"]["Base"]["per_share"] > r["price"] for r in cov_))
    d3.metric("VTI estimate, history → forward", f"{base_lt['vti_new']:.2f}%", f"from {base_lt['vti_hist']:.2f}%", delta_color="off")
    d4.metric("Portfolio with this desk", " / ".join(map(str, base_lt["weights"])) if base_lt["weights"] else "no mix",
              base_lt["verdict"], delta_color="off")
    sc = pd.DataFrame([{"Ticker": r["ticker"], "Value / price": round(r["cases"]["Base"]["per_share"] / r["price"], 2),
                        "Implied return %": r["cases"]["Base"]["implied_return"], "History %": round(r["hist_return"], 1),
                        "VTI weight %": round((r["vti_weight"] or 0) * 100, 2),
                        "Drivers": "AI (admitted)" if r["ticker"] in admitted else "code default"} for r in cov_])
    e1, e2 = st.columns(2)
    e1.altair_chart(alt.Chart(sc).mark_bar().encode(
        x=alt.X("Value / price:Q", title="base value ÷ price (1 = fairly priced)"), y=alt.Y("Ticker:N", sort="-x", title=None),
        color=alt.condition("datum['Value / price'] >= 1", alt.value("#54A24B"), alt.value("#E45756")),
        tooltip=list(sc.columns)).properties(height=420, title="Value vs price, base case"), width='stretch')
    pts = alt.Chart(sc.dropna(subset=["Implied return %"])).encode(
        x=alt.X("History %:Q", title="past return in VTI, % a year"), y=alt.Y("Implied return %:Q", title="forward implied return, % a year"),
        tooltip=list(sc.columns))
    e2.altair_chart((pts.mark_circle(opacity=.75).encode(size=alt.Size("VTI weight %:Q", legend=None),
                                                       color=alt.Color("Drivers:N", legend=alt.Legend(orient="bottom", title=None))) +
                     pts.mark_text(dy=-11, fontSize=12, fontWeight=600, color="#E6E6E6", font=FONT).encode(text="Ticker:N") +
                     alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="gray").encode(y="y:Q")
                     ).properties(height=420, title="What history assumed vs what the valuation implies"), width='stretch')
    st.markdown("**Full table**")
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
                      "Drivers": "AI (admitted)" if r["ticker"] in admitted else ("—" if r.get("model") else "code default"),
                      "Model": r.get("model") or "FCFF DCF",
                      "Status": "valued, not in decision yet" if r.get("model") else "valued"})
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
        if c2.button("Try the example: MU (Micron, cached, works offline)"):
            st.session_state["new_stock"] = ns.evaluate_new("MU")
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

    with st.expander("Calibration: what risk premium do today's prices imply?", expanded=True):
        ie = implied_erps(cache_version())
        ied = pd.DataFrame([{"Ticker": t, "Implied ERP %": round(e * 100, 2)} for t, e in ie.items() if e is not None])
        nr = [t for t, e in ie.items() if e is None and t != "V"]
        c_a, c_b = st.columns([1.6, 1])
        c_a.altair_chart((alt.Chart(ied).mark_bar(color="#4C78A8").encode(
            x=alt.X("Implied ERP %:Q", title="equity risk premium that makes value = price"),
            y=alt.Y("Ticker:N", sort="-x", title=None), tooltip=["Ticker", "Implied ERP %"]) +
            alt.Chart(pd.DataFrame({"x": [sv.ERP * 100]})).mark_rule(color="#E45756", strokeDash=[6, 3], size=2).encode(x="x:Q")
        ).properties(height=380), width='stretch')
        with c_b:
            st.metric("Median implied ERP", f"{ied['Implied ERP %'].median():.2f}%", f"desk uses {sv.ERP:.2%}", delta_color="off")
            st.metric("Not justified at any ERP ≥ 0", len(nr))
            st.caption("Red line: the ERP the desk uses. A stock left of it is priced for a lower premium than the desk "
                       "assumes. Not justified at any ERP: " + ", ".join(nr) + ". For these, the price needs faster growth or "
                       "higher margins than the engine's defaults, not just a lower premium. Read the desk's 'overvalued' "
                       "calls with this in mind: the engine is conservative relative to the market.")

    covered = [r["ticker"] for r in rows if r["covered"]]
    pick = st.selectbox("Stock detail", covered)
    r = next(x for x in rows if x["ticker"] == pick)
    live_ok = bool(__import__("os").environ.get("GENAI_API_KEY"))
    if not live_ok:
        st.caption("Live AI buttons need the GenAI Studio key (sidebar, Connections).")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**{r['company']}** · drivers: {r['drivers']['source']}")
    if r.get("model"):
        cb = r["cases"]["Base"]
        c1.write(f"Book value ${cb['book'] / 1e9:,.1f} bn · ROE {cb['roe']:.1%} vs cost of equity {cb['ke']:.1%} · "
                 f"ROE the price needs: {'n/a' if r['roe_needed'] is None else format(r['roe_needed'], '.1%')}")
        c1.caption("Banks use an excess-return model: value = book + present value of (ROE − cost of equity) × book.")
    with c1:
        if not r.get("model"):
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
                pp = d["proposal"]
                sup = ad.driver_support(pp)
                st.dataframe(pd.DataFrame([
                    {"Driver": "Revenue growth, years 1-5", "AI proposes": " / ".join(f"{x:.0%}" for x in pp["growth"]),
                     "Code default": " / ".join(f"{x:.0%}" for x in sv.default_drivers(hist_)["growth"]),
                     "Quotes speak to it": "✅ yes" if sup["growth"] else "⚠️ no"},
                    {"Driver": "Operating margin", "AI proposes": f"{pp['margin']:.0%}",
                     "Code default": f"{sv.default_drivers(hist_)['margin']:.0%}",
                     "Quotes speak to it": "✅ yes" if sup["margin"] else "⚠️ no"}]), hide_index=True, width='stretch')
                if not all(sup.values()):
                    st.warning("Admitted by the guard (quotes verbatim, numbers sourced), but the quotes do not discuss "
                               + " or ".join(k for k, v in sup.items() if not v) + ". Treat that driver as the model's judgment.")
                ss_q = st.session_state
                ss_q["_quotes"] = (pp.get("rationale", ""), pp.get("quotes") or [])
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

    _rq = st.session_state.pop("_quotes", None)
    if _rq:
        st.markdown(f"**Model's rationale:** {_rq[0]}")
        st.markdown("**Quotes from the 10-K it relied on** (each checked verbatim):")
        for q in _rq[1]:
            st.markdown(f"> {q}")

with t_lab:
    import scenario as scn
    st.subheader("What-if lab: change the assumptions, watch the basket and the portfolio respond")
    st.caption("Every stock in the basket goes through the same engine here (NVIDIA included), and the baseline is "
               "computed the same way, so the comparison is like for like. Nothing is saved; the decision is unchanged.")
    import event_lab as el
    ss_e = st.session_state
    ss_e.setdefault("ev_chat", [])
    with st.container(border=True):
        st.markdown("### Event Lab: What a Market Event Does to WACC, the Pro-Forma and the Portfolio")
        st.caption("Ask in plain words, e.g. *what if the Fed raises rates by 1%?* or *what does a recession do to "
                   "NVIDIA?* The AI turns the question into model inputs, which code checks against stated limits "
                   "and shows below for you to edit. Code then runs NVIDIA through Project 1's engine (WACC "
                   "component by component, five pro-forma years; the engine is not edited), every desk stock "
                   "through the desk, and the Riverbend portfolio through the mandate. If GenAI Studio does not "
                   "answer, code matches the question to a preset instead. Judgments, not forecasts.")
        ev_l, ev_r = st.columns([1.15, 1])
        with ev_l:
            box_e = st.container(height=300, border=True)
            with box_e:
                if not ss_e.ev_chat:
                    st.caption("Ask about an event below, or pick a preset on the right.")
                for m_ in ss_e.ev_chat:
                    with st.chat_message(m_["role"]):
                        st.markdown(m_["text"])
            q_ = st.chat_input("Ask about a market event, e.g. 'what if rates rise 50bp?'", key="ev_input")
            if q_:
                ss_e.ev_chat.append({"role": "user", "text": q_})
                with st.spinner("Reading the question (GenAI Studio, up to 45 s; code fallback)..."):
                    it = el.interpret(q_)
                if it["params"]:
                    ss_e.ev_params, ss_e.ev_name = it["params"], it["event"]
                    ss_e.pop("ev_editor", None)
                    moved = ", ".join(f"{el.LABELS[k]} {v:+g}" for k, v in it["params"].items() if v)
                    ss_e.ev_chat.append({"role": "assistant", "text": f"**{it['event']}** → {moved}.  \n"
                                         f"_{it['why']}_  \nSource: {it['source']}. Edit the inputs on the right if "
                                         "you disagree, then read the results below."})
                else:
                    ss_e.ev_chat.append({"role": "assistant", "text": "I couldn't turn that into an event. Try a rate "
                                         "move, a recession, an export ban, a tax change or an AI boom, or pick a "
                                         "preset. (" + "; ".join(it["problems"])[:160] + ")"})
                st.rerun()
        with ev_r:
            pre = st.selectbox("Or pick a preset", ["—"] + list(el.PRESETS), key="ev_preset")
            if pre != "—" and ss_e.get("ev_name") != pre:
                ss_e.ev_params, ss_e.ev_name = el.full(el.PRESETS[pre]), pre
                ss_e.pop("ev_editor", None)
                st.rerun()
            cur_ev = el.full(ss_e.get("ev_params"))
            st.markdown(f"**Inputs for: {ss_e.get('ev_name') or 'no event yet'}** (editable)")
            with st.form("ev_form", border=False):
                ed_ev = st.data_editor(pd.DataFrame([{"Input": el.LABELS[k], "Change": cur_ev[k],
                                                      "Allowed": f"{lo:g} to {hi:g}"} for k, (lo, hi) in el.LIMITS.items()]),
                                       disabled=["Input", "Allowed"], hide_index=True, key="ev_editor", width='stretch')
                run_ev = st.form_submit_button("Run with these inputs", type="primary")
            if run_ev:
                newp = dict(zip(el.LIMITS, ed_ev["Change"]))
                bad_ = el.check(newp)
                if bad_:
                    st.error("; ".join(bad_))
                else:
                    ss_e.ev_params = el.full(newp)
                    ss_e.ev_name = (ss_e.get("ev_name") or "Custom event") + (" (edited)" if "(edited)" not in (ss_e.get("ev_name") or "") else "")
                    st.rerun()
        evp = ss_e.get("ev_params")
        if evp and any(evp.values()):
            nv = el.nvda(evp)
            pfe = el.portfolio(evp, nv=nv)
            st.markdown(f"#### Results: {ss_e.ev_name}")
            k1, k2, k3, k4 = st.columns(4)
            wa_ = [r for r in nv["wacc"] if r[0] == "WACC %"][0]
            k1.metric("NVIDIA WACC", f"{wa_[2]:.2f}%", f"{wa_[2] - wa_[1]:+.2f} pp", delta_color="inverse")
            v0_, v1_ = nv["value"]
            k2.metric("NVIDIA value per share", f"${v1_:,.2f}" if v1_ else "n/a",
                      f"{(v1_ / v0_ - 1) * 100:+.1f}% vs ${v0_:,.2f}" if v0_ and v1_ else None)
            k3.metric("VTI return estimate", f"{pfe['vti'][1]:.2f}%", f"{pfe['vti'][1] - pfe['vti'][0]:+.2f} pp")
            j0_, j1_ = pfe["judge"]
            k4.metric("Riverbend portfolio return", f"{j1_['measures']['return']:.2f}%",
                      f"{j1_['measures']['return'] - j0_['measures']['return']:+.2f} pp vs {j0_['measures']['return']:.2f}%")
            if nv["clamped"]:
                st.warning("Project 1's engine held some inputs at its defended bounds: " + "; ".join(nv["clamped"]))
            w1, w2 = st.columns([1, 1.3])
            with w1:
                st.markdown("**NVIDIA's WACC, component by component** (Project 1's engine)")
                st.dataframe(pd.DataFrame([{"Component": a, "Before": round(b, 2), "After": round(c, 2),
                                            "Change": round(c - b, 2)} for a, b, c in nv["wacc"]]),
                             hide_index=True, width='stretch')
            with w2:
                st.markdown("**NVIDIA's pro-forma, before → after** ($ millions; margin in %)")
                ln_ = pd.DataFrame(nv["lines"])
                ln_["Cell"] = ln_.apply(lambda r: f"{r['Before']:,.1f} → {r['After']:,.1f}" if r["Line"].endswith("%")
                                        else f"{r['Before']:,.0f} → {r['After']:,.0f}", axis=1)
                st.dataframe(ln_.pivot(index="Line", columns="Year", values="Cell").reindex(
                    ["Revenue", "Gross margin %", "Operating income", "Net income", "Free cash flow to the firm"]),
                             width='stretch')
            dk = pd.DataFrame(pfe["desk"])
            if not dk.empty:
                st.altair_chart(alt.Chart(dk).mark_bar().encode(
                    x=alt.X("Change %:Q", title="change in base value per share, %"),
                    y=alt.Y("Ticker:N", sort="x", title=None),
                    color=alt.condition("datum['Change %'] >= 0", alt.value("#54A24B"), alt.value("#E45756")),
                    tooltip=["Ticker", alt.Tooltip("Change %:Q", format=".1f"), alt.Tooltip("Value before:Q", format=",.2f"),
                             alt.Tooltip("Value after:Q", format=",.2f"), alt.Tooltip("VTI weight %:Q", format=".2f")]
                ).properties(height=max(260, 18 * len(dk)), title="Each desk stock's value under the event"),
                    width='stretch')
            st.caption(f"Riverbend's held mix (BIL 65 / VTI 20 / VXUS 15): BIL {pfe['bil'][0]:.2f}% → {pfe['bil'][1]:.2f}% "
                       f"(cash reprices with the rate), VTI by the desk's look-through, VXUS at its forward estimate "
                       f"(unchanged). Passes every rule after the event: {'yes' if j1_['verdict'].startswith('Pass') else 'no'}. "
                       "Desk stocks take the growth change in points and the margin change in proportion to their own "
                       "margin (each point = 5% of it). Bond prices are not repriced.")
            fx = el.facts_text(ss_e.ev_name, evp, nv, pfe)
            a1, a2 = st.columns(2)
            with a1:
                st.markdown("**AI explanation** (guarded: numbers must come from the results)")
                if st.button("Explain with AI", key="ev_explain"):
                    with st.spinner("GenAI Studio (up to 45 s)..."):
                        ss_e.ev_expl = el.explain(fx)
                    ss_e.ev_expl_for = fx
                ex_ = ss_e.get("ev_expl") if ss_e.get("ev_expl_for") == fx else el.explain(fx, live=False)
                st.markdown(ex_.get("text") or f"_{ex_.get('status')}_")
            with a2:
                st.markdown("**How exposed is NVIDIA?** (AI reads its 10-K MD&A; quote checked verbatim)")
                if st.button("Read NVIDIA's exposure with AI", key="ev_expo"):
                    with st.spinner("GenAI Studio (up to 45 s)..."):
                        ss_e.ev_expo = el.exposure("NVDA", ss_e.ev_name)
                    ss_e.ev_expo_for = ss_e.ev_name
                xp = ss_e.get("ev_expo") if ss_e.get("ev_expo_for") == ss_e.ev_name else el.exposure("NVDA", ss_e.ev_name, live=False)
                if xp.get("status") == "admitted":
                    st.markdown(f"Exposure: **{xp['exposure']}**  \n> {xp['quote']}")
                else:
                    st.markdown(f"_{xp.get('status')}_")
    st.divider()
    ss = st.session_state
    ss.setdefault("shifts", {})
    ctl, out = st.columns([1, 2.4], gap="large")
    with ctl.container(border=True):
        st.markdown("**Market assumptions**")
        rf_bp = st.slider("Risk-free rate shift (bp)", -150, 150, 0, 25,
                          help=f"Base: 10-year Treasury {sv.risk_free()[1] * 100:.2f}%")
        erp = st.slider("Equity risk premium (%)", 3.0, 7.0, sv.ERP * 100, 0.1) / 100
        tg = st.slider("Terminal growth (%)", 1.0, 4.0, sv.TERMINAL_GROWTH * 100, 0.25) / 100
        ronic = st.slider("Return on new capital after year 5 (%)", 8, 40, int(sv.RONIC * 100), 1) / 100
        hz = st.slider("Years for price to converge to value", 3, 10, ig.HORIZON_YEARS)
        import fund_forward as ff
        vx_mode = st.radio("VXUS expected return", ["Historical average (for comparison)", "Forward: yield + growth (the decision's basis)"], index=1, horizontal=False)
        banks = st.checkbox("Include banks (JPM, BAC) in the look-through", help="Valued with an excess-return model; "
                            "not yet part of the committed decision.")
        vx_ret = None
        if vx_mode.startswith("Forward"):
            vg = st.slider("VXUS dividend growth (%)", 0.0, 8.0, 3.0, 0.25) / 100
            vx_ret = (ff.dividend_yield("VXUS")["yield"] + vg) * 100
            st.caption(f"VXUS = {vx_ret:.2f}%")
        st.markdown("**One stock**")
        stk = st.selectbox("Stock", sv.dd.desk_tickers(), key="lab_stock")
        g0, m0 = ss.shifts.get(stk, (0.0, 0.0))
        g_ = st.slider("Revenue growth shift, every year (pp)", -10.0, 10.0, float(g0), 0.5, key=f"g_{stk}")
        m_ = st.slider("Operating margin shift (pp)", -10.0, 10.0, float(m0), 0.5, key=f"m_{stk}")
        if g_ or m_:
            ss.shifts[stk] = (g_, m_)
        else:
            ss.shifts.pop(stk, None)
        if ss.shifts:
            st.caption("Stock changes in effect: " + ", ".join(f"{t} ({g:+g} / {m:+g} pp)" for t, (g, m) in ss.shifts.items()))
        if st.button("Reset all"):
            for k_ in [k_ for k_ in ss if str(k_).startswith(("g_", "m_"))]:
                del ss[k_]
            ss.shifts = {}
            st.rerun()

    adm = ad.admitted_drivers(sv.dd.desk_tickers(), live=False)
    b_rows, b_lt = scn.run(ai=adm)
    s_rows, s_lt = scn.run(ai=adm, rf_shift_bp=rf_bp, erp=erp, terminal_growth=tg, ronic=ronic, horizon=hz,
                           stock_shifts=dict(ss.shifts), vxus_return=vx_ret,
                           include_financials=banks)
    with out:
        bb, sb = b_lt["Base"], s_lt["Base"]
        mix = lambda x: " / ".join(map(str, x["weights"])) if x["weights"] else "no mix passes"   # noqa: E731
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("VTI expected return", f"{sb['vti_new']:.2f}%", f"{sb['vti_new'] - bb['vti_new']:+.2f} pp vs base")
        k2.metric("Portfolio (BIL/IEF/LQD/VTI/VXUS)", mix(sb), "unchanged" if sb["weights"] == bb["weights"] else
                  f"was {mix(bb)}", delta_color="off")
        k3.metric("Mandate verdict", sb["verdict"])
        k4.metric("Portfolio expected return", "n/a" if sb["return"] is None else f"{sb['return']:.2f}%",
                  None if sb["return"] is None or bb["return"] is None else f"{sb['return'] - bb['return']:+.2f} pp",
                  delta_color="normal")
        ir = []
        for name, rs in (("Base assumptions", b_rows), ("Your scenario", s_rows)):
            for r in rs:
                if r["covered"] and r["cases"]["Base"]["implied_return"] is not None:
                    ir.append({"Ticker": r["ticker"], "Run": name, "Implied return %": round(r["cases"]["Base"]["implied_return"], 2),
                               "Value / price": round(r["cases"]["Base"]["per_share"] / r["price"], 2)})
        ir = pd.DataFrame(ir)
        order = list(ir[ir.Run == "Your scenario"].sort_values("Implied return %", ascending=False).Ticker)
        st.altair_chart(alt.Chart(ir).mark_bar().encode(
            y=alt.Y("Ticker:N", sort=order, title=None), x=alt.X("Implied return %:Q", title="forward implied return, % a year"),
            yOffset="Run:N", color=alt.Color("Run:N", scale=alt.Scale(range=["#6B7B8C", "#F58518"]),
                                             legend=alt.Legend(orient="top", title=None)),
            tooltip=["Ticker", "Run", "Implied return %", "Value / price"]).properties(
            height=560, title="Each stock's implied return: base vs your scenario"), width='stretch')
        d1, d2 = st.columns(2)
        if bb["weights"]:
            d1.altair_chart(donut(bb["weights"], "Portfolio, base assumptions"), width='stretch')
        if sb["weights"]:
            d2.altair_chart(donut(sb["weights"], "Portfolio, your scenario"), width='stretch')
        else:
            d2.warning("Under your scenario no mix passes all seven rules.")
        st.dataframe(pd.DataFrame([{"Case": c, "VTI base %": round(b_lt[c]["vti_new"], 2), "VTI scenario %": round(s_lt[c]["vti_new"], 2),
                                    "Portfolio, scenario": mix(s_lt[c]), "Verdict": s_lt[c]["verdict"]} for c in b_lt]),
                     hide_index=True, width='stretch')

    st.divider()
    st.subheader("Build your own mix and test it against the mandate")
    st.caption(f"VTI's expected return is taken from your scenario above ({s_lt['Base']['vti_new']:.2f}%); the other "
               "funds use Project 2's estimates.")
    cols = st.columns(5)
    my = [cols[i].number_input(f"{FUND_NAME[t]} %", 0, 100, [60, 0, 0, 0, 40][i], 5, key=f"mix_{t}")
          for i, t in enumerate(FUNDS)]
    tot = sum(my)
    if tot != 100:
        st.warning(f"Weights add to {tot}%; set them to 100% to test the mix.")
    else:
        jm = scn.judge_mix(my, s_lt["Base"]["vti_new"], vx_ret)
        x1, x2 = st.columns([1, 1.6])
        x1.altair_chart(donut(my, f"Your mix · {jm['verdict'].split(':')[0]}"), width='stretch')
        with x2:
            st.dataframe(pd.DataFrame([{"Rule": c[0], "Test": c[1], "Measured": round(c[2], 2),
                                        "Result": "✅ pass" if c[3] else "❌ fail"} for c in jm["checks"]]),
                         hide_index=True, width='stretch')
            st.write(f"Expected return **{jm['measures']['return']:.2f}%** · volatility **{jm['measures']['volatility']:.2f}%** "
                     f"· 1-yr 95% loss **{jm['measures']['loss_95']:.2f}%** · worst 12 months **{jm['measures']['worst_12m']:.2f}%**")
        gl = pd.DataFrame(growth_lines({"Your mix": my, "Earlier answer (60/0/0/0/40)": [60, 0, 0, 0, 40]}))
        st.altair_chart(crosshair(alt.Chart(gl).mark_line().encode(
            x=alt.X("Month:T", title=None), y=alt.Y("Value of $100:Q", scale=alt.Scale(zero=False)),
            color=alt.Color("Mix:N", legend=alt.Legend(orient="bottom", title=None))),
            gl, "Month:T", "Value of $100:Q", alt.Color("Mix:N", legend=None)).properties(
            height=240, title="$100 over Project 2's window (history)"), width='stretch')

with t_ai:
    import ai_analyst as aa
    ss = st.session_state
    ss.setdefault("chat", [])
    st.subheader("AI analyst: suggestions, earnings and what a stock would do to the portfolio")
    st.caption("Reused, not recalculated: the mandate rules M3–M7 and the starting portfolio BIL 65 / VTI 20 / VXUS 15 "
               "(Project 2, `investment/client_mandate.py`); fund estimates and portfolio maths (Project 2, "
               "`investment/process.py`, `portfolio.py`). The stock-cap rule S1 is the capstone's own. "
               "[Full list](https://github.com/Jesstran12/Capstone/blob/main/docs/reused-from-projects.md)")
    st.caption("Code ranks the candidates, pulls each company's latest earnings release from SEC EDGAR, values the "
               "stock and tests the mandate; Purdue GenAI Studio writes the reasons, reads the release and explains "
               "the comparison, and every number it writes is checked against its source. Nothing changes until you "
               "press Add. Education, not investment advice.")

    cur = aa.current()
    h1, h2 = st.columns([1.8, 1])
    with h1.container(border=True):
        st.markdown(f"**Current portfolio** · {cur.get('label') or ''}")
        cw = cur["weights"]
        st.altair_chart(donut_any(cw, ""), width='stretch')
        b1, b2 = st.columns(2)
        if b1.button("Undo last change", disabled=not cur.get("history")):
            aa.undo(); st.rerun()
        if b2.button("Reset to Project 2's weights", disabled=not cur.get("history")):
            aa.reset(); st.rerun()
    with h2.container(border=True, height=420):
        st.markdown(f"**Worth a look as of {AS_OF_ALL}**")
        st.caption("Ranked by code: highest forward implied return at the latest price on or before the sidebar's "
                   "as-of date, among the stocks not already held; 📄 marks an earnings release filed in the 45 days "
                   "before it. The reason is the AI's, guarded. A place to look, not a recommendation.")
        cands = aa.candidates(as_of=AS_OF_ALL)
        stale = [c for c in cands if c["price_date"] < AS_OF_ALL]
        if stale:
            last = max(c["price_date"] for c in cands)
            st.caption(f"Prices on hand run to {last}." + ("" if last >= AS_OF_ALL else
                       " Press below to fetch prices up to the as-of date (Nasdaq, about 20 stocks)."))
            if last < AS_OF_ALL and st.button("Update prices to the as-of date", key="upd_prices"):
                with st.spinner("Fetching closes from Nasdaq..."):
                    ok_, bad_ = aa.refresh_prices(aa.pool_tickers(), AS_OF_ALL)
                if bad_:
                    st.warning("Not updated: " + "; ".join(bad_[:4]))
                st.rerun()
        for c in cands:
            rsn = aa.suggestion_reason(c, live=False)
            tag = f" · 📄 earnings filed {c['earnings_filed']}" if c["earnings_filed"] else ""
            st.markdown(f"**{c['ticker']}** · {c['company'].title()} · implied {c['implied']:.1f}% a year{tag}  \n"
                        + (rsn["text"] or f"<span style='color:#9a9a9a'>{c['facts']}</span>"), unsafe_allow_html=True)
            if st.button(f"Look at {c['ticker']}", key=f"sug_{c['ticker']}"):
                ss.chat.append({"role": "user", "content": f"Look at {c['ticker']}"})
                ss.pending = [c["ticker"]]
                st.rerun()

    basis = h2.radio("Estimates for the comparison", ["Forward (the decision's basis)", "Historical average (for comparison)"], horizontal=False)
    vx_fwd = basis.startswith("Forward")

    def render(msg, idx):
        if msg["role"] == "user" or "text" in msg:
            st.markdown(msg.get("content") or msg.get("text"))
            return
        t = msg["tickers"]
        e = msg.get("earnings", {})
        for tk in t:
            er = e.get(tk) or {}
            if er.get("filed"):
                with st.expander(f"{tk}: latest earnings release, filed {er['filed']} (pulled from EDGAR)", expanded=False):
                    st.markdown(f"[Filing on EDGAR]({er['url']}) · AI reading: **{er['status']}**")
                    for p_ in er.get("problems") or []:
                        st.warning(p_)
                    if er.get("facts"):
                        st.dataframe(pd.DataFrame([{"Figure": k.replace("_", " "), "As written": er["facts"].get(k),
                                                    "Source sentence": er["facts"].get(f"{k}_quote")}
                                                   for k in aa.EARN_FIELDS if er["facts"].get(k) not in (None, "", "null")]),
                                     hide_index=True, width='stretch')
            elif er.get("problem"):
                st.caption(f"{tk} earnings: {er['problem']}")
        cmp_ = msg["cmp"]
        if cmp_.get("problems"):
            for tk, pr_ in cmp_["problems"].items():
                st.warning(f"{tk}: not valued: {'; '.join(pr_)}")
            return
        a_, b_ = cmp_["current"], cmp_["candidate"]
        tick = cmp_["est_tickers"]
        q1, q2, q3 = st.columns(3)
        q1.metric("Return, current → with " + ", ".join(t), f"{b_['return']:.2f}%" if b_ else "n/a",
                  None if not b_ else f"{b_['return'] - a_['return']:+.2f} pp vs {a_['return']:.2f}%")
        q2.metric("Volatility", f"{b_['volatility']:.2f}%" if b_ else "n/a",
                  None if not b_ else f"{b_['volatility'] - a_['volatility']:+.2f} pp", delta_color="inverse")
        q3.metric("Passes every rule", ("yes" if b_ and b_["passes"] else "no"), f"current: {'yes' if a_['passes'] else 'no'}",
                  delta_color="off")
        d1, d2 = st.columns(2)
        d1.altair_chart(donut_any(dict(zip(tick, a_["weights"])), "Current"), width='stretch')
        if b_:
            d2.altair_chart(donut_any(dict(zip(tick, b_["weights"])), f"With {', '.join(t)}"), width='stretch')
        rows_c = [{"Rule": c[0], "Test": c[1], "Current": round(c[2], 2), "With": round(cb[2], 2),
                   "Current passes": "✅" if c[3] else "❌", "With passes": "✅" if cb[3] else "❌"}
                  for c, cb in zip(a_["checks"], (b_ or a_)["checks"])]
        st.dataframe(pd.DataFrame(rows_c), hide_index=True, width='stretch')
        ex = msg.get("explain") or {}
        st.markdown("**AI explanation** (guarded): " + (ex.get("text") or f"_{ex.get('status', 'not run')}_"))
        if b_ and not msg.get("adopted"):
            if not b_["passes"]:
                st.caption("This mix does not pass every rule; it shows how close the stock gets. You can still adopt "
                           "it, but the portfolio would be outside the mandate.")
            if st.button(f"Add {', '.join(t)}: make this the current portfolio", key=f"adopt_{idx}", type="primary"):
                aa.adopt(dict(zip(tick, b_["weights"])), f"Added {', '.join(t)} on {pd.Timestamp.now():%Y-%m-%d} "
                         f"({'passes' if b_['passes'] else 'outside the mandate'})")
                msg["adopted"] = True
                st.rerun()
        elif msg.get("adopted"):
            st.success("Added: the current portfolio above is updated.")

    with h1:
        st.markdown("**Ask the AI analyst**")
        if ad.service_down():
            st.warning("Purdue GenAI Studio did not answer the last request, so for the next few minutes the chat "
                       "shows the code's results (earnings filing, valuation, mandate comparison) without the AI "
                       "reading and explanation, instead of waiting. Answers read before still appear from the cache.",
                       icon=":material/cloud_off:")
        box = st.container(height=640, border=True)
        with box:
            if not ss.chat:
                st.caption("Type a ticker below, or press Look at on a suggestion. The answer (earnings release, "
                           "comparison, Add button) appears here; scroll inside this box.")
            for i_, m_ in enumerate(ss.chat):
                with st.chat_message(m_["role"]):
                    render(m_, i_)

            if ss.get("pending"):
                tks = ss.pending[:2]
                ss.pending = None
                with st.chat_message("assistant"):
                    with st.status(f"Working on {', '.join(tks)}...", expanded=True) as stt:
                        earn = {}
                        for tk in tks:
                            st.write(f"Pulling {tk}'s latest earnings release from SEC EDGAR...")
                            rel = aa.earnings_release(tk)
                            if rel.get("problem"):
                                earn[tk] = {"problem": rel["problem"]}
                                continue
                            st.write("Reading it with GenAI Studio (instant if read before; otherwise up to 45 s)..."
                                     if not ad.service_down() else "GenAI Studio is not answering: skipping the AI reading")
                            rr = aa.read_earnings(rel)
                            f_ = rel["filing"]
                            earn[tk] = {"filed": f_["filed"], "url": f_.get("release_url") or f_["url"], "status": rr["status"],
                                        "facts": rr.get("facts") if rr["status"] == "admitted" else None,
                                        "problems": rr.get("problems")}
                        st.write("Valuing and testing the mandate with the stock as a holding...")
                        cmp_ = aa.compare(tks, vxus_forward=vx_fwd)
                        exp_ = aa.explain(cmp_) if not cmp_.get("problems") else {}
                        stt.update(label="Done", state="complete")
                ss.chat.append({"role": "assistant", "tickers": tks, "earnings": earn, "cmp": cmp_, "explain": exp_})
                st.rerun()
        prompt_ = st.chat_input("Type a ticker or a question, e.g. 'look at MU' or 'compare UNH and XOM'")
        if prompt_:
            ss.chat.append({"role": "user", "content": prompt_})
            ss.pending = aa.parse_tickers(prompt_)
            if not ss.pending:
                ss.chat.append({"role": "assistant", "text": "I didn't find a ticker in that. Type the ticker symbol "
                                "(for example MU for Micron); I can compare up to two stocks at a time."})
                ss.pending = None
            st.rerun()
        if ss.chat and st.button("Clear the conversation"):
            ss.chat = []
            st.rerun()


    with st.expander("Manual protocol (fallback when GenAI Studio is down): paste a release, see the prompt, paste the output"):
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


with t_proj:
    import ai_analyst as aa
    import projection as pj
    cur_p = aa.current()
    st.subheader("Projection of the current portfolio")
    st.caption("Reused, not recalculated: the client, its 4% payout and 6.5% objective (Project 2, "
               "`investment/client_mandate.py`); fund prices and the 58-month return and risk estimates (Project 2, "
               "`investment/prices.csv`, `process.estimate`); the 0.10% trading cost and rebalancing turnover (Project 2, "
               "`process.rebalance_turnover`). [Full list](https://github.com/Jesstran12/Capstone/blob/main/docs/reused-from-projects.md)")
    st.caption(f"Holdings: {' / '.join(f'{k} {v}%' for k, v in cur_p['weights'].items() if v)}; change them in the AI "
               "analyst tab. Two return assumptions are drawn side by side: **Forward valuation** (what the holdings "
               "are worth today: the desk's look-through, VXUS yield + growth, stocks at their implied return) and "
               "**Historical average** (each holding's own past return over the 58 months of monthly data). Base = "
               "the return compounded; the band = 5th to 95th percentile from the portfolio's volatility. A planning "
               "aid, not a forecast. The portfolio is long-only, fully invested and rebalanced yearly, so no leverage "
               "cap, volatility targeting or signal lag applies.")
    o0, o2, o3 = st.columns([1.6, 1, 1])
    years_p = o0.slider("Years to project", 1, 30, 5, key="proj_years")
    reserve_p = o2.number_input("Reserve ($)", 100_000, 1_000_000_000, 5_000_000, 100_000, key="proj_res")
    payout_p = o3.number_input("Payout (% a year)", 0.0, 10.0, float(cm_spend()), 0.5, key="proj_pay",
                               help="The scholarship payout. Set 0 to see the portfolio without withdrawals.")
    with st.expander("Costs: expense ratio of each holding (editable)", expanded=False):
        held_p = [t for t, v in cur_p["weights"].items() if v]
        defaults = {t: pj.EXPENSE.get(t, 0.0 if t not in aa.FUNDS else 0.10) for t in held_p}
        applied = {t: ss_p.get("proj_applied", {}).get(t, defaults[t]) for t in held_p} if (ss_p := st.session_state) else defaults
        with st.form("proj_cost_form", border=False):
            ed_df = st.data_editor(pd.DataFrame([{"Holding": t, "Weight %": cur_p["weights"][t],
                                                  "Expense ratio %": applied[t],
                                                  "Type": "fund" if t in pj.EXPENSE else "stock (no fee)"}
                                                 for t in held_p]),
                                   disabled=["Holding", "Weight %", "Type"], hide_index=True, key="proj_costs",
                                   width='stretch')
            f1, f2 = st.columns([1, 1])
            go = f1.form_submit_button("Update charts", type="primary")
            reset_c = f2.form_submit_button("Restore default ratios")
        if go:
            ss_p["proj_applied"] = dict(zip(ed_df["Holding"], ed_df["Expense ratio %"]))
            ss_p["proj_applied_at"] = pd.Timestamp.now().strftime("%H:%M:%S")
            st.rerun()
        if reset_c:
            ss_p.pop("proj_applied", None); ss_p.pop("proj_costs", None)
            ss_p["proj_applied_at"] = pd.Timestamp.now().strftime("%H:%M:%S") + " (defaults)"
            st.rerun()
        exp_p = applied
        st.caption("Edit a ratio, then press **Update charts**: the numbers and charts below change only then. The "
                   "table lists whatever the portfolio holds, so a fund or stock added in the AI analyst tab appears "
                   "here. Fund ratios are approximate published figures (verify on each fund's page); a stock has no "
                   "expense ratio. Rebalancing adds a 0.10% trading cost on the yearly turnover the weights needed "
                   "historically.")
    _costs_now = sum(cur_p["weights"][t] / 100 * exp_p[t] for t in held_p)
    st.info(f"Charts use expense ratios {'updated at ' + st.session_state['proj_applied_at'] if st.session_state.get('proj_applied_at') else 'at their defaults'}: "
            f"{_costs_now:.3f}% a year in fees, deducted from both lines (net of costs).", icon=":material/check_circle:")
    both = {"Forward valuation": pj.project(cur_p["weights"], "forward", years=years_p, reserve=reserve_p,
                                            payout=payout_p, expense=exp_p),
            "Historical average": pj.project(cur_p["weights"], "history", years=years_p, reserve=reserve_p,
                                             payout=payout_p, expense=exp_p)}
    fw = both["Forward valuation"]
    yN = {(r["case"], r["costs"]): r["cumulative_return"] for r in fw["rows"] if r["year"] == years_p}
    hN = next(r["cumulative_return"] for r in both["Historical average"]["rows"]
              if r["year"] == years_p and r["case"] == "Base" and r["costs"] == "net")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Expected return a year (forward)", f"{fw['expected_return']:.2f}%",
              f"historical {both['Historical average']['expected_return']:.2f}%", delta_color="off")
    m2.metric(f"{years_p}-year cumulative, net (forward)", f"{yN[('Base', 'net')]:.1f}%", f"historical {hN:.1f}%",
              delta_color="off")
    m3.metric(f"{years_p}-year range, net (forward)", f"{yN[('Low', 'net')]:.1f}% to {yN[('High', 'net')]:.1f}%",
              "5th to 95th percentile", delta_color="off")
    endv = next(r["value"] for r in fw["reserve_path"] if r["year"] == years_p and r["case"] == "Base")
    m4.metric(f"Reserve after {years_p} years (forward)", f"${endv / 1e6:.2f}m",
              f"objective path ${fw['objective_path'][-1]['value'] / 1e6:.2f}m", delta_color="off")

    COL = alt.Scale(domain=["Forward valuation", "Historical average", "Objective (6.5%)"],
                    range=["#F58518", "#4C78A8", "#BBBBBB"])
    COL2 = alt.Scale(domain=["Forward valuation", "Historical average"], range=["#F58518", "#4C78A8"])
    st.write("")
    band = pd.DataFrame([r for r in fw["rows"] if r["costs"] == "net"]).pivot(
        index="year", columns="case", values="cumulative_return").reset_index()
    ln = pd.DataFrame([{**r, "Assumption": k} for k, p_ in both.items() for r in p_["rows"]
                       if r["case"] == "Base" and r["costs"] == "net"])
    c_a, c_b = st.columns(2)
    c_a.altair_chart((alt.Chart(band).mark_area(opacity=.22, color="#F58518").encode(
        x=alt.X("year:O", title="year"), y=alt.Y("Low:Q", title="cumulative return %, net of costs"), y2="High:Q") +
        crosshair(alt.Chart(ln).mark_line(point=True).encode(
            x="year:O", y="cumulative_return:Q", color=alt.Color("Assumption:N", scale=COL2, legend=alt.Legend(orient="bottom", title=None))),
            ln, "year:O", "cumulative_return:Q", alt.Color("Assumption:N", scale=COL2, legend=None))
        ).properties(height=330, title="Portfolio cumulative return (band: forward, 5th-95th percentile)"), width='stretch')
    rp = pd.DataFrame([{**r, "Assumption": k} for k, p_ in both.items() for r in p_["reserve_path"] if r["case"] == "Base"]
                      + [{**r, "Assumption": "Objective (6.5%)"} for r in fw["objective_path"]])
    rband = pd.DataFrame(fw["reserve_path"]).pivot(index="year", columns="case", values="value").reset_index()
    c_b.altair_chart((alt.Chart(rband).mark_area(opacity=.22, color="#F58518").encode(
        x=alt.X("year:O"), y=alt.Y("Low:Q", title="reserve $, after payouts", axis=alt.Axis(format="$,.2s")), y2="High:Q") +
        crosshair(alt.Chart(rp).mark_line(point=True).encode(
            x="year:O", y="value:Q", color=alt.Color("Assumption:N", scale=COL, legend=alt.Legend(orient="bottom", title=None)),
            strokeDash=alt.condition("datum.Assumption == 'Objective (6.5%)'", alt.value([6, 3]), alt.value([1, 0]))),
            rp, "year:O", "value:Q", alt.Color("Assumption:N", scale=COL, legend=None), fmt="$,.3s")
        ).properties(height=330, title=f"Reserve after the {payout_p:g}% payout each year"), width='stretch')

    st.markdown("**Each holding's projected cumulative return** (solid: forward valuation; dashed: historical average)")
    ph = pd.DataFrame([{**r, "Assumption": k} for k, p_ in both.items() for r in p_["per_holding"]])
    st.altair_chart(crosshair(alt.Chart(ph).mark_line(point=True).encode(
        x=alt.X("year:O"), y=alt.Y("cumulative_return:Q", title="cumulative return %"),
        color=alt.Color("holding:N", legend=alt.Legend(orient="bottom", title=None)),
        strokeDash=alt.StrokeDash("Assumption:N", scale=alt.Scale(domain=list(both), range=[[1, 0], [5, 3]]),
                                  legend=alt.Legend(orient="bottom", title=None)),
        ), ph, "year:O", "cumulative_return:Q", alt.Color("holding:N", legend=None),
        series=["holding", "Assumption"]).properties(height=320),
        width='stretch')
    st.caption(f"Costs a year: expenses {fw['costs']['expenses']:.3f}% + rebalancing {fw['costs']['rebalancing']:.3f}% "
               f"= {fw['costs']['total']:.3f}%. The gap between the two lines is the gap the decision rests on: the "
               "historical average assumes the past repeats; the forward valuation asks what today's prices imply.")

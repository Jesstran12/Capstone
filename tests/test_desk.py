"""Stock desk tests: point-in-time data, the generic engine, the P1 cross-check, the AI guards."""
import json
import pytest
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import ai_desk as ad          # noqa: E402
import desk_data as dd        # noqa: E402
import integration as ig      # noqa: E402
import stock_valuation as sv  # noqa: E402

TICKERS = [t for t in dd.POOL if os.path.exists(os.path.join(dd.DESK, "facts", f"{t}.json"))]
DESK = sv.desk()
BY = {r["ticker"]: r for r in DESK}


# ---------------------------------------------------------------- data
def test_no_price_or_share_count_after_the_as_of_date():
    for t in TICKERS:
        facts, closes = sv.load(t)
        assert max(closes) <= dd.AS_OF
        if facts["shares"]:
            assert facts["shares"]["filed"] <= dd.AS_OF


def test_desk_uses_the_portfolio_risk_free_rate_not_the_course_convention():
    r = BY["NVDA"]
    assert r["rf_date"] == "2026-09-29" and abs(r["rf"] - 0.0526) < 1e-9


def test_uncovered_stocks_say_why():
    assert not BY["V"]["covered"] and BY["V"]["reason"]


def test_banks_valued_by_excess_return_and_kept_out_of_the_decision_until_rebaselined():
    import stock_valuation as sv
    for t in ("JPM", "BAC"):
        r = BY[t]
        assert r["covered"] and r["model"] == "excess return (bank)"
        lo, base, hi = (r["cases"][c]["per_share"] for c in ("Low", "Base", "High"))
        assert lo < base < hi
    rows = list(BY.values())
    assert sv.look_through(rows)["covered_weight"] < sv.look_through(rows, include_financials=True)["covered_weight"]


# ---------------------------------------------------------------- engine
def _toy():
    facts = {"years": [{"end": "2025-12-31", "revenue": 1000.0, "operating_income": 200.0, "cash": 50.0, "securities": 0.0,
                        "debt_total": 100.0}], "shares": {"shares": 10.0}}
    h = {"tax": 0.20, "sbc": 0.0, "s2c": 2.0}
    return facts, h, {"blume": 1.0}


def test_engine_known_answer_by_hand():
    facts, h, b = _toy()
    drivers = {"growth": [0.10, 0.10, 0.10, 0.10, 0.10], "margin": 0.20}
    v = sv.value(facts, 100.0, drivers, h, b, 0.05)
    ke = 0.05 + 1.0 * sv.ERP
    wd = 100 / (1000 + 100)
    wacc = (1 - wd) * ke + wd * (0.05 + sv.KD_SPREAD) * 0.8
    rev, pv = 1000.0, 0.0
    for t in range(1, 6):
        new = rev * 1.1
        pv += (new * 0.16 - (new - rev) / 2.0) / (1 + wacc) ** t
        rev = new
    tv = rev * 1.03 * 0.16 * (1 - 0.03 / sv.RONIC) / (wacc - 0.03)
    equity = pv + tv / (1 + wacc) ** 5 + 50 - 100
    assert abs(v["wacc"] - wacc) < 1e-12 and abs(v["per_share"] - equity / 10) < 1e-9 and v["bridge_ok"]


def test_engine_refuses_terminal_growth_at_or_above_wacc():
    facts, h, b = _toy()
    v = sv.value(facts, 100.0, {"growth": [0.1] * 5, "margin": 0.2}, h, {"blume": -2.0}, 0.0)
    assert v["per_share"] is None and "terminal growth" in v["refused"]


def test_cases_are_ordered_low_base_high():
    for r in DESK:
        if r["covered"]:
            c = r["cases"]
            assert c["Low"]["per_share"] is None or c["Low"]["per_share"] < c["Base"]["per_share"] < c["High"]["per_share"]


def test_generic_engine_cross_checks_project1_on_nvda():
    p1 = ig.corporate(full=False)["per_share"]
    assert abs(BY["NVDA"]["cases"]["Base"]["per_share"] / p1 - 1) < 0.15


def test_ai_drivers_outside_bounds_are_refused():
    h = sv.history(sv.load("NVDA")[0])
    assert sv.check_drivers({"growth": [0.9, 0.1, 0.1, 0.1, 0.1], "margin": 0.6}, h)
    assert sv.check_drivers({"growth": [0.1] * 5, "margin": 0.99}, h)
    assert not sv.check_drivers({"growth": [0.3, 0.2, 0.1, 0.05, 0.04], "margin": h["margin_last"]}, h)


def test_admitted_ai_drivers_replace_the_default_and_move_the_value():
    h = sv.history(sv.load("MSFT")[0])
    ai = {"growth": [0.15] * 5, "margin": h["margin_last"]}
    r = sv.evaluate("MSFT", ai_drivers=ai)
    assert r["drivers"]["source"].startswith("AI") and r["cases"]["Base"]["per_share"] != BY["MSFT"]["cases"]["Base"]["per_share"]


def test_look_through_moves_vti_and_keeps_a_passing_portfolio():
    x = sv.look_through(DESK, "Base")
    assert x["covered_weight"] > 0.3 and x["vti_new"] < x["vti_hist"] and x["verdict"] == "PASS"


# ---------------------------------------------------------------- AI layer
def test_persona_checks_reproduce_the_lab_memos_on_nvda():
    printed, _, d = ad.persona_checks("NVDA")
    assert d == {"buffett": "Own the business", "burry": "Pass", "cathie_wood": "Own it"}
    for figure in ("8,132", "96,676", "68.30", "0.31"):
        assert figure in printed


def test_no_key_and_no_cache_means_not_run(monkeypatch):
    monkeypatch.delenv("GENAI_API_KEY", raising=False)
    r = ad.ask("test", "system", "a prompt nobody has sent", live=None)
    assert r["raw"] is None and r["status"].startswith("not run")


def _fake(monkeypatch, raw):
    monkeypatch.setattr(ad, "ask", lambda *a, **k: {"raw": raw, "cached": False, "key": "test"})


def test_driver_guard_admits_verbatim_quotes_and_sourced_numbers(monkeypatch):
    text = ad.mdna("NVDA")
    quote = text[400:520]
    h = sv.history(sv.load("NVDA")[0])
    _fake(monkeypatch, json.dumps({"growth": [0.3, 0.2, 0.12, 0.08, 0.05], "margin": round(h["margin_last"], 3),
                                   "rationale": "Growth slows as the base grows.", "quotes": [quote]}))
    r = ad.propose_drivers("NVDA")
    assert r["admissible"], r["problems"]


def test_driver_guard_refuses_invented_quote_and_unsourced_number(monkeypatch):
    _fake(monkeypatch, json.dumps({"growth": [0.3, 0.2, 0.12, 0.08, 0.05], "margin": 0.6,
                                   "rationale": "Management expects 47.3 percent growth.", "quotes": ["We will double revenue forever."]}))
    r = ad.propose_drivers("NVDA")
    assert not r["admissible"]
    assert any("quote not in" in p for p in r["problems"]) and any("47.3" in p for p in r["problems"])


def test_memo_guard_refuses_a_changed_decision_or_an_unprinted_number(monkeypatch):
    _fake(monkeypatch, "Decision: Own it\nCash lagged profit; owner earnings were 99,999.")
    r = ad.investor_memo("NVDA", "burry")
    assert not r["admissible"] and len(r["problems"]) == 2


def test_memo_guard_admits_a_faithful_memo(monkeypatch):
    _fake(monkeypatch, "Decision: Pass\nNet income was 120,067 against operating cash flow of 102,718. Cash must catch up.")
    assert ad.investor_memo("NVDA", "burry")["admissible"]


def test_brief_guard_refuses_unprinted_numbers(monkeypatch):
    _fake(monkeypatch, "The stock is worth 500.00 a share.")
    assert not ad.committee_brief(BY["NVDA"])["admissible"]


def test_quote_check_ignores_formatting_but_not_edits():
    src = "Demand for our AMD EPYC™ processors grew. • Gain of customers; • general conditions."
    assert ad._quote_form("Demand for our AMD EPYC processors grew.") in ad._quote_form(src)
    assert ad._quote_form("Gain of customers; general conditions.") in ad._quote_form(src)
    assert ad._quote_form("Demand for our ... processors grew.") not in ad._quote_form(src)
    assert ad._quote_form("Demand grew. Gain of customers") not in ad._quote_form(src)


def test_driver_prompt_asks_for_an_array_of_five():
    h = sv.history(sv.load("NVDA")[0])
    assert "array of exactly five numbers" in ad.driver_prompt("NVDA", h, "text")


def test_number_guard_ignores_sign_as_lab18_did():
    assert ad.unsupported_numbers("cash flow was negative 147,782", "operating cash flow -147,782") == []
    assert ad.unsupported_numbers("owner earnings 73,495", "owner earnings 73,266") == ["73,495"]


def test_quote_may_end_early_but_not_skip_text():
    src = "Revenue was $2.9 billion in 2024, when we grew. Margins fell."
    flat = ad._quote_form(src)
    assert ad._quote_form("Revenue was $2.9 billion in 2024.").rstrip(".;,:") in flat
    assert ad._quote_form("Revenue was ... in 2024.").rstrip(".;,:") not in flat


# ---------------------------------------------------------------- share counts and successor registrants
def _sh(val, start, end, filed, form="10-Q", accn="a"):
    return {"val": val, "start": start, "end": end, "filed": filed, "form": form, "accn": accn}


def test_latest_shares_prefers_diluted_and_falls_back_to_basic_only_without_it():
    import desk_data as dd
    dil = {"WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": [
        _sh(100, "2026-04-01", "2026-06-30", "2026-08-01")]}}}
    basic = {"WeightedAverageNumberOfSharesOutstandingBasic": {"units": {"shares": [
        _sh(90, "2026-04-01", "2026-06-30", "2026-08-01"),
        _sh(80, "2026-07-01", "2026-09-30", "2026-11-01")]}}}          # filed after AS_OF: never used
    both = dd.latest_shares({**dil, **basic})
    assert both["shares"] == 100 and both["basis"].startswith("diluted")
    only_basic = dd.latest_shares(basic)
    assert only_basic["shares"] == 90 and only_basic["basis"].startswith("basic")
    stale = {"WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": [
        _sh(70, "2013-07-01", "2013-09-30", "2013-11-05")]}}}
    assert dd.latest_shares({**stale, **basic})["shares"] == 90      # a 2013 diluted count is not "latest"


def test_xom_uses_predecessor_filings_and_nothing_after_the_as_of_date():
    import json
    import desk_data as dd
    with open(os.path.join(dd.DESK, "facts", "XOM.json")) as f:
        x = json.load(f)
    assert x["cik"] == 34088 and x["shares"]["registrant_cik"] == 2115436
    assert x["shares"]["filed"] <= dd.AS_OF and x["shares"]["basis"].startswith("basic")
    assert x["years"][-1]["end"] == "2025-12-31"
    assert "XOM" in dd.POOL and "XOM" in dd.SUCCESSORS


def test_a_fresh_clone_finds_the_cached_ai_answers():
    """Cold-run bug (2026-12-06): the cache key includes the model name; with no .env the code fell back to a
    different model than the cached answers used, so a fresh clone admitted 0 AI drivers instead of 17."""
    import glob
    import re
    src = open(os.path.join(ROOT, "src", "ai_triggers.py")).read()
    default = re.search(r'GENAI_MODEL = os.environ.get\("GENAI_MODEL", "([^"]+)"\)', src).group(1)
    models = {json.load(open(p)).get("model") for p in glob.glob(os.path.join(ROOT, "data", "ai_cache", "*.json"))}
    assert models == {default}
    assert f'GENAI_MODEL="{default}"' in open(os.path.join(ROOT, ".env.example")).read()


# ---------------------------------------------------------------- evaluating a stock not on the desk
def test_name_matching_finds_vti_weights_for_stocks_outside_the_cusip_map():
    import market_data as md
    assert md.name_key("Micron Technology, Inc.") == md.name_key("MICRON TECHNOLOGY INC") == "MICRON TECHNOLOGY"
    assert md.name_key("Costco Wholesale Corp /NEW") == "COSTCO WHOLESALE"
    assert md.weight_by_name("Micron Technology, Inc.") > 0.01
    assert md.weight_by_name("Alphabet Inc.") == pytest.approx(md.vti_holdings()["GOOGL"] + md.vti_holdings()["GOOG"])
    assert md.weight_by_name("No Such Company Ltd") is None


def test_financial_firms_are_flagged_by_sic_code():
    assert dd.is_financial("JPM") and dd.is_financial("XYZ", {"sic": "6021"}) and dd.is_financial("XYZ", {"sic": "6311"})
    assert not dd.is_financial("XYZ", {"sic": "3674"}) and not dd.is_financial("XYZ", {})


def test_added_tickers_live_in_data_not_code(tmp_path, monkeypatch):
    import new_stock as ns
    monkeypatch.setattr(dd, "ADDED_FILE", str(tmp_path / "added.json"))
    assert dd.added() == []
    ns.add("XOM")                                   # in POOL already: nothing to add
    assert dd.added() == []
    monkeypatch.setattr(dd, "POOL", [t for t in dd.POOL if t != "XOM"])
    assert "XOM" not in dd.desk_tickers()
    ns.add("XOM")
    assert [a["ticker"] for a in dd.added()] == ["XOM"] and "XOM" in dd.desk_tickers()
    ns.remove("XOM")
    assert "XOM" not in dd.desk_tickers()


def test_a_new_stock_runs_the_desk_pipeline_offline_and_shows_a_what_if(tmp_path, monkeypatch):
    """A cached stock taken off the desk goes through the same valuation, AI cache and look-through; nothing is
    fetched when its data is cached, and the committed decision is unchanged until it is added."""
    import new_stock as ns
    monkeypatch.setattr(dd, "ADDED_FILE", str(tmp_path / "added.json"))
    monkeypatch.setattr(dd, "POOL", [t for t in dd.POOL if t != "XOM"])
    monkeypatch.setattr(ns, "fetch", lambda t: (_ for _ in ()).throw(AssertionError("must not fetch cached data")))
    r = ns.evaluate_new("XOM")
    assert r["on_desk"] is False and r["result"]["covered"] and r["drivers"] == "AI (admitted)"
    w, wo = r["what_if"]["with"], r["what_if"]["without"]
    assert w["vti_new"] != wo["vti_new"] and w["covered_weight"] > wo["covered_weight"]
    assert r["result"]["vti_weight"] == pytest.approx(md_weight("XOM"))


def md_weight(t):
    import market_data as md
    return md.vti_holdings()[t]

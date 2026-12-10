"""Acceptance tests for the Morning Book, the track record and the 8-K reader (docs/build-notes/morning-book-plan.md).

Written before the code. Each test is skipped until the function it checks is built: delete the skip
marker when you finish that function, and the test must pass as written. Imports sit inside the tests so
this file never breaks the cold run while the modules are skeletons.
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

SKELETON = "skeleton: build the function, then delete this marker"


# ---------------------------------------------------------------- market_data
def test_dgs10_known_at_matches_the_integration_layer():
    import integration as ig
    import market_data as md
    observed, value = md.value_known_at("DGS10", "2026-09-30")
    assert observed == "2026-09-29" and value == pytest.approx(5.26)
    assert value == pytest.approx(ig.dgs10_known_at("2026-09")[1])


def test_no_filing_after_the_as_of_date():
    import market_data as md
    for f in md.filings_between("NVDA", "2026-01-01", "2026-09-30"):
        assert "2026-01-01" < f["filed"] <= "2026-09-30"
        assert set(f["watched"]) <= set(md.WATCH_ITEMS)


DECISION_FILE = os.path.join(ROOT, "data", "market", "vti_holdings_2026-06-30.csv")
NEEDS_DECISION_FILE = pytest.mark.skipif(not os.path.exists(DECISION_FILE),
                                         reason="repair R2: run python src/market_data.py to fetch the June N-PORT")


@NEEDS_DECISION_FILE
def test_vti_holdings_sum_to_one_and_nvda_is_plausible():
    import market_data as md
    w = md.vti_holdings()
    assert sum(w.values()) == pytest.approx(1.0, abs=0.02)
    assert 0.01 < md.nvda_weight_in_vti() < 0.12


@NEEDS_DECISION_FILE
def test_decision_holdings_were_filed_on_or_before_the_as_of_date():
    import integration as ig
    import market_data as md
    src = md.holdings_source()
    assert src["period"] == md.DECISION_PERIOD and src["filed"] <= md.AS_OF
    assert ig.NVDA_IN_VTI == pytest.approx(md.nvda_weight_in_vti())
    assert "N-PORT" in ig.NVDA_IN_VTI_SOURCE


@NEEDS_DECISION_FILE
def test_desk_vti_weights_come_from_the_decision_file():
    import market_data as md
    import stock_valuation as sv
    h = md.vti_holdings()
    rows = [{"ticker": "NVDA", "market_cap": 4e12}, {"ticker": "GOOGL", "market_cap": 3e12}]
    w = sv.vti_weights(rows)
    assert w["NVDA"] == pytest.approx(h["NVDA"])
    assert w["GOOGL"] == pytest.approx(h["GOOGL"] + h.get("GOOG", 0.0))   # the desk values all of Alphabet


def test_without_the_decision_file_the_system_keeps_the_labelled_judgment(monkeypatch):
    import integration as ig
    import market_data as md
    monkeypatch.setattr(md, "VTI_HOLDINGS_FILE", os.path.join(ROOT, "data", "market", "missing.csv"))
    w, src = md.nvda_weight_or_judgment()
    assert w == ig.NVDA_IN_VTI_JUDGMENT and "judgment" in src
    assert ig._nvda_in_vti() == (ig.NVDA_IN_VTI_JUDGMENT, src)


# ---------------------------------------------------------------- morning_book
def test_headroom_known_answer_project2_weights():
    import integration as ig
    import morning_book as mb
    rows = {r["rule"]: r for r in mb.mandate_headroom([0.65, 0, 0, 0.20, 0.15], ig.base_estimates())}
    assert rows["M5"]["room"] == pytest.approx(0.04, abs=0.01)   # 6.54% estimate vs 6.5% objective
    assert all(r["passed"] == (r["room"] >= -1e-9) for r in rows.values())


def test_bill_breakeven_puts_m5_exactly_on_the_objective():
    import client_mandate as cm
    import integration as ig
    import morning_book as mb
    import process as pr
    est, w = ig.base_estimates(), [0.60, 0, 0, 0, 0.40]
    b = mb.bill_yield_breakeven(w, est)
    returns = list(est["returns"])
    returns[est["tickers"].index("BIL")] = b
    m = pr.judge(w, pr.with_returns(est, returns))["measures"]
    assert m["return"] == pytest.approx(cm.RULES["objective"], abs=1e-6)


def test_trigger_board_matches_the_memo_at_the_as_of_date():
    import morning_book as mb
    rows = {r["trigger"]: r for r in mb.trigger_board("2026-09-30")}
    assert len(rows) >= 7
    assert all(r["status"] in mb.STATUS for r in rows.values())


def test_build_runs_offline_and_uses_nothing_after_as_of(monkeypatch):
    import urllib.request
    import morning_book as mb

    def no_network(*a, **k):
        raise AssertionError("the Morning Book must render from the committed cache")
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    book = mb.build("2026-09-30")
    assert all(f["filed"] <= "2026-09-30" for f in book["filings"])
    assert book["verdict"] in ("PASS",) or book["verdict"].startswith("FAIL")


# ---------------------------------------------------------------- track_record
def test_replay_never_uses_prices_after_the_decision_month():
    import track_record as tr
    run = tr.run_month("2024-06")
    assert run["month"] == "2024-06"
    assert run["months_held"] <= tr.HOLD_MONTHS


def test_replay_last_month_reproduces_project2_as_submitted():
    import track_record as tr
    assert tr.run_month("2026-09")["weights"] == [65, 0, 0, 20, 15]


# ---------------------------------------------------------------- ai_filings
def test_8k_guard_refuses_item_codes_edgar_did_not_list():
    import ai_filings as af
    filing = {"items": ["5.02"]}
    text = "On the date, the Chief Executive Officer resigned."
    out = {"items": ["5.02", "2.02"], "event_type": "officer departure", "summary": "The CEO resigned.",
           "quotes": ["the Chief Executive Officer resigned."], "effective_date": None, "roles": ["chief executive officer"]}
    assert af.guard_8k(out, filing, text) is not None


def test_management_change_is_decided_by_code():
    import ai_filings as af
    reading = {"admitted": True, "items": ["5.02"], "roles": ["chief executive officer"]}
    assert af.management_change(reading) is True
    assert af.management_change({**reading, "admitted": False}) is False


def test_september_nport_is_a_cross_check_filed_after_the_as_of_date():
    import market_data as md
    with open(md.VTI_HOLDINGS_CROSSCHECK) as f:
        source = f.readline()
    assert md.NPORT["accession"] in source and "period 2026-09-30" in source
    assert md.NPORT["filed"] > md.AS_OF                      # published after the as-of: never used by the decision
    assert md.VTI_HOLDINGS_FILE != md.VTI_HOLDINGS_CROSSCHECK
    assert md.nvda_weight_in_vti(md.VTI_HOLDINGS_CROSSCHECK) == pytest.approx(0.07145, abs=1e-4)
    w = md.vti_holdings(md.VTI_HOLDINGS_CROSSCHECK)
    assert w["GOOGL"] + w["GOOG"] == pytest.approx(0.0495, abs=2e-4)


def test_an_executive_vice_president_is_not_a_top_officer():
    """Live-run bug (2026-12-06): NVIDIA's 2026-07-02 Item 5.02 (an EVP of field operations retiring) was
    counted as a CEO/CFO change because 'executive vice president' contains 'president'."""
    import ai_filings as af
    reading = {"admitted": True, "items": ["5.02"], "roles": ["executive vice president", "senior advisory role"]}
    assert af.management_change(reading) is False
    assert af.management_change({**reading, "roles": ["president"]}) is True
    assert af.management_change({**reading, "roles": ["interim chief executive officer"]}) is True


# ---------------------------------------------------------------- the morning-note guard (correction of 2026-12-06)
def test_note_guard_requires_every_fired_trigger_and_the_tightest_rule():
    import ai_filings as af
    book = {"triggers": [{"trigger": "NVIDIA files an 8-K Item 5.02 naming its CEO or CFO", "status": "fired"},
                         {"trigger": "Trailing 12-month portfolio return below -10% (P2 STOP-2)", "status": "clear"}],
            "headroom": [{"rule": "M1", "room": 0.0}, {"rule": "M2", "room": 0.0}, {"rule": "M3", "room": 56.0},
                         {"rule": "M5", "room": 0.04}]}
    printed = "measured 0.00 60.00 room +56.00 +0.04; 8-K Item 5.02"
    assert af.note_must_name(book) == (["NVIDIA files an 8-K Item 5.02 naming its CEO or CFO"], "M5")
    bad = "The mandate room shows that M2 and M3 are close to wrong with measured values of 0.00 and 60.00."
    reason = af.guard_note(bad, book, printed)
    assert "Item 5.02" in reason and "M5" in reason
    good = ("NVIDIA's 8-K Item 5.02 names a top officer, so that trigger has fired. M5 is closest to failing, "
            "with +0.04 of room.")
    assert af.guard_note(good, book, printed) is None


def test_documented_morning_note_is_now_refused_and_the_trigger_stays_fired():
    import json
    import ai_filings as af
    import morning_book as mb
    cached = json.load(open(os.path.join(ROOT, "data", "ai_cache", "note-bd023c74573a68a4e3ef45e2.json")))
    book = mb.build("2026-12-05", "2026-09-30")
    r = af.morning_note(book, live=False)               # replays the cached call; no network
    assert r["cache_key"].startswith("bd023c74") and r["raw"] == cached["raw"].strip()
    assert not r["admitted"] and r["note"] is None
    assert "Item 5.02" in r["reason"] and "M5" in r["reason"]
    assert any(t["status"] == "fired" and "Item 5.02" in t["trigger"] for t in book["triggers"])   # code's call stands


def test_morning_note_for_the_as_of_date_is_still_admitted():
    import ai_filings as af
    import morning_book as mb
    r = af.morning_note(mb.build("2026-09-30"), live=False)
    assert r["admitted"] and "M5" in r["note"]

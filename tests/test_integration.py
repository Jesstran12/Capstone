"""Capstone tests: the hand-off, the two cross-component tests and the AI guard."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import ai_triggers as ai  # noqa: E402
import integration as ig  # noqa: E402

H = ig.nvda_handoff()
IT = ig.run_integrated(H)


# ---------------------------------------------------------------- the hand-off
def test_handoff_as_submitted_reproduces_project1():
    h = ig.nvda_handoff(aligned=False, terminal=False)
    assert [round(c["value"], 2) for c in h["cases"]] == [80.31, 123.93, 186.63]
    assert h["price"] == 225.51 and "not initiate" in h["action"].lower()


def test_handoff_is_aligned_to_the_dgs10_rate_with_checks_passing():
    assert H["rate_aligned"] and round(H["rate_gap_bp"]) == 26 and abs(H["risk_free"] - 5.26) < 1e-9
    assert [round(c["p1_value"], 2) for c in H["cases"]] == [78.39, 120.43, 180.47]   # P1's own terminal
    assert all(c["valid"] for c in H["cases"])


def test_r1_terminal_rebuild_reproduces_p1_without_ronic():
    v = ig.p1e.valuation({})
    assert abs(ig.terminal_value_per_share(v)["per_share"] - v["per_share"]) < 1e-9


def test_r1_uses_the_desk_ronic_and_changes_only_the_terminal():
    import stock_valuation as sv
    assert ig.TERMINAL_RONIC == sv.RONIC
    assert H["terminal_aligned"] and H["terminal_ronic"] == sv.RONIC
    off = ig.nvda_handoff(terminal=False)
    assert [round(c["value"], 6) for c in off["cases"]] == [round(c["p1_value"], 6) for c in H["cases"]]
    v = ig.p1e.valuation({})
    last, g = v["fcff_rows"][-1], v["assumptions"]["terminal_growth"]
    by_hand = last["nopat"] * (1 + g) * (1 - g / sv.RONIC) + last["sbc_addback"] * (1 + g)
    assert abs(ig.terminal_value_per_share(v, sv.RONIC)["terminal_cf"] - by_hand) < 1e-6


def test_implied_return_formula_known_answer():
    # value = price -> return is the cost of equity; value = price / 2 over 5 years -> ke + 0.5^(1/5) - 1
    assert abs(ig.implied_return(100, 100, 0.12) - 0.12) < 1e-12
    assert abs(ig.implied_return(50, 100, 0.12) - (0.12 + 0.5 ** 0.2 - 1)) < 1e-12


def test_implied_return_rises_with_value():
    r = [c["implied_return"] for c in H["cases"]]
    assert r[0] < r[1] < r[2]
    # pinned to the formula and to the known values (second-AI review, 2026-12-10: ordering alone misses a wrong formula)
    for c in H["cases"]:
        by_formula = ig.implied_return(c["value"], c["price"], c["cost_of_equity"] / 100) * 100
        assert abs(c["implied_return"] - by_formula) < 1e-9
    assert [round(x, 2) for x in r] == [-7.29, -0.98, 5.54]


def test_history_run_reproduces_project2_as_submitted():
    base = IT["runs"][0]
    assert base["weights"] == [65, 0, 0, 20, 15] and base["verdict"] == "PASS"


def test_vti_swap_is_exact_and_only_moves_vti():
    est = ig.base_estimates()
    e = ig.vti_with_nvda_view(est, 0.0, 50.0, 0.10)
    i = est["tickers"].index("VTI")
    assert abs(e["returns"][i] - (est["returns"][i] - 5.0)) < 1e-12
    assert all(a == b for j, (a, b) in enumerate(zip(e["returns"], est["returns"])) if j != i)


def test_handoff_is_material_it_changes_the_portfolio():
    weights = {tuple(r["weights"]) for r in IT["runs"] if r["weights"]}
    assert len(weights) > 1, "the P1 view should move the P2 answer; if not, the input is not material"
    # direction and size, not just "something moved" (second-AI review, 2026-12-10)
    base, *p1_runs = IT["runs"]
    assert all(r["weights"] == [60, 0, 0, 0, 40] for r in p1_runs)
    assert all(r["weights"][3] < base["weights"][3] for r in p1_runs)     # a lower NVDA view cuts VTI


def test_nvda_history_uses_project2_months_and_no_later_data():
    est = ig.base_estimates()
    ret, last = ig.nvda_historical_return(est["months"])
    assert last <= "2026-09-30"
    # the window is Project 2's: 58 months, 2021-12 to 2026-09, ending at NVDA's last close in September
    assert est["months"][0] == "2021-12" and est["months"][-1] == "2026-09" and len(est["months"]) == 58
    assert last[:7] == est["months"][-1] and round(ret, 2) == 52.26


# ---------------------------------------------------------------- cross-component tests
def test_contradiction_is_detected_and_measured():
    c = ig.contradiction_test(H, IT)
    assert c["contradiction"] is True
    assert c["p2_nvda_look_through_pct"] > 0
    assert c["portfolio_loss_from_shock_pct"] < 0
    assert abs(c["portfolio_loss_from_shock_pct"]) < c["loss_limit_pct"]
    assert round(c["p2_nvda_look_through_pct"], 2) == 1.27 and round(c["portfolio_loss_from_shock_pct"], 2) == -0.87


def test_shared_rate_is_point_in_time_and_the_system_uses_one_rate():
    s = ig.shared_rate_test()
    assert s["dgs10_date"] == "2026-09-29"          # P2's one-day-lag rule at the September close
    assert s["fails"] is False and abs(s["system_gap_bp"]) < 1e-6
    assert s["fails_as_submitted"] is True and s["gap_bp"] > 0      # P1 as submitted still differs
    assert ig.shared_rate_test(aligned=False)["fails"] is True
    assert s["value_at_dgs10"] < s["value_at_p1_rf"]  # a higher rate lowers value
    assert s["action_changes"] is False


# ---------------------------------------------------------------- the AI guard (synthetic fixture, not NVIDIA data)
FIXTURE = ("Example Corp reports third quarter results. Revenue was $50,000 million. "
           "Data Center revenue was $45,000 million, up from $41,000 million in the prior quarter. "
           "GAAP gross margin was 73.5%. Outlook: revenue is expected to be $54,000 million. "
           "GAAP gross margin is expected to be 71.0%.")
GOOD = {
    "quarter": "Q3", "quarter_quote": "third quarter results",
    "data_center_revenue": 45000, "data_center_revenue_quote": "Data Center revenue was $45,000 million",
    "data_center_revenue_prior_quarter": 41000, "data_center_revenue_prior_quarter_quote": "up from $41,000 million in the prior quarter",
    "total_revenue": 50000, "total_revenue_quote": "Revenue was $50,000 million",
    "gaap_gross_margin": 73.5, "gaap_gross_margin_quote": "GAAP gross margin was 73.5%",
    "next_quarter_gross_margin_guidance": 71.0, "next_quarter_gross_margin_guidance_quote": "GAAP gross margin is expected to be 71.0%",
    "next_quarter_revenue_guidance": 54000, "next_quarter_revenue_guidance_quote": "revenue is expected to be $54,000 million",
}


def test_guard_admits_a_faithful_extraction_and_code_decides_triggers():
    r = ai.extract_trigger_facts(FIXTURE, caller=lambda p: "Here you go:\n" + json.dumps(GOOD))
    assert r["admissible"], r["problems"]
    fired = {t["trigger"]: t["fired"] for t in r["triggers"]}
    assert fired["Data Center revenue falls quarter on quarter"] is False
    assert fired["Gross-margin guidance below 72% and falling"] is True


def test_guard_rejects_a_number_not_in_the_source():
    bad = {**GOOD, "data_center_revenue": 46000}
    r = ai.extract_trigger_facts(FIXTURE, caller=lambda p: json.dumps(bad))
    assert not r["admissible"] and any("does not appear" in x for x in r["problems"])
    assert r["triggers"] == []


def test_guard_rejects_unit_conversion_and_invented_quotes():
    bad = {**GOOD, "total_revenue": 50.0, "gaap_gross_margin_quote": "margin was strong"}
    probs = ai.guard(bad, FIXTURE)
    assert any("not plausible" in x for x in probs) and any("quote not found" in x for x in probs)


def test_guard_rejects_unparseable_output():
    r = ai.extract_trigger_facts(FIXTURE, caller=lambda p: "I cannot find that.")
    assert not r["admissible"]


def test_manual_protocol_runs_the_same_guard():
    r = ai.run_manual(FIXTURE, pasted_output=json.dumps({**GOOD, "total_revenue": 99999}))
    assert r["route"] == "manual" and not r["admissible"]

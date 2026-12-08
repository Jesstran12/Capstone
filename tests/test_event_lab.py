"""Event lab: limits refuse bad events, a rate rise moves NVIDIA's WACC one for one, code reads a question offline."""
import event_lab as el


def test_limits_refuse_out_of_range_and_unknown_inputs():
    assert el.check({"rf_bp": 100}) == []
    assert el.check({"rf_bp": 900}) and el.check({"inflation": 1}) and el.check({"growth_pp": "a lot"})


def test_rate_rise_moves_cost_of_equity_and_wacc_and_lowers_value():
    nv = el.nvda({"rf_bp": 100, "cod_bp": 100})
    w = {a: (b, c) for a, b, c in nv["wacc"]}
    assert abs((w["Cost of equity %"][1] - w["Cost of equity %"][0]) - 1.0) < 1e-9
    assert abs((w["Cost of debt, pre-tax %"][1] - w["Cost of debt, pre-tax %"][0]) - 1.0) < 1e-9
    assert w["WACC %"][1] > w["WACC %"][0] and nv["value"][1] < nv["value"][0]


def test_code_reads_the_question_when_the_ai_is_not_available():
    r = el.interpret("what if rates are cut by 50 bp?", live=False)
    assert r["status"] == "fallback" and r["params"]["rf_bp"] == -50
    assert el.interpret("hello there", live=False)["params"] is None


def test_recession_lowers_the_portfolio_and_cash_reprices_with_rates():
    pf = el.portfolio(el.PRESETS["Recession"])
    assert pf["judge"][1]["measures"]["return"] < pf["judge"][0]["measures"]["return"]
    up = el.portfolio({"rf_bp": 100})
    assert abs(up["bil"][1] - up["bil"][0] - 1.0) < 1e-9

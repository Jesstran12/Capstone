"""The what-if engine: defaults reproduce the desk, assumptions move values the right way, constants are restored."""
import scenario as scn
import stock_valuation as sv


def _base(rows, t):
    return next(r for r in rows if r["ticker"] == t)["cases"]["Base"]


def test_defaults_match_the_desk_and_leave_constants_alone():
    rows, lt = scn.run()
    desk = {r["ticker"]: r for r in sv.desk()}
    assert abs(_base(rows, "AAPL")["per_share"] - desk["AAPL"]["cases"]["Base"]["per_share"]) < 1e-9
    assert lt["Base"]["weights"] == [60, 0, 0, 0, 40]
    assert (sv.ERP, sv.TERMINAL_GROWTH, sv.RONIC) == (0.0442, 0.03, 0.20)


def test_assumptions_move_values_in_the_expected_direction():
    base, _ = scn.run()
    low_erp, _ = scn.run(erp=0.035)
    up_rf, _ = scn.run(rf_shift_bp=100)
    assert _base(low_erp, "MSFT")["per_share"] > _base(base, "MSFT")["per_share"]
    assert _base(up_rf, "MSFT")["per_share"] < _base(base, "MSFT")["per_share"]


def test_a_stock_shift_moves_only_that_stock():
    base, _ = scn.run()
    shifted, _ = scn.run(stock_shifts={"AAPL": (5.0, 2.0)})
    assert _base(shifted, "AAPL")["per_share"] > _base(base, "AAPL")["per_share"]
    assert _base(shifted, "MSFT")["per_share"] == _base(base, "MSFT")["per_share"]
    assert sv.CASES["Base"] == {"growth": 0.0, "margin": 0.0, "ke": 0.0}


def test_own_mix_is_judged_against_every_rule():
    j = scn.judge_mix([40, 0, 0, 30, 30], -2.0)
    assert [c[0] for c in j["checks"]] == ["M1", "M2", "M3", "M4", "M5", "M6", "M7"]
    assert j["verdict"].startswith("FAIL")

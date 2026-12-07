"""Fixes 1, 3, 4 and 6: VXUS valued forward, pass probability, trade ticket, AI driver support."""
import ai_desk as ad
import fund_forward as ff
import portfolio_tools as pt


def test_dividend_yield_is_total_minus_price_return():
    d = ff.dividend_yield("VXUS")
    assert abs((1 + d["total_return"]) / (1 + d["price_return"]) - 1 - d["yield"]) < 1e-12
    assert 0.02 < d["yield"] < 0.03 and 0.005 < ff.dividend_yield("VTI")["yield"] < 0.02
    assert abs(ff.forward_return("VXUS") - (d["yield"] + 0.03) * 100) < 1e-9


def test_pass_probability_is_a_share_and_forward_vxus_never_passes():
    hist = pt.pass_probability([60, 0, 0, 0, 40], {"VTI": -2.03})
    fwd = pt.pass_probability([60, 0, 0, 0, 40], {"VTI": -2.03, "VXUS": ff.forward_return("VXUS")})
    assert hist["runs"] == 300 and 0.3 < hist["p_m5"] < 0.7
    assert fwd["p_m5"] == 0.0


def test_trade_ticket_balances_and_costs_ten_bp():
    t = pt.trade_ticket([65, 0, 0, 20, 15], [60, 0, 0, 0, 40], 1_000_000)
    assert sum(r["Trade $"] for r in t["rows"]) == 0
    assert t["turnover_pct"] == 25 and t["traded"] == 500_000 and t["cost"] == 500


def test_driver_support_flags_quotes_that_never_discuss_the_driver():
    assert ad.driver_support({"quotes": ["Revenue grew 20% on demand."]}) == {"growth": True, "margin": False}
    assert ad.driver_support({"quotes": ["Operating margin expanded."]})["margin"]


def test_implied_erp_makes_value_equal_price():
    import scenario as scn
    import stock_valuation as sv
    e = scn.implied_erp("PG")
    assert e is not None and 0 < e < sv.ERP
    with scn._assumptions(e, sv.TERMINAL_GROWTH, sv.RONIC):
        r = sv.evaluate("PG")
    assert abs(r["cases"]["Base"]["per_share"] / r["price"] - 1) < 1e-3
    assert sv.ERP == 0.0442


def test_mu_is_an_offline_example_not_part_of_the_basket():
    import desk_data as dd
    import new_stock as ns
    assert ns.cached("MU") and "MU" not in dd.desk_tickers()
    r = ns.evaluate_new("MU")
    assert r["result"]["covered"] and not r["on_desk"] and r["what_if"]["with"]["weights"] == [60, 0, 0, 0, 40]

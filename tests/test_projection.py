"""Projection: base path compounds the expected return, the band brackets it, costs lower it, payouts drain it."""
import projection as pj

P2 = {"BIL": 65, "IEF": 0, "LQD": 0, "VTI": 20, "VXUS": 15}


def test_base_compounds_the_expected_return_and_the_band_brackets_it():
    p = pj.project(P2, "history")
    y5 = {(r["case"], r["costs"]): r["cumulative_return"] for r in p["rows"] if r["year"] == 5}
    assert abs(y5[("Base", "gross")] - ((1 + p["expected_return"] / 100) ** 5 - 1) * 100) < 1e-9
    assert y5[("Low", "net")] < y5[("Base", "net")] < y5[("High", "net")]
    assert y5[("Base", "net")] < y5[("Base", "gross")] and p["costs"]["total"] > 0


def test_reserve_pays_out_each_year_and_forward_basis_trails_the_objective():
    p = pj.project(P2, "forward", reserve=5_000_000, payout=4.0)
    base5 = next(r["value"] for r in p["reserve_path"] if r["year"] == 5 and r["case"] == "Base")
    assert abs(base5 - 5_000_000 * (1 + p["net_return"] / 100) ** 5 * 0.96 ** 5) < 1e-6
    assert base5 < p["objective_path"][-1]["value"]
    assert {r["holding"] for r in p["per_holding"]} == {"BIL", "VTI", "VXUS"}

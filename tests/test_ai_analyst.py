"""AI analyst: ticker parsing, the comparison with a stock as a holding, the earnings guard, adopt and undo."""
import json

import ai_analyst as aa
import ai_desk as ad


def test_tickers_come_from_code_not_from_common_words():
    assert aa.parse_tickers("can you add mu and unh please") == ["MU", "UNH"]
    assert aa.parse_tickers("what about it") == []


def test_comparison_holds_the_stock_within_the_single_stock_cap_and_reports_every_rule():
    c = aa.compare(["UNH"])
    w = dict(zip(c["est_tickers"], c["candidate"]["weights"]))
    assert sum(w.values()) == 100 and aa.MIN_CONSIDERED <= w["UNH"] <= aa.MAX_STOCK
    assert [r[0] for r in c["candidate"]["checks"]] == ["M3", "M4", "M5", "M6", "M7", "S1"]
    assert not c["current"]["passes"]                       # forward estimates: Project 2's mix fails M5
    assert aa.compare(["UNH"], vxus_forward=False)["candidate"]["passes"]


def test_earnings_guard_refuses_a_quote_that_is_not_in_the_release(monkeypatch):
    rel = {"text": "Revenues were $113.2 billion in the third quarter."}
    fake = {"raw": json.dumps({"revenue": "$113.2 billion", "revenue_quote": "Revenues were $113.2 billion",
                               "net_income": "$9.9 billion", "net_income_quote": "Net income was $9.9 billion"})}
    monkeypatch.setattr(ad, "ask", lambda *a, **k: fake)
    r = aa.read_earnings(rel)
    assert r["status"] == "refused" and any("net_income" in p for p in r["problems"])


def test_adopt_then_undo_restores_the_portfolio(tmp_path, monkeypatch):
    monkeypatch.setattr(aa, "PORTFOLIO_FILE", str(tmp_path / "current.json"))
    before = aa.current()["weights"]
    aa.adopt({"BIL": 40, "VXUS": 55, "UNH": 5}, "test")
    assert aa.current()["weights"] == {"BIL": 40, "VXUS": 55, "UNH": 5}
    assert aa.undo()["weights"] == before

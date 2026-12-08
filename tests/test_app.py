"""The combined app renders every tab with no exception, offline, from the committed data."""
import os

from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_app_renders_without_error():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=180).run()
    assert not at.exception
    m = {x.label: x.value for x in at.metric}
    assert m["Decision"] == "Defer" and m["System rating"] == "Defer"
    assert m["Best mix, forward estimates"] == "5.03%" and m["60/40 passes M5"] == "51%"
    assert m["Least room"] == "M5: 0.04"
    assert [t.label for t in at.tabs][-2:] == ["AI Analyst", "Projection"] and [t.label for t in at.tabs][:3] == ["Morning Book", "Decision", "Integrated Analysis: NVDA → Riverbend"]

"""The combined app renders every tab with no exception, offline, from the committed data."""
import os

from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_app_renders_without_error():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=180).run()
    assert not at.exception
    m = {x.label: x.value for x in at.metric}
    assert m["Recommended mix"] == "BIL 60 / VXUS 40"
    assert m["Expected return"] == "6.54%"
    assert m["Least room"] == "M5: 0.04"
    assert [t.label for t in at.tabs][:3] == ["Morning Book", "Decision", "Integrated analysis: NVDA → Riverbend"]

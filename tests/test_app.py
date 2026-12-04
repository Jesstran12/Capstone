"""The combined app renders every tab with no exception, offline, from the committed data."""
import os

from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_app_renders_without_error():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=180).run()
    assert not at.exception
    assert at.metric[0].value == "$225.51"

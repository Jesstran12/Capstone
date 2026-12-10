"""The committed visible output (output/integration-run.txt) must be what the code produces now."""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_committed_output_is_current():
    spec = importlib.util.spec_from_file_location("make_output", os.path.join(ROOT, "scripts", "make_output.py"))
    mo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mo)
    with open(os.path.join(ROOT, "output", "integration-run.txt")) as f:
        committed = f.read()
    assert committed == mo.build(), "output/integration-run.txt is stale: run python scripts/make_output.py"

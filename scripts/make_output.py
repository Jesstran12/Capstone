"""Write the capstone's visible executed output: output/integration-run.txt.

Run from the repository root:  python scripts/make_output.py
The file holds what `python src/integration.py` prints (inputs, as-of dates, the hand-off, both cross-component
tests, the desk and its look-through) plus the forward valuation the decision rests on (VXUS valued like VTI).
tests/test_output.py regenerates it and fails if the committed file is stale.
"""
import contextlib
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
OUT = os.path.join(ROOT, "output", "integration-run.txt")

import fund_forward as ff  # noqa: E402
import integration as ig  # noqa: E402
import process as pr  # noqa: E402
import scenario as scn  # noqa: E402
import stock_valuation as sv  # noqa: E402
import ai_desk as ad  # noqa: E402


def forward_section():
    rows = sv.desk(ai=ad.admitted_drivers(sv.dd.desk_tickers(), live=False))
    vti = sv.look_through(rows, "Base")["vti_new"]
    dv = ff.dividend_yield("VXUS")
    vx = ff.forward_return("VXUS")
    w = pr.constrained_portfolio(scn.estimates_with_vti(vti, vx))
    best = pr.judge([0.3, 0, 0, 0, 0.7], scn.estimates_with_vti(vti, vx))["measures"]["return"]
    held = pr.judge([0.65, 0, 0, 0.20, 0.15], scn.estimates_with_vti(vti, vx))
    held_vti = pr.judge([0.65, 0, 0, 0.20, 0.15], scn.estimates_with_vti(vti))
    return "\n".join([
        "",
        "Forward valuation of both equity funds (the decision: defer)",
        f"  VTI, desk look-through (base): {vti:.2f}%",
        f"  VXUS: trailing dividend yield {dv['yield'] * 100:.2f}% + growth {sv.TERMINAL_GROWTH * 100:.0f}% = {vx:.2f}%"
        f"  (history {ig.base_estimates()['returns'][4]:.2f}%)",
        f"  Mandate search with both funds forward: {'no mix passes' if w is None else ' / '.join(str(round(x * 100)) for x in w)}",
        f"  Best mix under the 70% equity cap, BIL 30 / VXUS 70: return estimate {best:.2f}% against the 6.5% objective",
        f"  Held portfolio (Project 2), 65 / 0 / 0 / 20 / 15: return estimate {held['measures']['return']:.2f}%, "
        f"verdict {held['verdict']}",
        f"  Held portfolio with VTI forward and VXUS on its history: return estimate "
        f"{held_vti['measures']['return']:.2f}%, verdict {held_vti['verdict']}",
    ])


def build():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ig.main()
    head = ("Visible executed output: `python src/integration.py`, then the forward valuation.\n"
            "Data as of 2026-09-30. Regenerate with `python scripts/make_output.py`; "
            "tests/test_output.py fails if this file is stale.\n\n")
    return head + buf.getvalue().rstrip() + "\n" + forward_section() + "\n"


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write(build())
    print(f"Wrote {os.path.relpath(OUT, ROOT)}")

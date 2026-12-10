"""Run the forward valuation at one VXUS growth rate, for a Locked Changed-Input Record.

    python scripts/vxus_growth_run.py          # the committed value, 3% (the "before" output)
    python scripts/vxus_growth_run.py 0.04     # a changed value, as a decimal (the "after" output)

Prints VXUS's forward return, the mandate search with both equity funds valued forward, the best mix under the
70% equity cap, and the held portfolio. Changes no file. The prediction must be written with AI off and
committed and pushed before the changed value is run.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import ai_desk as ad  # noqa: E402
import fund_forward as ff  # noqa: E402
import process as pr  # noqa: E402
import scenario as scn  # noqa: E402
import stock_valuation as sv  # noqa: E402


def run(growth):
    rows = sv.desk(ai=ad.admitted_drivers(sv.dd.desk_tickers(), live=False))
    vti = sv.look_through(rows, "Base")["vti_new"]
    vx = ff.forward_return("VXUS", growth)
    est = scn.estimates_with_vti(vti, vx)
    w = pr.constrained_portfolio(est)
    best = pr.judge([0.3, 0, 0, 0, 0.7], est)["measures"]["return"]
    held = pr.judge([0.65, 0, 0, 0.20, 0.15], est)
    print(f"VXUS growth {growth * 100:.2f}%: VXUS forward return {vx:.2f}% (VTI look-through base {vti:.2f}%)")
    print(f"  Mandate search, both equity funds forward: "
          f"{'no mix passes' if w is None else ' / '.join(str(round(x * 100)) for x in w)}")
    print(f"  Best mix under the 70% equity cap, BIL 30 / VXUS 70: {best:.2f}% against the 6.5% objective")
    print(f"  Held 65 / 0 / 0 / 20 / 15: {held['measures']['return']:.2f}%, {held['verdict']}")


if __name__ == "__main__":
    run(float(sys.argv[1]) if len(sys.argv) > 1 else sv.TERMINAL_GROWTH)

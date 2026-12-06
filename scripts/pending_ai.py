"""Run the AI calls left pending on 2026-12-05 (GenAI Studio was down), caching each in data/ai_cache/.

    python scripts/pending_ai.py

XOM's driver proposal, three investor memos and committee brief; the guarded readings of NVIDIA's Item 5.02
8-Ks; then the morning note. Independent calls run three at a time. Cached calls are not repeated.
"""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ai_desk as ad          # noqa: E402
import ai_filings as af       # noqa: E402
import market_data as md      # noqa: E402
import stock_valuation as sv  # noqa: E402


def step(label, fn):
    t0 = time.time()
    try:
        r = fn()
        status = r.get("status") or ("admitted" if r.get("admitted") else f"refused: {r.get('reason')}")
        print(f"{label:<26} {str(status)[:110]:<60} {time.time() - t0:5.0f}s  {'; '.join(r.get('problems') or [])[:150]}", flush=True)
        return r
    except Exception as err:
        print(f"{label:<26} ERROR {type(err).__name__}: {err}  {time.time() - t0:5.0f}s", flush=True)


f502 = [f for f in md.filings_between("NVDA", "2026-06-30", "2026-12-05", forms=("8-K",)) if "5.02" in f["items"]]
with ThreadPoolExecutor(3) as pool:      # round 1: independent calls
    jobs = [pool.submit(step, "XOM drivers", lambda: ad.propose_drivers("XOM", live=True))]
    jobs += [pool.submit(step, f"NVDA 8-K {f['filed']}", lambda f=f: af.read_8k(f, live=True)) for f in f502]
    jobs += [pool.submit(step, f"XOM memo {p}", lambda p=p: ad.investor_memo("XOM", p, live=True)) for p in ad.PERSONAS]
    [j.result() for j in jobs]

tickers = [t for t in sv.dd.POOL if os.path.exists(os.path.join(sv.DESK, "facts", f"{t}.json"))]
rows = sv.desk(ai=ad.admitted_drivers(tickers, live=False))   # round 2: needs XOM's drivers
xom = next(r for r in rows if r["ticker"] == "XOM")
step("XOM brief", lambda: ad.committee_brief(xom, live=True))

import morning_book as mb     # noqa: E402  round 3: needs the 8-K readings
mb._DECISION = None
step("morning note", lambda: af.morning_note(mb.build("2026-12-05", "2026-09-30"), live=True))
print("DONE", flush=True)

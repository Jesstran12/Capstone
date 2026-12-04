"""Run every AI task for every stock, live, and cache the answers in data/ai_cache/.

    python scripts/ai_batch.py          (needs GENAI_API_KEY in .env or the environment)

Order: driver proposals; the desk revalued with the admitted drivers; three investor memos per stock;
a committee brief per valued stock. Calls already cached are not repeated. One failure never stops the rest.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ai_desk as ad          # noqa: E402
import stock_valuation as sv  # noqa: E402

tickers = [t for t in sv.dd.POOL if os.path.exists(os.path.join(sv.DESK, "facts", f"{t}.json"))]
skip = sv.dd.FINANCIALS | {"V"}


def step(label, fn):
    t0 = time.time()
    try:
        r = fn()
        print(f"{label:<28} {r['status']:<10} {time.time() - t0:5.0f}s  {'; '.join(r.get('problems') or [])[:150]}", flush=True)
        return r
    except Exception as err:
        print(f"{label:<28} ERROR      {time.time() - t0:5.0f}s  {err}", flush=True)


for t in tickers:
    if t not in skip:
        step(f"{t} drivers", lambda: ad.propose_drivers(t, live=True))
admitted = ad.admitted_drivers(tickers, live=False)
print(f"\nDrivers admitted: {len(admitted)} of {len([t for t in tickers if t not in skip])}: {', '.join(admitted)}\n", flush=True)
rows = sv.desk(ai=admitted)
for t in tickers:
    for p in ad.PERSONAS:
        step(f"{t} memo {p}", lambda: ad.investor_memo(t, p, live=True))
for r in rows:
    if r["covered"]:
        step(f"{r['ticker']} brief", lambda: ad.committee_brief(r, live=True))
print("\nDONE", flush=True)

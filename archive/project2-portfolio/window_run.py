"""Locked Changed-Input Record #2: the estimation window, run on the final optimizer.

Usage:
    python3 window_run.py            # base case (all complete months); reproduces the report
    python3 window_run.py 48         # the changed input: estimate on the last 48 months only

The decision-critical input: the memo says the answer moves up to 20 points when the window
changes, and the adoption gate GATE-1 fires when any weight moves more than STABILITY_LIMIT.
This script changes ONLY the window and prints, for base and changed window side by side: the
constrained weights, return estimate, volatility, mandate verdict, the largest single-fund move,
and whether that move alone would fire GATE-1. Nothing in output/ is written.
"""
import sys

import client_mandate as cm
import process as pr


def summary(est):
    w = pr.constrained_portfolio(est)
    if w is None:
        return {"window": est["label"], "weights": None}
    j = pr.judge(w, est)
    return {"window": est["label"], "weights": [round(x * 100) for x in w],
            "return": j["measures"]["return"], "volatility": j["measures"]["volatility"],
            "verdict": j["verdict"]}


def show(tag, s, tickers):
    print(f"{tag}: {s['window']}")
    if s["weights"] is None:
        print("  no mix passes the mandate")
        return
    print("  weights " + " / ".join(f"{t} {x}" for t, x in zip(tickers, s["weights"])))
    print(f"  return {s['return']:.2f}%  volatility {s['volatility']:.2f}%  verdict {s['verdict']}")


def main(argv):
    rows, _ = pr.complete_rows(pr.validate_rows(pr.read_rows()))
    base = pr.estimate(rows)
    n = len(base["monthly"])
    months = int(argv[1]) if len(argv) > 1 else n
    if not 24 <= months <= n:
        sys.exit(f"window must be between 24 and {n} months")
    changed = pr.estimate(rows, months) if months < n else base
    b, c = summary(base), summary(changed)
    show("BASE   ", b, base["tickers"])
    show("CHANGED", c, base["tickers"])
    if b["weights"] and c["weights"]:
        moves = [abs(x - y) for x, y in zip(b["weights"], c["weights"])]
        i = max(range(len(moves)), key=moves.__getitem__)
        print(f"Largest move: {moves[i]} points ({base['tickers'][i]}). "
              f"Alone fires GATE-1 (> {pr.STABILITY_LIMIT:.0f} points)? "
              f"{'YES' if moves[i] > pr.STABILITY_LIMIT else 'no'}")


if __name__ == "__main__":
    main(sys.argv)

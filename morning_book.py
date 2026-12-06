"""Morning Book: one screen that answers "is anything wrong today, what is close to wrong, what changed?"

Built 2026-12-05. Acceptance tests: tests/test_morning_book.py. Plan: docs/morning-book-plan.md.

The portfolio panels (headroom, break-even, trailing return) use the system's decision as of 2026-09-30:
Project 2's prices end with September, so a later as-of date moves the rates, the filings, the calendar and
the triggers, not the weights. An as-of date before 2026-09-30 is refused.

Code computes every number on the page. The two AI pieces (what an 8-K says, the morning note) live in
ai_filings.py and pass a guard before they are shown.

    build(as_of, prev_as_of)  -> the whole page as one dict; app.py only lays it out
Education, not investment advice.
"""
import csv
import datetime as dt
import os

import integration as ig      # noqa: F401  NVDA hand-off, base estimates, rate test
import client_mandate as cm   # noqa: F401  Project 2: RULES, measure, check
import process as pr          # noqa: F401  Project 2: estimate, judge, constrained_portfolio, trailing_12m
import market_data as md      # noqa: F401  FRED, EDGAR, Vanguard (cached)

AS_OF = md.AS_OF
NEAR_SHARE = 0.25             # a trigger is "near" when the distance left is within 25% of its threshold (judgment)
CALENDAR_FILE = os.path.join(md.MARKET, "calendar.csv")   # date, event, source link; entered by hand
CALENDAR_DAYS = 10            # trading days ahead shown on the page
HOLDINGS = ("BIL", "VXUS", "VTI", "IEF", "LQD")
FILING_TICKERS = md.FILING_TICKERS   # NVDA plus the desk's largest VTI weights

STATUS = ("fired", "near", "clear", "not known")


VTI_REENTRY = 10.5            # percent: memo trigger, the look-through VTI estimate at which VTI re-enters
NVDA_WEIGHT_FLOOR = 1.0       # percent: memo trigger, verified NVDA weight in VTI below this
TOP_ROLES_TRIGGER = "NVIDIA files an 8-K Item 5.02 naming its CEO or CFO"


# ---------------------------------------------------------------- panels
def mandate_headroom(weights, est, rules=None):
    """One row per rule M1-M7: {rule, text, measured, limit, room, passed}.

    room is how far the measure can move before the rule fails, in the rule's own units, positive = room left
    (M5: return - objective; M6: limit - loss_95; M7: worst_12m + limit; M3: reserve - minimum; M4: cap - equity).
    Known answer: Project 2's 65/0/0/20/15 has M5 room 6.54 - 6.50 = 0.04 pp.
    """
    rules = rules or cm.RULES
    j = pr.judge(weights, est, rules)
    m = j["measures"]
    limits = {"M1": (100.0, -abs(m["total"] - 100) if abs(m["total"] - 100) >= 1e-6 else 0.0),
              "M2": (0.0, m["lowest"]),
              "M3": (rules["reserve_min"], m["reserve"] - rules["reserve_min"]),
              "M4": (rules["equity_max"], rules["equity_max"] - m["equity"]),
              "M5": (rules["objective"], m["return"] - rules["objective"]),
              "M6": (rules["loss_limit"], rules["loss_limit"] - m["loss_95"]),
              "M7": (-rules["loss_limit"], m["worst_12m"] + rules["loss_limit"])}
    return [{"rule": rid, "text": text, "measured": value, "limit": limits[rid][0], "room": limits[rid][1],
             "passed": ok} for rid, text, value, ok in j["checks"]]


def bill_yield_breakeven(weights, est, rules=None):
    """The BIL return (percent a year) at which M5 just holds, with every other estimate unchanged:
    (objective - sum of the other funds' weight x return) / BIL weight. None if BIL's weight is 0.
    BIL's estimate in Project 2 is its past return, not today's yield; compare with rates_panel's DTB3."""
    rules = rules or cm.RULES
    b = est["tickers"].index("BIL")
    if not weights[b]:
        return None
    others = sum(w * r for k, (w, r) in enumerate(zip(weights, est["returns"])) if k != b)
    return (rules["objective"] - others) / weights[b]


def rates_panel(as_of=AS_OF, prev_as_of=None):
    """{series: {label, observed, value, change}} for md.FRED_SERIES, values known at as_of.
    change is versus the value known at prev_as_of (None if prev_as_of is None)."""
    out = {}
    for sid, label in md.FRED_SERIES.items():
        now = md.value_known_at(sid, as_of)
        prev = md.value_known_at(sid, prev_as_of) if prev_as_of else None
        out[sid] = {"label": label, "observed": now[0] if now else None, "value": now[1] if now else None,
                    "change": (now[1] - prev[1]) if (now and prev) else None}
    return out


def _status(distance, threshold, fired):
    if fired is None or distance is None:
        return "not known"
    if fired:
        return "fired"
    return "near" if abs(distance) <= NEAR_SHARE * max(abs(threshold), 1e-9) else "clear"


def _row(trigger, now, threshold, distance, fired, reverses_to, source, status=None):
    return {"trigger": trigger, "now": now, "threshold": threshold, "distance": distance,
            "status": status or _status(distance, threshold, fired), "reverses_to": reverses_to, "source": source}


def _decision():
    """The system's current recommendation: the desk's base-case look-through (admitted AI drivers),
    with the estimates it was chosen under. Cached for the session."""
    global _DECISION
    if _DECISION is None:
        import ai_desk as ad
        import stock_valuation as sv
        tickers = [t for t in sv.dd.POOL if os.path.exists(os.path.join(sv.DESK, "facts", f"{t}.json"))]
        base = ig.base_estimates()
        lt = sv.look_through(sv.desk(ai=ad.admitted_drivers(tickers, live=False)), "Base", est=base)
        returns = list(base["returns"])
        returns[base["tickers"].index("VTI")] = lt["vti_new"]
        _DECISION = {"look_through": lt, "est": pr.with_returns(base, returns),
                     "weights": [x / 100 for x in lt["weights"]]}
    return _DECISION


_DECISION = None


def trigger_board(as_of=AS_OF, book=None):
    """One row per reversal trigger in docs/decision-memo.md section 5:
    {trigger, now, threshold, distance, status in STATUS, reverses_to, source}. Computed by code."""
    import ai_filings as af
    d = _decision()
    rows = []
    w, src = md.nvda_weight_or_judgment()
    rows.append(_row("Verified NVDA weight in VTI below about 1%", f"{w * 100:.2f}% ({src})", NVDA_WEIGHT_FLOOR,
                     w * 100 - NVDA_WEIGHT_FLOOR, w * 100 < NVDA_WEIGHT_FLOOR,
                     "Project 2's original 65 / 0 / 0 / 20 / 15", "market_data.nvda_weight_or_judgment"))
    v = d["look_through"]["vti_new"]
    rows.append(_row("Admitted AI drivers lift the look-through VTI estimate to 10.5% or more", f"{v:.2f}%",
                     VTI_REENTRY, VTI_REENTRY - v, v >= VTI_REENTRY, "the VTI cut is reduced; rerun the search",
                     "stock_valuation.look_through (Base)"))
    h = ig.nvda_handoff()
    base = next(c for c in h["cases"] if c["case"] == "Base")
    rows.append(_row("NVDA price falls below the base value with P1's checks passing",
                     f"${h['price']:.2f} (close {h['as_of']}) vs ${base['value']:.2f}", base["value"],
                     h["price"] - base["value"], h["price"] < base["value"] and base["valid"],
                     "P1 re-opens initiation; the VTI cut is unwound", "integration.nvda_handoff"))
    for name, effect in (("Data Center revenue falls quarter on quarter", "P1 rebuilds as the low case"),
                         ("Gross-margin guidance below 72% and falling", "P1 margin path -3 pp")):
        rows.append(_row(name + " (AI-read release, guarded)", "no guarded extraction on file", None, None, None,
                         effect, "ai_triggers.extract_trigger_facts"))
    t12 = pr.trailing_12m(d["weights"], d["est"]["monthly"])
    lim = cm.RULES["loss_limit"]
    rows.append(_row("Trailing 12-month portfolio return below -10% (P2 STOP-2)", f"{t12:+.2f}%", -lim,
                     t12 + lim, t12 < -lim, "stop, move to bills", "process.trailing_12m (to 2026-09)"))
    f502 = [f for f in md.filings_between("NVDA", "2026-06-30", as_of, forms=("8-K",)) if "5.02" in f["items"]]
    if not f502:
        rows.append(_row(TOP_ROLES_TRIGGER, "no Item 5.02 filed since 2026-06-30", None, None, False,
                         "committee review: rerun P1's low case", "EDGAR submissions (code)", status="clear"))
    else:
        readings = [af.read_8k(f, live=False) for f in f502]   # the page never calls the model
        hit = [f for f, r in zip(f502, readings) if af.management_change(r)]
        unread = [f for f, r in zip(f502, readings) if not r["admitted"]]
        dates = ", ".join(f["filed"] for f in f502)
        status = "fired" if hit else ("not known" if unread else "clear")
        rows.append(_row(TOP_ROLES_TRIGGER, f"Item 5.02 filed {dates}; "
                         f"{len(hit)} admitted reading(s) name a top officer, {len(unread)} not read or refused",
                         None, None, None, "committee review: rerun P1's low case before the next decision",
                         "EDGAR item codes (code) + ai_filings.read_8k (AI, guarded)", status=status))
    r = ig.shared_rate_test()
    rows.append(_row("Risk-free rate the system uses for NVDA differs from DGS10 by more than 25 bp",
                     f"{r['system_gap_bp']:.0f} bp", ig.RATE_TOLERANCE * 1e4,
                     ig.RATE_TOLERANCE * 1e4 - abs(r["system_gap_bp"]), r["fails"], "re-align before any decision use",
                     "integration.shared_rate_test"))
    return rows


def new_filings(as_of=AS_OF, since=None, tickers=FILING_TICKERS):
    """Filings for `tickers` with since < filed <= as_of (md.filings_between), watched items first.
    since defaults to 7 calendar days before as_of."""
    since = since or (dt.date.fromisoformat(as_of) - dt.timedelta(days=7)).isoformat()
    out = [f for t in tickers for f in md.filings_between(t, since, as_of)]
    return sorted(out, key=lambda f: (not f["watched"], f["filed"]), reverse=False)


def calendar(as_of=AS_OF, days=CALENDAR_DAYS, path=CALENDAR_FILE):
    """Events from the committed calendar file dated after as_of, within `days` trading days
    (weekdays; market holidays are not removed). Columns: date, event, source."""
    if not os.path.exists(path):
        return []
    d, n = dt.date.fromisoformat(as_of), 0
    while n < days:
        d += dt.timedelta(days=1)
        n += d.weekday() < 5
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if as_of < r["date"] <= d.isoformat()]


# ---------------------------------------------------------------- the page
def build(as_of=AS_OF, prev_as_of=None, weights=None):
    """The whole Morning Book as one dict:
    {as_of, prev_as_of, weights, verdict, headroom, bill_breakeven, rates, triggers, filings, calendar}.
    weights default to the system's current recommendation (the base-case look-through result).
    Uses only data published or filed on or before as_of. Runs offline on the committed caches."""
    if as_of < AS_OF:
        raise ValueError(f"the system's decision is dated {AS_OF}; choose that date or later")
    d = _decision()
    est = d["est"]
    w = weights or d["weights"]
    j = pr.judge(w, est)
    return {"as_of": as_of, "prev_as_of": prev_as_of, "tickers": est["tickers"],
            "weights": [round(x * 100, 2) for x in w], "verdict": j["verdict"],
            "vti_estimate": est["returns"][est["tickers"].index("VTI")],
            "headroom": mandate_headroom(w, est), "bill_breakeven": bill_yield_breakeven(w, est),
            "bil_estimate": est["returns"][est["tickers"].index("BIL")],
            "rates": rates_panel(as_of, prev_as_of), "triggers": trigger_board(as_of),
            "filings": new_filings(as_of, prev_as_of), "calendar": calendar(as_of)}


def what_changed(prev, book):
    """Differences between two build() results: rates that moved, rules whose room shrank, triggers whose
    status changed or whose distance shrank, filings that are new, weights or verdict that changed."""
    out = []
    if prev["weights"] != book["weights"] or prev["verdict"] != book["verdict"]:
        out.append(f"Portfolio {prev['weights']} {prev['verdict']} -> {book['weights']} {book['verdict']}")
    for sid, r in book["rates"].items():
        a, b = prev["rates"][sid]["value"], r["value"]
        if a is not None and b is not None and abs(b - a) > 1e-9:
            out.append(f"{sid} {a:.2f} -> {b:.2f} ({b - a:+.2f})")
    room = {r["rule"]: r["room"] for r in prev["headroom"]}
    for r in book["headroom"]:
        if r["room"] < room[r["rule"]] - 1e-9:
            out.append(f"{r['rule']} room {room[r['rule']]:.2f} -> {r['room']:.2f}")
    old = {t["trigger"]: t for t in prev["triggers"]}
    for t in book["triggers"]:
        o = old.get(t["trigger"])
        if o and o["status"] != t["status"]:
            out.append(f"Trigger '{t['trigger']}': {o['status']} -> {t['status']}")
        elif o and None not in (o["distance"], t["distance"]) and abs(t["distance"]) < abs(o["distance"]) - 1e-9:
            out.append(f"Trigger '{t['trigger']}' closer: {o['distance']:.2f} -> {t['distance']:.2f}")
    seen = {f["accession"] for f in prev["filings"]}
    out += [f"New {f['ticker']} {f['form']} filed {f['filed']} items {', '.join(f['items']) or '-'}"
            for f in book["filings"] if f["accession"] not in seen]
    return out


def render(b):
    """The printed page as text: the only numbers the morning note may use."""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _print_book(b)
    return buf.getvalue()


def main(as_of=AS_OF, prev_as_of=None):
    """Print the Morning Book for as_of (text version of the app tab)."""
    b = build(as_of, prev_as_of)
    _print_book(b)
    return b


def _print_book(b):
    print(f"MORNING BOOK as of {b['as_of']}  (education, not investment advice)")
    print("Portfolio " + " / ".join(f"{t} {w:g}" for t, w in zip(b["tickers"], b["weights"])) + f"  {b['verdict']}")
    print("\nMandate room")
    for r in b["headroom"]:
        print(f"  {r['rule']} {r['text']:<45} measured {r['measured']:8.2f}  room {r['room']:+8.2f}")
    be = b["bill_breakeven"]
    print(f"\nBIL return at which M5 just holds: {be:.2f}% (BIL's estimate, its past return: {b['bil_estimate']:.2f}%)"
          if be is not None else "\nNo BIL in the portfolio")
    print("\nRates (known at as-of)")
    for sid, r in b["rates"].items():
        ch = "" if r["change"] is None else f" ({r['change']:+.2f})"
        print(f"  {sid:<11} {r['value']:6.2f}{ch}  observed {r['observed']}  {r['label']}")
    print("\nTrigger board")
    for t in b["triggers"]:
        print(f"  [{t['status']:^9}] {t['trigger']}: {t['now']}")
    print(f"\nFilings since {b['prev_as_of'] or '7 days before'}")
    for f in b["filings"] or []:
        flag = ", ".join(f"{c} {md.WATCH_ITEMS[c]}" for c in f["watched"])
        print(f"  {f['filed']} {f['ticker']:<5} {f['form']:<5} {', '.join(f['items'])}  {flag}")
    if not b["filings"]:
        print("  none")
    print("\nCalendar (next 10 trading days)")
    for e in b["calendar"] or []:
        print(f"  {e['date']} {e['event']}  ({e['source']})")
    if not b["calendar"]:
        print("  no events entered in data/market/calendar.csv")


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:3])

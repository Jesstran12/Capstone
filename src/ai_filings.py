"""Morning Book, AI layer: read a flagged 8-K, and write the morning note. The model reads; code decides.

Built 2026-12-05. Plan: docs/build-notes/morning-book-plan.md. Acceptance tests: tests/test_morning_book.py.

Why this is AI work: an 8-K's wording is free text that changes every time (who left, when, why, who
replaces them). Code knows THAT an Item 5.02 was filed (EDGAR's index says so); only a reader can say WHAT
happened. Code then decides what it means for the triggers.

Client and cache: ai_desk.ask (Purdue GenAI Studio, every call cached in data/ai_cache/ with prompt, model,
raw output and timestamp). With no key and no cache entry the task returns "not run" and the page shows the
filing's item codes only.
Education, not investment advice.
"""
import json
import re

import ai_desk as ad          # ask(), unsupported_numbers(), _quote_form()
import ai_triggers as at      # parse()
import market_data as md

EVENT_TYPES = ("officer departure", "officer appointment", "earnings release", "impairment",
               "restatement", "cybersecurity incident", "other")
ROLE_WORDS = ("chief executive officer", "chief financial officer", "ceo", "cfo")
TOP_TITLES = ("president", "chairman", "chair of the board")   # only as the whole title: "executive vice
                                                               # president" is not the president (2026-12-06 fix)


SYSTEM_8K = ("You read one SEC Form 8-K. Use only the text given. Quote sentences exactly as written. "
             "Never add a number, a name or a date that is not in the text. Answer with one JSON object and nothing else.")
SYSTEM_NOTE = ("You write a short morning note for an investment committee from a printed report. Use only numbers "
               "that appear in the report, written exactly as printed. Do not recommend buying or selling anything. "
               "Answer with one paragraph of plain prose, at most 120 words.")
ADVICE_WORDS = re.compile(r"(?i)\b(buy|sell|purchase|short|go long|we recommend|you should)\b")

# What a committee member most needs from the note, decided by code from the page (correction of 2026-12-06: a note
# passed the number guard while calling M3, with 56 points of room, "close to wrong" and omitting the fired CEO trigger).
STRUCTURAL_RULES = ("M1", "M2")   # at +0.00 by construction for any fully invested long-only mix: no market move breaks them
TRIGGER_TERMS = [                 # (part of the trigger's name, words that count as the note naming it)
    ("Item 5.02", r"5\.02|chief executive|chief financial|\bCEO\b|\bCFO\b|top officer"),
    ("weight in VTI", r"weight"),
    ("look-through VTI estimate", r"look-through|VTI estimate"),
    ("below the base value", r"base value"),
    ("Data Center revenue", r"data center"),
    ("Gross-margin", r"gross[- ]margin"),
    ("Trailing 12-month", r"trailing|12-month"),
    ("Risk-free rate", r"risk-free|DGS10"),
]


def prompt_8k(filing, text):
    """The exact prompt: return JSON {event_type (one of EVENT_TYPES), items: [...], summary (two sentences),
    quotes: [up to 3 verbatim sentences], effective_date or null, roles: [...]}."""
    return (f"Company: {filing.get('ticker', '')}. Form 8-K filed {filing.get('filed', '')}.\n"
            "Return a JSON object with these keys:\n"
            f'- "event_type": one of {json.dumps(list(EVENT_TYPES))}\n'
            '- "items": the Item numbers the filing reports, as strings like "5.02"\n'
            '- "summary": two sentences saying what happened, in plain English\n'
            '- "quotes": up to three sentences copied word for word from the text that support the summary\n'
            '- "effective_date": the date the event takes effect, exactly as written in the text, or null\n'
            '- "roles": the job titles of any officer or director who leaves or is appointed, lower case\n\n'
            "FILING TEXT:\n<<<\n" + text + "\n>>>")


def guard_8k(out, filing, text):
    """Refuse (return a reason) unless:
      * out["items"] equals filing["items"] exactly (EDGAR's index, read by code)
      * event_type is in EVENT_TYPES
      * every quote appears verbatim in the text (ad._quote_form)
      * every number in summary appears in the text (ad.unsupported_numbers)
      * effective_date, if given, appears in the text
    Return None when admitted."""
    if not isinstance(out, dict):
        return "not a JSON object"
    items = [str(x).strip() for x in out.get("items") or []]
    if sorted(items) != sorted(filing.get("items") or []):
        return f"items {items} differ from EDGAR's {filing.get('items')}"
    if out.get("event_type") not in EVENT_TYPES:
        return f"event_type {out.get('event_type')!r} is not one of {EVENT_TYPES}"
    summary = out.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        return "summary missing"
    quotes = out.get("quotes") or []
    if not isinstance(quotes, list) or len(quotes) > 3:
        return "quotes must be a list of at most three sentences"
    page = ad._quote_form(text)
    for q in quotes:
        if not isinstance(q, str) or ad._quote_form(q).rstrip(".;,:") not in page:
            return f"quote not found verbatim: {str(q)[:80]!r}"
    bad = ad.unsupported_numbers(summary, text)
    if bad:
        return f"summary numbers not in the filing: {', '.join(bad)}"
    eff = out.get("effective_date")
    if eff and ad._quote_form(str(eff)) not in page:
        return f"effective_date {eff!r} not in the filing"
    if not isinstance(out.get("roles", []), list):
        return "roles must be a list"
    return None


def read_8k(filing, live=None):
    """{admitted, reason, event_type, items, summary, quotes, effective_date, roles, cache_key}.
    Fetches text with market_data.filing_text (cached), asks through ad.ask, applies guard_8k."""
    empty = {"admitted": False, "event_type": None, "items": filing.get("items", []), "summary": None,
             "quotes": [], "effective_date": None, "roles": [], "cache_key": None}
    text = md.filing_text(filing)
    if not text:
        return {**empty, "reason": "filing text not cached (run market_data.py)"}
    r = ad.ask("8k", SYSTEM_8K, prompt_8k(filing, text), live=live)
    if r.get("raw") is None:
        return {**empty, "reason": r.get("status", "not run"), "cache_key": r.get("key")}
    try:
        out = at.parse(r["raw"])
    except (ValueError, json.JSONDecodeError) as err:
        return {**empty, "reason": f"unparseable: {err}", "cache_key": r.get("key")}
    reason = guard_8k(out, filing, text)
    return {"admitted": reason is None, "reason": reason, "event_type": out.get("event_type"),
            "items": filing.get("items", []), "summary": out.get("summary"), "quotes": out.get("quotes") or [],
            "effective_date": out.get("effective_date"), "roles": [str(x).lower() for x in out.get("roles") or []],
            "cache_key": r.get("key")}


def management_change(reading):
    """Code's decision, not the model's: True when an admitted reading is Item 5.02 and its roles include a
    word in ROLE_WORDS. Feeds a 'management change at a top holding' row on the trigger board."""
    if not reading.get("admitted") or "5.02" not in (reading.get("items") or []):
        return False
    roles = [str(r).lower().strip() for r in reading.get("roles") or []]
    return any(w in r for r in roles for w in ROLE_WORDS) or any(r in TOP_TITLES for r in roles)


def morning_note(book, live=None):
    """One paragraph from a morning_book.build() result. Guard (guard_note): every number must be one build()
    printed; no buy/sell wording; every fired trigger and the rule with the least room named. Refused -> no note.
    Returns {admitted, reason, note, cache_key}."""
    import morning_book as mb
    printed = mb.render(book)
    prompt = ("Write the morning note from this report. Say what is wrong, what is close to wrong, and what is "
              "new.\n\nREPORT:\n<<<\n" + printed + "\n>>>")
    r = ad.ask("note", SYSTEM_NOTE, prompt, live=live)
    if r.get("raw") is None:
        return {"admitted": False, "reason": r.get("status", "not run"), "note": None, "cache_key": r.get("key")}
    note = r["raw"].strip()
    reason = guard_note(note, book, printed)
    return {"admitted": reason is None, "reason": reason, "note": note if reason is None else None,
            "raw": note, "cache_key": r.get("key")}


def note_must_name(book):
    """(fired trigger names, rule id): every fired trigger on the page, and the rule with the least room among
    those the market can move (M3-M7). Code decides both; the note only has to say them."""
    fired = [t["trigger"] for t in book["triggers"] if t["status"] == "fired"]
    movable = [h for h in book["headroom"] if h["rule"] not in STRUCTURAL_RULES]
    return fired, (min(movable, key=lambda h: h["room"])["rule"] if movable else None)


def _names_trigger(note, trigger):
    for key, words in TRIGGER_TERMS:
        if key.lower() in trigger.lower():
            return re.search(words, note, re.I) is not None
    return trigger.lower() in note.lower()    # a trigger without listed words must be named in full


def guard_note(note, book, printed):
    """None if the note is admitted, else the reason. Numbers must be printed on the page; no advice wording; every
    fired trigger named; the rule with the least room (M3-M7) named by its id."""
    bad = ad.unsupported_numbers(note, printed)
    if bad:
        return f"numbers not printed in the book: {', '.join(bad)}"
    if ADVICE_WORDS.search(note):
        return "advice wording"
    fired, tight = note_must_name(book)
    gaps = [f"omits the fired trigger: {t}" for t in fired if not _names_trigger(note, t)]
    if tight and not re.search(rf"\b{tight}\b", note):
        gaps.append(f"omits {tight}, the rule with the least room")
    return "; ".join(gaps) or None

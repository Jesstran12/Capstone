"""Morning Book, AI layer: read a flagged 8-K, and write the morning note. The model reads; code decides.

SKELETON (2026-12-05). Contracts below; each raises NotImplementedError until built. Plan:
docs/morning-book-plan.md. Acceptance tests: tests/test_morning_book.py.

Why this is AI work: an 8-K's wording is free text that changes every time (who left, when, why, who
replaces them). Code knows THAT an Item 5.02 was filed (EDGAR's index says so); only a reader can say WHAT
happened. Code then decides what it means for the triggers.

Client and cache: ai_desk.ask (Purdue GenAI Studio, every call cached in data/ai_cache/ with prompt, model,
raw output and timestamp). With no key and no cache entry the task returns "not run" and the page shows the
filing's item codes only.
Education, not investment advice.
"""
import ai_desk as ad          # noqa: F401  ask(), unsupported_numbers(), _quote_form()

EVENT_TYPES = ("officer departure", "officer appointment", "earnings release", "impairment",
               "restatement", "cybersecurity incident", "other")
ROLE_WORDS = ("chief executive officer", "chief financial officer", "president", "chairman")


def prompt_8k(filing, text):
    """The exact prompt: return JSON {event_type (one of EVENT_TYPES), items: [...], summary (two sentences),
    quotes: [up to 3 verbatim sentences], effective_date or null, roles: [...]}."""
    raise NotImplementedError("ai_filings.prompt_8k: skeleton")


def guard_8k(out, filing, text):
    """Refuse (return a reason) unless:
      * out["items"] equals filing["items"] exactly (EDGAR's index, read by code)
      * event_type is in EVENT_TYPES
      * every quote appears verbatim in the text (ad._quote_form)
      * every number in summary appears in the text (ad.unsupported_numbers)
      * effective_date, if given, appears in the text
    Return None when admitted."""
    raise NotImplementedError("ai_filings.guard_8k: skeleton")


def read_8k(filing, live=None):
    """{admitted, reason, event_type, summary, quotes, effective_date, roles, cache_key}.
    Fetches text with market_data.filing_text, asks through ad.ask, applies guard_8k."""
    raise NotImplementedError("ai_filings.read_8k: skeleton")


def management_change(reading):
    """Code's decision, not the model's: True when an admitted reading is Item 5.02 and its roles include a
    word in ROLE_WORDS. Feeds a 'management change at a top holding' row on the trigger board."""
    raise NotImplementedError("ai_filings.management_change: skeleton")


def morning_note(book, live=None):
    """One paragraph from a morning_book.build() result. Guard: every number must be one build() printed
    (ad.unsupported_numbers against the printed book); no buy/sell wording. Refused -> the page shows the
    panels without a note."""
    raise NotImplementedError("ai_filings.morning_note: skeleton")

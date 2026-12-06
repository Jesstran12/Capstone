# Beyond the base: the Morning Book (plan and build log)

> **AI announcement.** I used Claude Code (Anthropic, Claude Opus 5.5) to draft this plan and the skeleton
> modules it names. Inside the running system, Purdue GenAI Studio will read 8-K filings and write the
> morning note; code fetches every number and makes every decision. The analysis and the decision are mine.
>
> **Education, not investment advice.** A FIN 43900 capstone on a hypothetical client.

Status (2026-12-05): **built**, except the pieces that need a person or a live service: R1 (needs its own
Locked prediction first), the Vanguard holdings file (R2), the calendar entries, and the live 8-K readings
and morning note (GenAI Studio timed out on 2026-12-05; the page shows "not known" until they are cached).
10 acceptance tests pass; the holdings test is skipped until the file is committed.

## Why

A CEO's resignation, like Jensen Huang's, is the kind of event a company reports on an 8-K (Item 5.02). A
professional reads that filing before the open; this system learns of it only when someone reruns it. The base capstone answers
"what should the committee do as of 2026-09-30?" The Morning Book answers the question a committee asks
every day after approval: **is anything wrong today, what is close to wrong, and what changed?**

It also gives evidence for Question 2 of the decision (approve / revise / defer / reject the system): a
system that is monitored and has a replayed track record can be approved; one that is not can only be
revised.

## The rule that governs every feature

**Code collects numbers; AI reads text; code decides.** The same rule as `ai_desk.py`. A yield, a price, a
filing date or an 8-K item code comes from an API, cached under `data/market/`, never from a model. The
model reads what code downloaded (an 8-K's text) and writes prose (the morning note); a guard checks every
number and quote before anything is shown. A feature that cannot change, or come close to changing, one of
the two answers in the decision memo is not built.

## What the page shows (one screen, as-of date selectable, default 2026-09-30)

| Panel | Question it answers | Function | Source (code) | AI? |
|---|---|---|---|---|
| Mandate room | How far is each rule M1–M7 from failing? | `morning_book.mandate_headroom` | P2 `client_mandate.measure` / `check` | no |
| Bill-yield break-even | At what T-bill yield does M5 (6.5% objective) fail? 60% of the book is BIL | `morning_book.bill_yield_breakeven` | P2 estimates + FRED DTB3 | no |
| Rates | T-bill, 10-year, 2s10s, IG credit spread, and change since the last as-of | `morning_book.rates_panel` | FRED: DTB3, DGS10, T10Y2Y, BAMLC0A0CM | no |
| Trigger board | Each reversal trigger: now / threshold / distance / fired | `morning_book.trigger_board` | decision memo §5, computed by code | no |
| New filings | 8-Ks and 10-Q/10-Ks for NVDA and the desk since the last as-of, flagged by item code | `morning_book.new_filings` | SEC EDGAR submissions API (`items` field) | no |
| What an 8-K says | Two sentences per flagged 8-K, and the event type | `ai_filings.read_8k` | the filing text code downloaded | **yes, guarded** |
| Calendar | FOMC, CPI, payrolls, earnings dates in the next 10 trading days | `morning_book.calendar` | committed `data/market/calendar.csv`, each row with its source link | no |
| What changed | Inputs that moved, outputs that moved, triggers that got closer | `morning_book.what_changed` | two `build()` results compared | no |
| Morning note | One paragraph a committee member can read in 30 seconds | `ai_filings.morning_note` | only numbers `build()` printed | **yes, guarded** |

## Repairs found in the Locked Changed-Input run (do these first)

| Repair | Why | Function | Evidence |
|---|---|---|---|
| R1. One terminal assumption for NVDA | The look-through uses Project 1's NVDA value, whose terminal value has no RONIC term (`engine.py`), while the desk's NVDA uses g / RONIC. Cutting RONIC to 0.10 moved the desk's NVDA −10.9% and VTI's estimate −0.71 pp, of which NVDA contributed 0 | `integration.nvda_handoff` (add a RONIC-consistent terminal in the integration layer, P1's engine unchanged) or `stock_valuation.look_through(use_p1_for_nvda=False)` | A second Locked Changed-Input Record: prediction committed first, then the run |
| R2. NVDA's weight in VTI from data | `integration.NVDA_IN_VTI = 0.065` is labelled JUDGMENT; the first reversal trigger in the memo turns on it | `market_data.nvda_weight_in_vti` | Vanguard's VTI holdings file as of 2026-09-30, committed under `data/market/` with its link |

## Track record of the system (evidence for Question 2)

`track_record.replay("2023-11", "2026-09")`: for each month-end, using only prices to that month (P2's as-of
rule), run the constrained search and the mandate check, then hold the weights for the next 12 months.

| Output | Meaning |
|---|---|
| Share of months with a PASS mix | How often the mandate could be met at all |
| Months where holding the recommendation breached the 10% loss limit over the next 12 months | Whether PASS meant safe |
| Average one-way turnover between months | Whether the answer is stable enough to act on |
| Trigger fires per year | Whether the triggers are informative or noise |

Scope, stated in the memo: the replay covers Project 2's search and mandate. Project 1 and the desk cannot be
replayed point-in-time without each month's filings, so the replay tests the investment component only.

## Build order and status

| # | Item | Files | Status |
|---|---|---|---|
| 1 | Repairs R1 and R2, with a second Locked Changed-Input Record | `integration.py`, `market_data.py` | done: R2 (NVDA 6.36%, June N-PORT) and R1 (Locked record 2); decision unchanged |
| 2 | Morning Book data layer: FRED and EDGAR fetch + cache, as-of filter | `market_data.py` | built; R2 wired 2026-12-05: decision uses the 30 Jun N-PORT (filed before the as-of); judgment 6.5% until fetched |
| 3 | Morning Book panels and `build()` | `morning_book.py` | built |
| 4 | Morning Book tab, first tab in the app, as-of selector, "refresh" button for live data | `app.py` | built |
| 5 | Track record replay and its table in the memo | `track_record.py` | replay built; the memo table is the student's |
| 6 | 8-K reader and morning note, guarded, cached in `data/ai_cache/` | `ai_filings.py` | built and tested offline; live run pending (service down 2026-12-05) |

Not building: more stocks, more investor personas, streaming prices, a chatbot. They add surface, not evidence.

## Cold-run rules for every new piece

1. The app opens on committed, cached data at 2026-09-30. No new piece may need a network, a key or a
   live API to render (the README promises a stranger can run it).
2. Live data is a button, never the default. A failed fetch shows "not refreshed" and the cached view stays.
3. Standard library only for fetching (`urllib`), like `desk_data.py`; no new requirements.
4. Nothing published or filed after the selected as-of date is used, and a test checks it.

## Data sources

| Data | Endpoint | Key needed |
|---|---|---|
| T-bill, 10-year, 2s10s, IG spread | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=SERIES` | no |
| 8-K / 10-Q / 10-K list with item codes | `https://data.sec.gov/submissions/CIK##########.json` | `SEC_USER_AGENT` (already used by `desk_data.py`) |
| 8-K text | `https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}` | `SEC_USER_AGENT` |
| VTI holdings | Vanguard's VTI portfolio page, holdings download (saved by hand, committed with date and link) | no |
| FOMC, CPI, payrolls dates | federalreserve.gov FOMC calendar; bls.gov release calendar (entered by hand in `calendar.csv`) | no |
| Earnings dates | each company's investor-relations page (entered by hand, with link) | no |

## Build notes (2026-12-05)

- The trailing 12-month row on the trigger board measures the system's current portfolio (60 / 0 / 0 / 0 / 40):
  +9.69%. The memo's +8.30% is Project 2's 65 / 0 / 0 / 20 / 15.
- The T-bill break-even (3.66%) is compared with BIL's estimate, its past return (3.73%), the number M5 uses;
  the 3-month bill known on 2026-09-30 was 4.07%. M5's room on the current portfolio is 0.04 pp.
- The page never calls the model: the 8-K readings and the note come from `data/ai_cache/` or show "not run".
  Run them with a key: `python -c "import ai_filings, market_data as md; ..."` or the app's live run, once
  GenAI Studio answers.
- FRED rejected the browser-style header `desk_data` uses; `market_data` sends a plain client header.
- R2 source: Vanguard's site offers only the current creation basket (share counts, not weights) and no
  30 Sep download, so the holdings come from the fund's SEC Form NPORT-P for the period ending 2026-09-30
  (accession 0000036405-26-000663). NVDA 7.145%; AAPL 6.64%; MSFT 5.20%; Alphabet A + C 4.95%.
- **Point-in-time correction (2026-12-05, student decision).** That report was filed 2026-11-27, after the as-of
  date, so a committee on 2026-09-30 could not have read it. The decision uses the latest N-PORT filed on or before
  the as-of date, period 2026-06-30 (`market_data.DECISION_PERIOD`, found on EDGAR by `find_nport`); the September
  report is a cross-check only. `fetch_nport` refuses a decision file filed after the as-of date.
- The same filing lists "EXXONMOBIL HOLDI" (CUSIP 30233Q108, 0.92%) among VTI's holdings on 2026-09-30:
  evidence on the XOM exclusion, which rested on not knowing which entity traded at the as-of date. XOM was
  added to the desk on 2026-12-05 from the predecessor's filings (see `desk_data.SUCCESSORS`).

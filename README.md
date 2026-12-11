# Capstone: Integrated Financial Analysis System

[![cold run](https://github.com/Jesstran12/Capstone/actions/workflows/ci.yml/badge.svg)](https://github.com/Jesstran12/Capstone/actions/workflows/ci.yml)

**An AI-assisted stock desk that values VTI's largest holdings with Project 1's method and feeds the
results into Project 2's Riverbend mandate: one system, one committee decision.**

> **AI announcement.** I used Claude Code (Anthropic) to help me build this system: model Claude Fable 5.1 and 5.2 for Projects 1 and 2, and Claude Opus 5.5 for the capstone. Claude wrote most of the code and the tests. Inside the running system, Purdue GenAI Studio (llama3.3:70b) reads each company's 10-K and proposes valuation drivers (`ai_desk.propose_drivers`, the load-bearing call), writes investor memos and committee briefs, reads NVIDIA's 8-K filings (`ai_filings.read_8k`) and writes the Morning Book note. Code checks every output before it is used and makes every decision. I wrote all three Locked predictions before each run, chose to use only data filed by the as-of date, checked the AI's output against the filings and the page it came from, and made the decision. Google Gemini reviewed the AI-written tests as a second, independent check (validation record §6c). The analysis and the decision are mine. The full record is in `docs/validation-and-ai-use.md`.
>
> **Education, not investment advice.** This is a FIN 43900 course project on a hypothetical client, and nothing in it is a recommendation to buy or sell.

## The decision

| | |
|---|---|
| Intended user | The Riverbend Scholarship Reserve's investment committee (hypothetical $5m reserve, 4% payout), which also receives the fund's NVDA research |
| Question 1, the action | Hold the piloted Riverbend portfolio as submitted, or change it once valuations of VTI's largest holdings (NVIDIA first, from Project 1) replace their past returns in VTI's estimate |
| Question 2, the system | **Approve, revise, defer or reject** this system for decision use |
| As of | 2026-09-30: prices, filings and the risk-free rate (Project 1's NVDA model: 2026-09-23 price, filings to the Q2 FY2027 10-Q) |
| Recommendation | **Defer** the action (hold Project 2's 65 / 0 / 0 / 20 / 15) and the system, and ask the committee whether the 6.5% objective is still achievable: valued forward, no mix passes. See [docs/decision-memo.md](docs/decision-memo.md) |

## The stock desk (beyond the base requirement)

Project 1 valued one company with a full three-statement model. The desk applies the same method
(FCFF DCF, low / base / high cases, reverse DCF, implied return) to the 24 largest US companies it
could source, using only SEC XBRL facts filed by 2026-09-30, Nasdaq prices to 2026-09-30 and the
DGS10 rate the portfolio already holds. NVIDIA keeps Project 1's full model; the generic engine
gives $110.88 against Project 1's $110.85 at the DGS10 rate with the desk's terminal rule (repair R1); with Project
1's own terminal it was $120.43, an 8% gap. The gap is reported as a cross-check.

| Layer | File | What it does |
|---|---|---|
| Data | [`desk_data.py`](src/desk_data.py) | Point-in-time 10-K lines, diluted shares, daily prices and an MD&A excerpt for each stock, cached in `data/desk/` |
| Valuation | [`stock_valuation.py`](src/stock_valuation.py) | Generic FCFF DCF: margin, tax and SBC from the filings; reinvestment through each company's own sales-to-capital ratio; terminal reinvestment g / RONIC; CAPM beta against VTI |
| AI | [`ai_desk.py`](src/ai_desk.py) | Four guarded GenAI tasks (below); cached in `data/ai_cache/` so every call is auditable and reruns offline |
| Hand-off | `stock_valuation.look_through` | Every valued stock's history inside VTI is replaced by its implied return; the mandate search reruns |

| AI task | Function | What code checks before use | What code decides |
|---|---|---|---|
| **Valuation drivers from the MD&A (load-bearing)** | `ai_desk.propose_drivers` | growth and margin inside bounds tied to the filings; every quote verbatim in the MD&A; every number in the rationale present in the MD&A or the filed figures | the value, the cases, the implied return and the portfolio |
| Investor-panel memos (Buffett, Burry, Cathie Wood, from Labs 18–19) | `ai_desk.investor_memo` | the decision line equals code's decision; every number is one code printed | each persona's decision from the lab rules |
| Committee brief | `ai_desk.committee_brief` | every number is one code printed; length | nothing (description only) |
| Earnings-release triggers | `ai_triggers.extract_trigger_facts` | every number and quote in the release; units; Data Center ≤ total | whether each P1 reversal trigger fires |

A refused output leaves the code default in place and the app shows why it was refused.

**What the desk found.** On history-only drivers, every one of the 22 covered stocks (39.6% of VTI) is
worth less than its price in the base case. The live AI batch (Purdue GenAI Studio, `llama3.3:70b`, cached in
`data/ai_cache/`) proposed drivers for the first 21: 17 were admitted, 4 refused (GOOGL edited quote; WMT
quote; MA rounded a filed margin to "55"; COST proposed a 40% margin against filed 3.3%–3.8%). XOM, added
on 2026-12-05, was run on 2026-12-06 and admitted (growth 5% fading to 1%, margin 12%, inside its filed
11.6%–19.0%; its two quotes are forward-looking-statement boilerplate). With the 18 admitted drivers,
XOM (+6.4%), PG (+3.4%), UNH (+20.7%) and NFLX (+0.3%) offer a positive implied return; VTI's
estimate goes from 12.51% to −2.03% (base; −4.75% low, +0.38% high), and the mandate search holds
60 / 0 / 0 / 0 / 40, PASS, in every case, the same answer the NVDA hand-off alone gave. That answer keeps VXUS
on its past 10.75%; valued forward like VTI (`fund_forward.py`: 2.59% dividend yield + 3% growth = 5.59%), no
mix passes M5, and my call is to defer and ask the committee (`docs/decision-memo.md`).

## How the two components are joined

```mermaid
flowchart LR
    subgraph P1["Corporate: corporate"]
      F["10-K / 10-Q facts"] --> PF["Lab 10 three-statement engine"] --> D["FCFF DCF at the DGS10 rate, terminal g / RONIC<br/>low $71 / base $111 / high $168"]
    end
    subgraph H["Hand-off: integration.py"]
      D --> R["implied NVDA return<br/>ke + (value/price)^(1/5) − 1"]
      R --> V["VTI estimate with NVDA slice swapped<br/>VTI′ = VTI + w × (view − history)"]
    end
    subgraph P2["Investment: investment"]
      PR["prices.csv, 5 ETFs"] --> E["estimates"] --> V
      V --> S["constrained search + mandate M1–M7"] --> OUT["weights and verdict per case"]
      DG["DGS10 (FRED)"] --> X
    end
    D --> X["cross-component tests<br/>contradiction · shared risk-free rate"]
    OUT --> X
    AI["ai_triggers.py<br/>Purdue GenAI Studio"] --> T["P1 reversal triggers<br/>(decided by code)"]
```

**The material input:** Project 1's value per share for NVIDIA, by case and at the DGS10 risk-free rate, becomes an expected return
for the NVIDIA slice inside VTI. Project 2's search and mandate check then run on that estimate.

| Run | VTI estimate | BIL / IEF / LQD / VTI / VXUS | Return | Volatility | Verdict | NVDA look-through |
|---|---:|---|---:|---:|---|---:|
| History only (Project 2 as submitted) | 12.51% | 65 / 0 / 0 / 20 / 15 | 6.54% | 5.29% | PASS | 1.27% |
| P1 low case (−7.29% a year for NVDA) | 8.72% | 60 / 0 / 0 / 0 / 40 | 6.54% | 6.15% | PASS | 0.00% |
| P1 base case (−0.98%) | 9.12% | 60 / 0 / 0 / 0 / 40 | 6.54% | 6.15% | PASS | 0.00% |
| P1 high case (+5.54%) | 9.54% | 60 / 0 / 0 / 0 / 40 | 6.54% | 6.15% | PASS | 0.00% |

NVDA returned 52.26% a year over Project 2's 58-month window, so at its 6.36% weight in VTI (June N-PORT) it
supplied about 3.3 of VTI's 12.51 points. Any of Project 1's cases removes that, and the search moves all
equity from VTI to VXUS. At a 3% weight the answer is 60 / 0 / 0 / 15 / 25. The weight of NVDA inside
VTI is a judgment to verify against Vanguard's holdings file (see limitations).

## Beyond the base: the Morning Book

The base system answers "what should the committee do as of 2026-09-30?" The Morning Book answers the
question a committee asks every day after approving a system: **is anything wrong today, what is close to
wrong, and what changed?** Plan, build order and status: [docs/build-notes/morning-book-plan.md](docs/build-notes/morning-book-plan.md).

| Piece | File | Status |
|---|---|---|
| Repair R1: one terminal assumption for NVDA (the Locked run showed the look-through ignores RONIC for NVDA) | `integration.terminal_value_per_share`, `nvda_handoff(terminal=...)` | done, with a second Locked record: NVDA base $120.43 → $110.85; decision unchanged |
| Repair R2: NVDA's weight in VTI from Vanguard's holdings file, replacing the 6.5% judgment | `market_data.nvda_weight_in_vti` | done (NVDA **6.36%**; the judgment was 6.5%): the decision uses the latest N-PORT **filed by the as-of date** (period 30 Jun 2026) for NVDA's weight and every desk stock's VTI weight. The 30 Sep report (NVDA 7.15%) was filed 27 Nov 2026, after the as-of date, so it is a cross-check only |
| Rates (T-bill, 10-year, 2s10s, IG spread) and SEC filing lists with 8-K item codes, cached | [`market_data.py`](src/market_data.py) | built; caches in `data/market/` (fetched 2026-12-05) |
| Mandate room per rule, T-bill break-even, trigger board, new filings, calendar, what changed | [`morning_book.py`](src/morning_book.py), first tab of the app | built; `calendar.csv` has 21 events, each with a source link |
| Track record: the search and mandate replayed at every month-end, 2023-11 to 2026-09 | [`track_record.py`](src/track_record.py) | built: a passing mix in 24 of 35 months (69%); 0 loss-limit breaches in the 12 months with a full 12-month hold; mean one-way turnover 7.0%, largest 20.0% |
| 8-K reader and morning note (GenAI Studio, guarded, cached) | [`ai_filings.py`](src/ai_filings.py) | run live 2026-12-06: NVIDIA's three Item 5.02 8-Ks read and admitted (2026-11-12 Huang resigned, Kress interim CEO; 2026-11-23 Huang reinstated; 2026-07-02 an EVP retired). The CEO/CFO trigger **fired**. Morning notes admitted for 2026-09-30 and 2026-12-05; the 12-05 note passed the guard but misreads the page (see validation §5) |
| Acceptance tests, written before the code | [`tests/test_morning_book.py`](tests/test_morning_book.py) | 11 pass |

Run it: `python src/morning_book.py 2026-12-05 2026-09-30` (as-of, previous) or `python src/track_record.py`.
On 2026-12-05 the page lists NVIDIA's Item 5.02 8-Ks of 2026-11-12 and 2026-11-23 from EDGAR's index; what
they say waits for the guarded AI reading.

Same rule as the desk: **code collects every number; AI reads text; code decides.** The page opens on
committed data at the as-of date, so the cold run never depends on a live API; live data is a refresh button.

## What is reused from Projects 1 and 2

The capstone imports both projects' engines unchanged and reads their data instead of recalculating: Project 1's
NVDA valuation (`corporate/`) and Project 2's client, mandate, prices, estimates, search and trading cost
(`investment/`). Every reused part, its source file and where the capstone uses it is listed in
[docs/build-notes/reused-from-projects.md](docs/build-notes/reused-from-projects.md); the two stated changes to Project 1's inputs (rate
alignment and terminal reinvestment) are labelled there.

## AI analyst: suggestions, earnings and adding a stock

The app's last tab works like a chat. Code ranks stocks worth a look (highest forward implied return, not already
held) and the AI writes one guarded line on each. Click one, or type a ticker ("look at MU", "compare UNH and XOM"):
the system pulls the company's latest earnings release from SEC EDGAR itself (8-K Item 2.02, exhibit 99.1), the AI
reads the headline figures (each must match a sentence in the release), the desk values the stock, and the mandate
search builds the lowest-risk mix that holds it (5-10% per stock, counted as equity; no stock above 10%). The
current portfolio and the mix with the stock are compared rule by rule, with a guarded AI explanation. **Add**
makes the new mix the current portfolio (`data/portfolio/current.json`, with undo and reset); nothing changes
until you press it. On the decision's forward basis, the best mix holding UNH (implied return 20.7% with its
admitted AI drivers) is BIL 35 / VXUS 55 / UNH 10 at 6.45%, still just under the 6.5% objective.

## Event lab: a market event through WACC, the pro-forma and the portfolio

At the top of the What-If Lab tab, ask in plain words ("what if the Fed raises rates by 1%?", "what does a
recession do to NVIDIA?") or pick a preset. The AI turns the question into model inputs (risk-free rate, equity
risk premium, cost of debt, growth, margin, opex, tax, NVIDIA's FY2027 revenue); code refuses any value outside
stated limits and shows them as an editable table. Code then runs NVIDIA through Project 1's engine (WACC
component by component and the five pro-forma years; the engine is not edited), every desk stock through the
desk, and Riverbend's held mix through the mandate (BIL reprices with the rate). The AI can explain the result
and quote NVIDIA's MD&A on its exposure, both guarded. When GenAI Studio does not answer, code matches the
question to a preset. A rate rise of 100bp lifts NVIDIA's WACC from 12.24% to 13.24% and lowers its value 9.5%;
a recession (preset) lowers it 39% and Riverbend's return from 2.85% to 2.27%, while the rate rise lifts Riverbend to 3.41% because BIL earns the higher rate (`src/event_lab.py`).

## Projection: five years ahead

The Projection tab takes the current portfolio and shows its cumulative return over a fixed five years: base (the
estimated return compounded) and low / high (5th and 95th percentile from the portfolio's volatility), gross and
net of costs (expense ratios plus yearly rebalancing at 0.10%), the reserve in dollars after the 4% payout each
year against the 6.5% objective path, and each holding's own projected return. Both bases are shown: forward (the
decision's) and history (Project 2's). No leverage cap, volatility targeting or signal lag is applied: the
portfolio is long-only, fully invested and rebalanced once a year (`src/projection.py`).


## Evaluate a stock that is not on the desk

**Worked example: MU (Micron).** Its data is committed (`data/desk/*/MU.*`) so the example runs offline, but MU is
not in `data/desk/added.json`, so it is a what-if, not part of the basket or the decision: price $1,065.11, value
$39.46 / $53.98 / $71.52 (low / base / high), implied return −31.3% a year, 1.80% of VTI; adding it would move
VTI's estimate from −2.03% to −3.90% and leave the portfolio at 60 / 0 / 0 / 0 / 40. Run
`python src/new_stock.py MU`, or press "Try the example" in the app.


An analyst can run any US-listed SEC registrant through the desk's pipeline without editing code: in the app,
**Stock desk → Evaluate another stock**, or `python src/new_stock.py MU` (add `--ai` for its AI calls, `--add` to
put it on the desk, `--remove` to take it off). The same steps as the 25 desk stocks: 10-K facts filed by
2026-09-30, the latest 10-K's MD&A and prices to 2026-09-30; the same valuation engine; the same guarded,
cached AI calls; its weight in VTI from VTI's N-PORT, matched by company name; and a what-if showing VTI's
estimate and the portfolio with and without it. Banks and insurers are flagged by SEC industry code. A stock
stays a what-if until it is added; added tickers live in `data/desk/added.json` (data, not code), and adding
one changes the system's numbers, so commit it on purpose. Fetching needs internet and `SEC_USER_AGENT`.
Example (2026-12-06): Micron (MU, 1.80% of VTI) is valued at $53.98 against $1,065.11 on history-only drivers;
adding it would move the base-case VTI estimate from −2.03% to −3.90%, and the portfolio stays 60 / 0 / 0 / 0 / 40, PASS.

## Run it

Python 3.12 or later (tested on 3.15.2, macOS). No credentials are needed except for the optional live AI call.

Check the version first: `python3 --version` must print 3.12 or later. A Mac's built-in Python is 3.9, which
cannot install `streamlit==1.67.0`; if you see 3.9, install a current Python from python.org (or Homebrew) and
create the environment with it, for example `python3.12 -m venv .venv`.

```
git clone https://github.com/Jesstran12/Capstone.git
cd Capstone
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/integration.py
python -m pytest -q tests
streamlit run app.py
```

On Windows, activate with `.venv\Scripts\activate`. The result is already committed, so you can read it without running anything: [`output/integration-run.txt`](output/integration-run.txt) (`python scripts/make_output.py` rewrites it, and a test fails if it is stale). `python src/integration.py` is the one command: the NVDA
hand-off, both cross-component tests, the stock desk and its look-through. The tests cover the hand-off,
the cross-component tests, the AI guards and the app rendering. The app opens at http://localhost:8501.
(Commands are kept free of trailing `#` comments: an interactive zsh passes them to the command as arguments.)

Optional, for live AI calls: export `GENAI_API_KEY` from Purdue GenAI Studio (see `.env.example`), then
`python src/ai_desk.py` runs every AI task for every stock and caches the answers in `data/ai_cache/`. Without
a key the system runs on cached answers and code defaults; the app's What-if lab tab lets an investor change the assumptions and build a mix; its AI analyst tab (below) keeps the
manual protocol (it shows the exact prompt, you paste the model's answer, the same guard checks it).
Refreshing the desk's data needs `SEC_USER_AGENT` (`python src/desk_data.py`); the committed cache is enough to run.

Each project still runs on its own from its folder (`corporate/README.md`,
`investment/README.md`); their test suites pass unchanged (17 and 37 tests).

## Repository map

```
Capstone/
├── app.py                 Streamlit app (streamlit run app.py)
├── src/                   the capstone's own code: integration layer, stock desk, Morning Book, AI, what-if
├── corporate/             Project 1, the files the capstone uses: NVIDIA pro-forma and FCFF DCF (unchanged)
├── investment/            Project 2, the files the capstone uses: Riverbend mandate and search (repairs listed below)
├── archive/               the rest of Projects 1 and 2 (labs, reports, old apps), kept for the record
├── data/                  committed point-in-time caches: desk facts and prices, market data, AI answers
├── docs/                  what graders open: decision memo, validation and AI use, research evolution, launch post,
│                          manifest (transcripts go here too); the third Locked record's two committed files
│   ├── videos/            the three video scripts and the timestamp index
│   ├── evidence/          data cards; the second-AI review of the tests
│   └── build-notes/       Morning Book plan; what was reused from Projects 1 and 2
├── output/                the visible executed output, integration-run.txt
├── scripts/               make_output.py and the batch runners for the live AI calls
├── tests/                 capstone tests (corporate/ and investment/ keep their own)
├── requirements.txt       pinned packages
└── .env.example           optional keys: GenAI Studio, SEC contact
```

| Path | What it is |
|---|---|
| [`src/integration.py`](src/integration.py) | **The integration layer.** `nvda_handoff`, `vti_with_nvda_view`, `run_integrated`, `contradiction_test`, `shared_rate_test` |
| [`src/ai_triggers.py`](src/ai_triggers.py) | **Release-trigger reader (AI).** `extract_trigger_facts` (the GenAI Studio call), `guard` (the output check), `evaluate_triggers` (code decides), `run_manual` (fallback protocol) |
| [`src/desk_data.py`](src/desk_data.py), [`src/stock_valuation.py`](src/stock_valuation.py), [`src/ai_desk.py`](src/ai_desk.py) | **The stock desk:** data, FCFF DCF and bank excess-return valuation, look-through, the AI tasks and their guards. **The load-bearing AI component** is `ai_desk.propose_drivers`, checked by `ai_desk.guard_drivers` and `stock_valuation.check_drivers` |
| [`src/new_stock.py`](src/new_stock.py) | **Evaluate any stock:** fetch, value, AI and what-if for a ticker not on the desk; `add`/`remove` keep the list in `data/desk/added.json` |
| [`src/market_data.py`](src/market_data.py), [`src/morning_book.py`](src/morning_book.py), [`src/track_record.py`](src/track_record.py), [`src/ai_filings.py`](src/ai_filings.py) | **Morning Book:** rates and filings, the daily page, the replayed track record, the 8-K reader. Plan: [`docs/build-notes/morning-book-plan.md`](docs/build-notes/morning-book-plan.md) |
| [`src/scenario.py`](src/scenario.py), [`src/fund_forward.py`](src/fund_forward.py), [`src/portfolio_tools.py`](src/portfolio_tools.py) | **Analyst tools:** what-if engine and implied risk premium, forward fund returns, pass probability and trade ticket |
| [`app.py`](app.py) | Tabs in story order: 1 Decision, 2 Integrated analysis, 3 Stock desk, 4 AI analyst, 5 What-if lab & event lab, 6 Projection, 7 Morning Book; a "Start here" box opens the page |
| [`src/event_lab.py`](src/event_lab.py) | **Event lab:** `interpret` (AI, code fallback), `check` (limits), `nvda` (P1 engine: WACC and pro-forma), `portfolio`, `exposure`, `explain` (guarded) |
| [`src/ai_analyst.py`](src/ai_analyst.py) | **AI analyst:** `candidates` + `suggestion_reason`, `earnings_release` (pulls the latest EX-99.1 from EDGAR) + `read_earnings` (guarded), `compare` (stock as a holding, mandate + single-stock cap), `explain`, `adopt` / `undo` |
| [`data/desk/`](data/desk/), [`data/market/`](data/market/), [`data/ai_cache/`](data/ai_cache/) | Cached facts, prices and MD&A excerpts; FRED, EDGAR, VTI holdings, ETF closes and the calendar; every AI call's prompt and raw output |

## What was reused, repaired and added

| | |
|---|---|
| Reused unchanged | P1 `engine.py`, `analysis.py`, `nvda_proforma.py` and source files; P2 `process.py`, `client_mandate.py`, `portfolio.py` and data |
| Repaired | P2's SEC contact moved out of the code into the `SEC_USER_AGENT` environment variable; one top-level environment instead of two conflicting `requirements.txt` files; P2's file paths passed explicitly so it runs from the repository root; P2's placebo (`signal_rule.placebo`) now shuffles only months known by the as-of date, as Project 2's feedback found (69.4% → 71.0% of shuffles do as well; the signal stays rejected); P2's app, report and records put in my own voice (2026-12-10) |
| Generalised | P1's valuation method to every stock in the desk; P1's comps-era SEC extraction and P2's Labs 18–19 SEC fetcher into one point-in-time fetcher; the Labs 18–19 investor skills into guarded GenAI calls; Lab 18's number-flagging into the guard for every AI output |
| Added | The hand-off, two cross-component tests, the stock desk, the AI layer and its guards, the combined app, the capstone tests and documents |
| Planned (beyond the base) | The calendar entries ([plan](docs/build-notes/morning-book-plan.md)). The live 8-K readings and morning notes ran on 2026-12-06 |

## Data sources and as-of boundary

| Input | Source | As of |
|---|---|---|
| NVIDIA financials | Forms 10-K FY2024–26, 10-Q Q1–Q2 FY2027 (SEC EDGAR), in `corporate/src/` | filed to 2026-08-26 |
| NVDA daily closes (split-adjusted) | Nasdaq historical, cached in `corporate/src/beta_prices/` | to 2026-09-23 |
| ETF monthly Adj Close | Yahoo Finance, `investment/prices.csv` (copied by hand; checked against Nasdaq by `tests/test_data_checks.py`) | to 2026-09-30 |
| VTI and VXUS daily closes | Nasdaq historical, `data/market/etf_close_*.json` (price returns for the forward dividend yield) | to 2026-09-30 |
| 10-year Treasury yield | FRED DGS10, `investment/data/dgs10.csv`, one-day publication lag | value known at 2026-09-30 = 5.26% (2026-09-29) |
| VTI holdings (NVDA's weight and each desk stock's) | SEC Form NPORT-P, Vanguard Total Stock Market Index Fund, the latest report filed on or before the as-of date (period 2026-06-30), `data/market/vti_holdings_2026-06-30.csv` (accession 0000036405-26-000480, filed 2026-08-28; NVDA 6.36%). The 2026-09-30 report, filed 2026-11-27, is a cross-check only | holdings at 2026-06-30, filed before 2026-09-30 |
| Desk: 10-K lines and diluted shares, 24 companies | SEC XBRL companyfacts, `data/desk/facts/` (only facts filed by the as-of date) | filed to 2026-09-30 |
| Desk: MD&A excerpts | latest 10-K filed by the as-of date, SEC EDGAR, `data/desk/mdna/` | filed to 2026-09-30 |
| Desk: daily closes | Nasdaq historical (split-adjusted, not dividend-adjusted), `data/desk/prices/` | to 2026-09-30 |
| Earnings releases for the AI component | NVIDIA investor relations (supplied by the user at run time) | each release |

Full cards, with units, exclusions and the check of each input against a second source: [`docs/evidence/data-cards.md`](docs/evidence/data-cards.md).

Licensing: SEC and FRED data are public; Yahoo Finance and Nasdaq data are used for personal,
educational purposes under their terms. No personal data, keys or `.env` are committed.

## Known limitations

- **The AI drivers are thin.** The guard admitted proposals for 18 of the 22 desk stocks, but 12 of the 18 cite
  quotes that never discuss the margin they propose, and nine companies share one of three growth paths. The
  portfolio answer is the same with or without them (base-case VTI −2.03% with, −2.24% without).
- **Coverage.** Banks (JPM, BAC) are not valued by an FCFF DCF; Visa has no total share count in XBRL;
  ExxonMobil is valued from its predecessor registrant's filings (Exxon Mobil Corp, CIK 34088: FY2025 10-K
  filed 2026-02-18) with shares from the jointly filed Q2 2026 10-Q, basic weighted average because it files
  no diluted count; ExxonMobil Holdings Corp became successor issuer on 2026-07-01 (8-K12B).
- **VTI weights are three months old.** They come from VTI's 30 Jun 2026 N-PORT, the latest filed by the as-of date;
  NVDA is 6.36% there and 7.15% in the 30 Sep report. A desk stock the file lacks falls back to market caps
  (float adjustment ignored).
- **VXUS's forward return rests on a judged growth rate.** Valued like VTI, it is a 2.59% trailing dividend yield
  plus 3% growth = 5.59%; at that rate no mix passes M5, and one passes only near 5.4% growth. The derived yield
  has not been compared with Vanguard's published figure ([data cards](docs/evidence/data-cards.md) §2).
- **Prices are not dividend-adjusted** in the desk (the portfolio's ETF prices are); for these companies the
  yield is small next to the gaps found.

- **NVDA's weight in VTI is held constant** over 2021–2026. It was smaller early in the window, so the
  swap overstates NVDA's historical contribution and the size of the move to VXUS.
- **The implied-return conversion is a convention**, not a forecast: the price is assumed to converge to
  the case value over five years while the holder earns the cost of equity.
- **Project 1's value is struck at 25 Jan 2026**, the pro-forma opening date, against a September price.
- **Project 2's answer was already unstable** (the VTI/VXUS split moves 12.5 points on a finer grid);
  the hand-off moves exactly that split, so the result says "less US equity", not "exactly 40% VXUS".
- **Project 1 as submitted uses a 5.00% risk-free convention**; the portfolio's DGS10 data says 5.26%. The
  capstone reruns every Project 1 case at 5.26% (each cost of equity +26 bp), so the system uses one rate;
  Project 1's own engine and record are unchanged, and the shared-rate test still reports the as-submitted gap.
- **The AI component reads; it does not decide.** If the guard refuses an extraction, the trigger is
  "not known" until a person reads the release.

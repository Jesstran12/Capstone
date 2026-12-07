# Video scripts: Capstone

Drafts written by AI from the repository; rewrite them in your own words before recording. Speaking
rate assumed: about 140 words a minute. Each script stays under its limit with a margin, because
graders stop at the limit. Face on camera in every video; YouTube Unlisted or Public; transcripts on.

**Every video opens with the same two statements** (say them in your own words):

> "I used Claude Code, from Anthropic, to write most of this system's code and tests and to draft the
> documents. Inside the system, Purdue GenAI Studio reads company filings and earnings releases, and my
> code checks everything it returns before it's used. The analysis and the decision are mine.
> This is education, not investment advice: a course project on a hypothetical client."

Placeholders in _italics with brackets_ are yours to fill after the Locked Changed-Input run and the live AI batch.

---

## Video 1: How I built it with AI (limit 6:00, target 5:30)

**Shows:** you on camera, the commit history, two files, one AI output you challenged.

| Time | On screen | Script |
|---|---|---|
| 0:00 | Camera | The two statements. |
| 0:20 | README top | "My capstone joins two projects. Project 1 valued NVIDIA with a full three-statement model. Project 2 managed a hypothetical scholarship reserve against a written mandate. Neither knew the other existed." |
| 0:45 | `git log` | "I started by having Claude read both projects and list what the capstone required that was missing. The honest answer was: almost everything about integration. No input passed between them, and nothing inside the system called an AI model." |
| 1:15 | `integration.py`, `nvda_handoff` | "The first link was small. My NVIDIA value becomes an expected return for NVIDIA inside VTI. That alone changed the portfolio: NVIDIA's 52% a year had been supplying about 3.3 of VTI's 12.5 points of estimated return." |
| 1:50 | Camera | "That made me ask whether NVIDIA was special. So I asked for something bigger: an AI-assisted desk that values VTI's largest holdings with my Project 1 method. I chose the universe and the rule that AI never decides anything; code does." |
| 2:20 | `desk_data.py` | "Working with AI here meant checking it constantly. Three times its first answer was wrong." |
| 2:35 | Validation doc, AI-use rows | "First, the valuation engine said Amazon was worth twelve dollars. It had treated 2025's AI capital spending as permanent. I pushed back, and we rebuilt reinvestment to follow growth. Amazon moved to about forty-six." |
| 3:05 | Same | "Second, share counts. Mastercard came out as a 68-billion-dollar company because SEC data splits share classes. We switched to diluted shares, the basis I used in Project 1." |
| 3:30 | Same | "Third, ExxonMobil. The SEC's ticker list now points XOM to a new holding company with no 10-K before my as-of date. The easy fix was to quietly use the old company. I rejected that, because I couldn't prove which one was trading on September 30. Later, VTI's own SEC holdings report for September 30 showed it held the new holding company, and that company's filings showed it took over from the old one in July. With that evidence I added XOM back, valued from the old company's 10-K." |
| 4:05 | `ai_desk.py`, `guard_drivers` | "Inside the system, the AI's job is to read each 10-K's management discussion and propose growth and margins. Its quotes must appear word for word in the filing, and any number it writes must come from the filing, or the proposal is refused." |
| 4:35 | App, AI driver status | "The 5 December morning note passed with only printed numbers while missing the fired CEO trigger and M5. The guard admitted it. Every number in the note appears on the printed page, and it has no buy/sell wording. The guard checks numbers, not conclusions. I found the errors by reading the note line by line against the page it was written from. Reject the note: it isn't shown to the committee. The code check that would have caught it: require the note to name every fired trigger and the rule with the least room. A code check added on 6 December now refuses it." |
| 5:10 | Camera | "What I learned: AI made this possible in the time I had, but every useful result came from refusing to accept an output until I could check it." |

**Timestamp index (for the manifest):** statements 0:00 · problem 0:20 · first integration 1:15 · desk decision 1:50 · AI outputs challenged 2:35–4:05 · in-system AI and guard 4:05 · documented correction 4:35 · reflection 5:10.

---

## Video 2: Technical overview (limit 10:00, target 9:15)

**Shows:** the code, the data flow, the tests, the Locked record. Explain the decision code yourself.

| Time | On screen | Script |
|---|---|---|
| 0:00 | Camera | The two statements. |
| 0:20 | README Mermaid diagram | "The architecture has three layers. The corporate component is Project 1's NVIDIA engine, unchanged. The investment component is Project 2's mandate engine, unchanged. Between them is my integration layer and the stock desk." |
| 1:00 | Terminal: clone, `pip install -r requirements.txt`, `python integration.py` | "A stranger runs it with three commands. `integration.py` is the one command that prints every decision number." |
| 1:40 | `desk_data.py` | "Data. For each company, SEC XBRL facts from 10-Ks, only those filed by September 30, 2026; diluted shares; Nasdaq daily prices; and the MD&A text. Everything is cached, so the app runs offline." |
| 2:20 | `stock_valuation.py`, `value` | "The valuation. Free cash flow to the firm: revenue times margin after tax, minus stock compensation, minus the capital needed to grow, which is the revenue added divided by the company's own sales-to-capital ratio. The terminal year reinvests growth over return on new capital, 20%. WACC uses CAPM with a beta against VTI, and the risk-free rate is the 10-year Treasury the portfolio already holds, 5.26%." |
| 3:30 | `evaluate`, `look_through` | "Each stock gets low, base and high cases and an implied return: the cost of equity plus the price converging to value over five years. `look_through` swaps each stock's past return inside VTI for that implied return, weighted by its share of VTI, and reruns Project 2's constrained search." |
| 4:20 | `ai_desk.py`, `propose_drivers` | "The load-bearing AI call. GenAI Studio reads the MD&A and proposes five growth rates and a margin. `check_drivers` enforces bounds tied to the filings; `guard_drivers` checks every quote is verbatim and every number is sourced. Only an admitted proposal replaces the default, and every call is cached with its prompt and raw output." |
| 5:15 | `persona_checks`, `investor_memo` | "The investor memos from Labs 18 and 19. Code computes Buffett's, Burry's and Cathie Wood's checks and decisions. On NVIDIA it reproduces my lab memos exactly. The model writes prose only; if it changes the decision or writes a number code didn't print, the memo is refused." |
| 6:00 | `integration.py`, `contradiction_test`, `shared_rate_test` | "Two cross-component tests. The contradiction: Project 1 says don't buy NVIDIA; Project 2 holds 1.27% of the reserve in it through VTI. The shared input: Project 1 uses a 5% risk-free rate, the portfolio's data says 5.26%. That test failed, at 26 basis points. I fixed it in the integration layer: every Project 1 case is rerun at 5.26%, so the system uses one rate, and the test still reports what Project 1 used as submitted." |
| 6:50 | `python -m pytest -q tests` | "Validation. 32 capstone tests, plus Project 1's 17 and Project 2's 37, run on every push in GitHub Actions. They include a valuation worked by hand to nine decimals, the NVIDIA cross-check, point-in-time checks, and tests that feed the guards invented quotes and numbers." |
| 7:40 | `docs/validation-and-ai-use.md` §4 | "The Locked Changed-Input Record. Lowering RONIC from 0.20 to 0.10: NVIDIA's desk value fell 10.9%, from $53.53 to $47.68. VTI's estimate fell 0.71 pp in the base case. The direction, the size and the decision matched my prediction. The reason I gave for VTI's move did not. Repair R1: value fell as predicted (−8%) and the decision held; VTI moved 0.09 points, not drastically, because NVIDIA is only 6.36% of VTI. Price was never tested: R1 changes an assumption, not the market." |
| 8:40 | Camera | "The main failure mode: the desk's drivers are history-only until AI proposals are admitted, so growth companies look expensive by construction. That's why the system is rated revise, not approve." |

**Timestamp index:** statements 0:00 · architecture 0:20 · reproduce 1:00 · data 1:40 · valuation logic 2:20 · hand-off 3:30 · AI call and guard 4:20 · memos 5:15 · cross-component tests 6:00 · tests 6:50 · Locked record 7:40 · failure mode 8:40.

---

## Video 3: Committee presentation (limit 8:00, target 7:20)

**Opens with the system running live.** Before recording: `streamlit run app.py`, the browser on the Decision tab.

| Time | On screen | Script |
|---|---|---|
| 0:00 | App running live, Decision tab | The two statements, over the running app. |
| 0:20 | Decision tab | "I'm asking the committee for two decisions: what to do with the Riverbend portfolio, and whether this system is fit to support that decision." |
| 0:40 | Decision tab | "Adopt the system's answer as a pilot, BIL 60 / IEF 0 / LQD 0 / VTI 0 / VXUS 40. No direct NVIDIA position. It passes M5 by 0.04 points. The system: revise. The system works: it runs from a fresh clone, reproduces both projects' known answers, and its checks and Locked runs caught three real problems. It is not yet ready to approve, for three reasons. First, the guards check facts, not judgment. Second, the earnings-release triggers are still 'not known.' Third, the recommended mix passes M5 by 0.04 points." |
| 1:30 | Stock desk tab, the table | "Here is why. The desk values the 22 largest US companies it can source, about 40% of VTI, on their own filed history. Every one is worth less than its price in the base case. Only ExxonMobil, Johnson & Johnson, UnitedHealth, Procter & Gamble and Home Depot still offer a positive expected return." |
| 2:20 | Stock desk, look-through table | "Feeding those valuations into the portfolio drops VTI's estimated return from 12.51% to about minus 2%. The mandate search then holds 60% Treasury bills and 40% international stocks, and it still passes all seven rules." |
| 3:00 | Stock desk, select NVDA; memos | "NVIDIA, for example: my full Project 1 model, at the same Treasury rate as the portfolio, says $111 against a $225 price, and the desk's generic engine agrees to within a few cents. The investor panel splits: Buffett would own the business, Burry would pass because profit has outrun cash." |
| 3:45 | Cross-component tab | "Two things the system caught. The reserve already holds NVIDIA, the stock the analysis says not to buy. And my two projects used different risk-free rates, 5.00% and 5.26%. I fixed that: the system now values NVIDIA at the same rate as everything else, which moves it from $124 to $120 and doesn't change the call." |
| 4:30 | Camera | "What the system cannot establish. That international stocks will beat US stocks: VXUS's past is still taken as its future. Each company's future beyond its filings, until the AI proposals are admitted. Banks and Visa aren't valued." |
| 5:20 | Memo triggers table | "What would reverse this. If admitted AI drivers lift VTI's estimate back to 10.5%, VTI re-enters the portfolio; at 12.5%, the original weights return. If the portfolio loses more than 10% over twelve months, we stop and move to bills." |
| 6:10 | Validation doc, Locked record | "My Locked Changed-Input test: value fell as predicted (−8%) and the decision held; VTI moved 0.09 points, not drastically, because NVIDIA is only 6.36% of VTI." |
| 6:40 | Camera | "My ask: adopt the system's answer as a pilot, BIL 60 / VXUS 40, with its conditions; the system: revise; and answer the open question on the loss limit: is 10% a line never crossed, or a one-in-twenty-year loss? Thank you." |

**Timestamp index:** live system 0:00 · decision 0:40 · evidence 1:30 · hand-off result 2:20 · example stock 3:00 · cross-component findings 3:45 · limits 4:30 · reversal triggers 5:20 · Locked record 6:10 · committee ask 6:40.

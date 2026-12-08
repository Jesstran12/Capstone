# Video scripts: Capstone

Written with Claude Code from the repository and the student's own decisions (memo Parts 1–2, the §5 challenge,
the two Locked records). Every number was checked against `python src/integration.py` on 2026-12-06. Speaking rate
assumed: about 140 words a minute; each script stays under its limit with a margin, because graders stop at the
limit. Face on camera in every video; YouTube Unlisted or Public; transcripts on.

**Every video opens with the same two statements, in your own words.** For example:

> "I used Claude Code, from Anthropic, to write most of this system's code and tests and to draft the
> documents. Inside the system, Purdue GenAI Studio reads company filings and writes memos and notes, and my
> code checks everything it returns before it's used. The analysis and the decision are mine.
> This is education, not investment advice: a course project on a hypothetical client."

Before recording: `streamlit run app.py` in one terminal, the repository open in an editor, the GitHub commit
history open in a browser tab.

---

## Video 1: How I built it with AI (limit 6:00, target about 5:30)

**Shows:** you on camera, the commit history, code, and AI outputs you challenged.

| Time | On screen | Script |
|---|---|---|
| 0:00 | Camera | The two statements. |
| 0:20 | README top | "My capstone joins two projects. Project 1 valued NVIDIA with a full three-statement model. Project 2 managed a hypothetical scholarship reserve, Riverbend, against a written mandate with seven rules. They had never talked to each other." |
| 0:45 | GitHub commit history | "I worked with Claude Code, an AI coding agent. I gave it both projects and the capstone requirements and asked what was missing. The honest answer was almost everything about integration: no input passed between the projects, and nothing inside the system called an AI model." |
| 1:15 | `integration.py`, `nvda_handoff` | "The first link was small. My NVIDIA value becomes an expected return for NVIDIA inside VTI, the fund the reserve holds. That alone changed the portfolio: NVIDIA's 52% a year had been supplying about 3.3 of VTI's 12.5 points of estimated return." |
| 1:45 | Camera | "So I asked: is NVIDIA special? I decided to build a stock desk that values VTI's largest holdings with my Project 1 method. I set one rule: AI can read and propose, but code decides." |
| 2:10 | `docs/validation-and-ai-use.md`, AI-use rows | "Working with AI meant checking it constantly. Its first valuation engine said Amazon was worth twelve dollars, because it treated 2025's AI spending as permanent. I pushed back, and reinvestment now follows growth. Its first share counts made Mastercard a 68-billion-dollar company; we switched to diluted shares, as in Project 1. And when the SEC's ticker list pointed ExxonMobil to a new holding company, I refused the easy substitution until VTI's own holdings report and the company's filings proved which entity was trading on September 30." |
| 3:05 | Cold-run record, §8 | "AI also made mistakes I only found by running the system the way a stranger would. A fresh clone silently admitted zero AI answers instead of seventeen, because the default model name didn't match the cache. The fix is one line, and a test now guards it." |
| 3:35 | `ai_desk.py`, `guard_drivers` | "Inside the system, GenAI Studio reads each company's 10-K and proposes growth and margins. Its quotes must appear word for word in the filing, and every number must come from the filing, or the proposal is refused. In the live batch the guard refused Costco's 40% margin against a filed 3.3 to 3.8%, and a Burry memo with a number nobody had printed." |
| 4:10 | Morning Book tab; `data/ai_cache/note-bd023c74…json` | "My documented case is one the guard did not catch. The 5 December morning note passed with only printed numbers while missing the fired CEO trigger and M5. It called M3 close to wrong, though M3 has 56 points of room. I found it by reading the note line by line against the page. I rejected the note, and a code check now refuses any note that skips a fired trigger or the rule with the least room." |
| 4:55 | App, 4 · AI analyst | "My professor asked for AI that does the work itself, not a file I upload. So the AI analyst suggests stocks worth a look as of any date, pulls each company's latest earnings release from SEC EDGAR on its own, reads it, and compares the portfolio with and without the stock. The same guard applies, and the portfolio changes only when I press Add." |
| 5:20 | Camera | "What I learned: AI let me build far more than I could alone, but every result I trust came from refusing an output until I could check it myself. The guard checks numbers, not conclusions. That part stayed my job." |

**Timestamp index (for the manifest):** statements 0:00 · problem 0:20 · working with the agent 0:45 · first integration 1:15 · desk decision 1:45 · AI outputs challenged 2:10 · cold-run bug 3:05 · in-system AI and guard 3:35 · documented challenge 4:10 · AI analyst 4:55 · reflection 5:20.

---

## Video 2: Technical overview (limit 10:00, target about 9:35)

**Shows:** the code, the data flow, the tests, the Locked records. Explain the decision code yourself.

| Time | On screen | Script |
|---|---|---|
| 0:00 | Camera | The two statements. |
| 0:20 | README Mermaid diagram | "Three layers, one folder each: `corporate` is Project 1's NVIDIA engine, unchanged. `investment` is Project 2's mandate engine, unchanged. `src` holds my integration layer, the stock desk, the Morning Book and the analyst tools." |
| 0:50 | Terminal: clone, venv, `pip install -r requirements.txt`, `python src/integration.py` | "A stranger runs it with the README's commands; a cold run from a fresh clone takes about 50 seconds. `integration.py` is the one command that prints every decision number. Everything is cached, so it runs offline and point-in-time: nothing filed or priced after September 30, 2026." |
| 1:30 | `integration.py`: `nvda_handoff`, `shared_rate_test` | "The material input is NVIDIA's value, turned into an implied return: the cost of equity plus the price converging to value over five years. Two repairs make it consistent with the rest of the system. The risk-free rate is the 10-year Treasury the portfolio holds, 5.26%, not Project 1's 5% convention. And the terminal value uses the desk's reinvestment rule, growth over return on new capital at 20%. The base value is now $110.85 against a $225.51 price." |
| 2:30 | `market_data.py`, `NPORT_FILINGS` | "NVIDIA's weight inside VTI comes from data, not judgment: Vanguard's N-PORT filing for June 30, the latest filed by the as-of date, puts it at 6.36%. The September report was filed after the as-of date, so it's only a cross-check." |
| 3:00 | `stock_valuation.py`: `value`, `evaluate`, `look_through` | "The desk values 22 of VTI's largest companies, about 40% of the fund. Free cash flow to the firm: revenue times margin after tax, minus stock compensation, minus the capital needed to grow, set by each company's own sales-to-capital ratio. Beta against VTI, CAPM, low, base and high cases, a reverse DCF. `look_through` swaps each stock's past return inside VTI for its implied return, weighted by its VTI weight, and reruns Project 2's constrained search." |
| 4:00 | `ai_desk.py`: `propose_drivers`, `guard_drivers`, `persona_checks` | "The load-bearing AI call: GenAI Studio reads the 10-K's MD&A and proposes five growth rates and a margin. Code checks bounds tied to the filings, verbatim quotes and sourced numbers; only an admitted proposal replaces the default. 18 of 22 are admitted. The investor memos reuse Labs 18 and 19: code computes Buffett's, Burry's and Cathie Wood's checks and decisions, and the model writes prose only." |
| 4:55 | `morning_book.py`, `ai_filings.py`; app Morning Book tab | "The Morning Book answers: is anything wrong today, what's close, what changed. Code reads FRED rates and SEC filing lists with their 8-K item codes; AI reads the text of flagged filings, guarded. NVIDIA's November 8-Ks fired the CEO trigger: Jensen Huang resigned on the 12th and was reinstated on the 23rd. Code decides that a top officer changed; the model only says what the filing says." |
| 5:45 | `ai_analyst.py`: `earnings_release`, `read_earnings`, `compare`, `adopt` | "The AI analyst ranks stocks by implied return at any as-of date, pulls the latest earnings release from EDGAR, the 8-K Item 2.02 exhibit, and the model reads its headline figures; each must match a sentence in the release. Code then searches the mandate with the stock as a holding, capped at 10% of the reserve, and Add writes the new portfolio, with undo." |
| 6:20 | `event_lab.py`: `interpret`, `nvda`, `portfolio` | "The event lab takes a question like 'what if the Fed raises rates 1%?'. The model turns it into inputs, code refuses anything outside stated limits, and Project 1's engine shows NVIDIA's WACC component by component and its five pro-forma years. A 100 basis-point rise lifts NVIDIA's WACC from 12.24 to 13.24% and cuts its value 9.5%, yet Riverbend's return rises, because BIL earns the higher rate. `projection.py` then carries the portfolio forward up to 30 years, net of costs and the 4% payout." |
| 7:05 | `python -m pytest -q tests` | "Validation. 86 capstone tests, plus Project 1's 17 and Project 2's 37, run on every push. They include a valuation worked by hand, point-in-time checks, cross-component tests, and guards fed invented quotes and numbers." |
| 7:30 | `docs/validation-and-ai-use.md` §4, record 1 | "The first Locked Changed-Input Record. I predicted with AI off and committed before the run. Lowering RONIC from 0.20 to 0.10: NVIDIA's desk value fell 10.9%, from $53.53 to $47.68. VTI's estimate fell 0.71 points in the base case. The direction, the size and the decision matched my prediction. The reason I gave for VTI's move did not: the look-through used Project 1's NVIDIA value, so the move came from the other stocks." |
| 8:15 | §4, record 2 | "That gap became repair R1, with its own Locked prediction. Value fell as predicted, minus 8%, and the decision held; VTI moved 0.09 points, not drastically, because NVIDIA is only 6.36% of VTI. Price was never tested: R1 changes an assumption, not the market." |
| 8:50 | Camera | "The main failure mode: the guards check facts, not judgment. 12 of the 18 admitted driver proposals cite quotes that never discuss the margin they propose, and the guard admitted a morning note that misread the page. The app now flags both, but an analyst still has to judge them." |

**Timestamp index:** statements 0:00 · architecture 0:20 · reproduce 0:50 · hand-off and repairs 1:30 · NVDA weight from data 2:30 · valuation and look-through 3:00 · AI call and guard 4:00 · Morning Book 4:55 · AI analyst 5:45 · event lab and projection 6:20 · tests 7:05 · Locked record 1 7:30 · Locked record 2 8:15 · failure mode 8:50.

---

## Video 3: Committee presentation (limit 8:00, target about 7:30)

**Opens with the system running live.** Before recording: `streamlit run app.py`, browser on tab 1 · Decision.

| Time | On screen | Script |
|---|---|---|
| 0:00 | App running live, Start here box | The two statements, over the running app. |
| 0:20 | Decision tab | "I'm asking the committee for two decisions: what Riverbend should hold, and whether this system is fit to support that decision." |
| 0:35 | Decision tab | "Defer. Hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15, and ask the committee whether the 6.5% objective is still achievable. No direct NVIDIA position. The system: defer. I set this condition before the test: it moves to defer if, after VXUS is valued, no mix passes M5. After VXUS was valued, no mix passes. The system did what it should: it gathered the data, ran the analysis and showed that the earlier answer rested on one fund's past returns. The decision stays with me and the committee." |
| 1:30 | Stock desk tab, the table | "Here's why. The desk values the 22 largest US companies it can source, about 40% of VTI. On their own filed history, every one is worth less than its price. With the AI drivers the guard admitted, only ExxonMobil, Procter & Gamble, UnitedHealth and Netflix offer a positive expected return." |
| 2:15 | Stock desk, look-through table | "Feeding those values into the portfolio drops VTI's estimated return from 12.51% to about minus 2%. The mandate search then holds 60% Treasury bills and 40% international stocks, and it passes all seven rules, but by only 0.04 points, and in only 51% of 300 resampled histories. And it passes only because VXUS is still valued on its past 10.75%. Valued forward like VTI, a 2.59% dividend yield plus 3% growth, VXUS returns 5.59%, and no mix of the five funds passes: with equity capped at 70%, the best reaches 5.03%, below 6.5%." |
| 3:00 | Integrated analysis tab, Step 1 | "NVIDIA, the reserve's largest single exposure through VTI: my Project 1 model, at the portfolio's Treasury rate and the desk's terminal rule, values it at $110.85 against $225.51. Project 1's call stands: don't initiate." |
| 3:30 | Integrated analysis tab, Step 3 | "Three things the system caught. The reserve already held NVIDIA, the stock the analysis says not to buy. My two projects used different risk-free rates, 26 basis points apart. And Project 1's terminal value implied a 118% return on new capital. All three are fixed, and none changes the call." |
| 4:15 | 6 · Projection, then 5 · Event lab (preset: Fed raises rates 100bp) | "Over five years on the forward basis the $5m reserve ends near $4.67m after its payouts, against $5.59m on the objective path. Rates matter less than you might think: a 100 basis-point rise lifts Riverbend's return from 2.85% to 3.41%, because most of it sits in bills, and a recession takes it to 2.27%. No event I tested reaches 6.5%." |
| 4:50 | 7 · Morning Book, trigger board | "Since the as-of date, one trigger has fired: NVIDIA's CEO resigned on November 12 and was reinstated on November 23. Code read that from SEC filings; the action is a committee review of Project 1's low case before the next decision." |
| 5:20 | Camera | "What the system cannot establish. What VXUS will earn: its forward estimate depends on a growth rate that is a judgment; a mix passes only if VXUS reaches about 8%. What the bond funds will earn: they are still estimated from their past returns. And the AI's judgment: 12 of the 18 admitted proposals cite quotes that never discuss the margin they propose." |
| 6:05 | Memo triggers table | "What would bring this back. The system moves back to revise once three things happen: the committee answers the objective question, the bond funds are valued forward like the equity funds, and the VXUS growth assumption is sourced rather than assumed. If the portfolio loses more than 10% over twelve months, we stop and move to bills." |
| 6:45 | Camera | "My ask: defer the action and hold Project 2's weights; decide whether to lower the objective, widen the menu, or accept a target the forward estimates say is unlikely to be met; the system: defer; and answer the open question on the loss limit: is 10% a line never crossed, or a one-in-twenty-year loss? Thank you." |

**Timestamp index:** live system 0:00 · the two decisions 0:20 · recommendation 0:35 · evidence 1:30 · portfolio result 2:15 · NVIDIA 3:00 · cross-component findings 3:30 · projection and events 4:15 · fired trigger 4:50 · limits 5:20 · what would bring it back 6:05 · committee ask 6:45.

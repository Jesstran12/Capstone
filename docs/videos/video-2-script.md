# Video 2 script: codebase walkthrough

**Limit 10:00 (graders stop there). Target about 9:00, about 1,150 spoken words at 140 a minute.**

> Rehearsal script, written **before** recording. Drafted with Claude Code from the repository; say it in your
> own words, and explain the decision code yourself rather than reading. It is **not** the transcript:
> `transcript-video-2.txt` is made from the recording after upload, and the real times go in
> [`timestamps.md`](timestamps.md) §2.

**Before recording:** face on camera; the repository open in an editor; a terminal in the repository folder with
the environment active; the README open on GitHub.

---

**[0:00 · camera]** *The two statements*

"I used Claude Code, from Anthropic, to write most of this system's code and tests and to draft the documents.
Inside the system, Purdue GenAI Studio reads filings, and my code checks everything it returns. Google Gemini
reviewed the AI-written tests as a second check. The analysis and the decision are mine. Education, not
investment advice."

**[0:20 · README diagram]** *Architecture*

"Three layers, one folder each. `corporate` is Project 1's NVIDIA engine: a three-statement pro-forma and an
FCFF DCF. `investment` is Project 2's mandate engine: seven rules and the constrained search for the lowest-risk
mix that passes them. `src` is the capstone: the integration layer, a stock desk, the Morning Book and the
analyst tools. The data flows one way. Filings and prices become values, values become expected returns, and
expected returns go into the mandate search."

**[0:55 · terminal: `python src/integration.py`, then `output/integration-run.txt` on GitHub]** *How to reproduce it*

"A stranger follows the README: check Python is 3.12 or later, make an environment, install the pinned
packages, run one command, `python src/integration.py`. Everything is cached, so it runs offline and
point-in-time: nothing filed or priced after September 30, 2026. You don't even have to run it. The output is
committed in `output/integration-run.txt`, and a test fails if that file goes stale."

**[1:35 · `integration.py`: `nvda_handoff`, `implied_return`, `shared_rate_test`]** *The hand-off*

"The material input is NVIDIA's value, turned into an expected return: the cost of equity, plus the price
closing the gap to value over five years. Two repairs make it consistent. The risk-free rate is the 10-year
Treasury the portfolio already holds, 5.26%, not Project 1's 5% convention. The cross-component test caught that
26 basis-point gap. And the terminal value uses the desk's rule: reinvestment equals growth over return on new
capital. The base value is now $110.85, against a $225.51 price."

**[2:30 · `market_data.py`; `data/market/vti_holdings_2026-06-30.csv`]** *Point-in-time data*

"NVIDIA's weight inside VTI comes from data: Vanguard's June 30 holdings report, the latest filed before the
as-of date, puts it at 6.36%. The September report was filed in November, after the as-of date, so it's only a
cross-check."

**[2:55 · `stock_valuation.py`: `evaluate`, `look_through`]** *The desk*

"The desk values 22 of VTI's largest companies, about 40% of the fund, from SEC filings made by September 30.
Free cash flow is revenue times margin after tax, less stock compensation, less the capital needed to grow at
each company's own sales-to-capital ratio. Then CAPM, three cases and a reverse DCF. `look_through` swaps each
stock's past return inside VTI for its implied return, weighted by its VTI weight, and reruns Project 2's search.
VTI's estimate goes from 12.51% to about minus 2%."

**[3:45 · `fund_forward.py`; `output/integration-run.txt`, forward section]** *The decision code*

"This is the code the decision rests on. VXUS gets the same forward treatment as VTI: a dividend yield from the
data, 2.59%, plus 3% growth, so 5.59%. With both equity funds forward, the search finds no mix that passes the
6.5% objective. The best under the 70% equity cap is 5.03%. That's why the recommendation is defer."

**[4:25 · `ai_desk.py`: `propose_drivers`, `guard_drivers`]** *The load-bearing AI call*

"The AI component: GenAI Studio reads each 10-K's management discussion and proposes growth and a margin. Code
checks that every quote appears word for word, that every number is in the filing, and that the values sit
inside bounds tied to the filed history. Only an admitted proposal replaces the default. 18 of 22 were admitted."

**[5:05 · `tests/test_data_checks.py`; `pytest -q tests`]** *Validation*

"Validation. 89 capstone tests, plus Project 1's 17 and Project 2's 37. They include a valuation worked by hand,
point-in-time checks and guards fed invented quotes. Two new ones check the inputs against a second source. My
hand-copied Yahoo prices match Nasdaq exactly on September 30. Project 1's hand-typed NVIDIA figures match SEC's
data to the dollar."

**[5:40 · `test_integration.py`; §6c]** *A second AI checking the tests*

"Claude wrote most of these tests, so I had Gemini review them too. They agreed on two weak ones. This one only
checked that the low case was below the high case. I pinned the values and planted a bug, a four-year horizon
instead of five. The old test passed it and the new one fails."

**[6:15 · `validation-and-ai-use.md` §4, third Locked record]** *The changed-input test on the highest-risk claim*

"The highest-risk claim is that no mix passes on forward estimates, because it rests on a judged 3% growth for
VXUS. So that's where I put a Locked Changed-Input Record. I wrote the prediction with AI off and committed and
pushed it before running anything: VXUS growth from 3% to 4%. I predicted VXUS would go to about 6.59%, the best
mix to about 5.73%, the held mix to about 3%, and still no mix would pass. All four matched, and the decision
held. VXUS alone clears 6.5%, but the 70% equity cap stops any mix from getting there, so the defer does not
rest on the 3%."

**[7:20 · §4, records 1 and 2]** *The earlier Locked records*

"Two earlier records tested the valuation. Cutting return on new capital from 20% to 10% lowered NVIDIA's desk value
10.9%, as I predicted, but VTI moved for a different reason than I gave. That gap became repair R1, with its own
Locked prediction: value fell 8%, and VTI moved only 0.09 points, because NVIDIA is 6.36% of the fund."

**[8:05 · camera]** *One failure mode*

"The main failure mode: the guards check facts, not judgment. 12 of the 18 admitted proposals cite quotes that
never discuss the margin they propose, and the guard admitted a morning note that misread the page. The app flags
both, but an analyst still has to judge them."

---

**Required elements, for the timestamp index:** statements · architecture and data flow · key files and
functions · financial logic · how to reproduce · the changed-input test on the highest-risk claim · one failure
mode.
